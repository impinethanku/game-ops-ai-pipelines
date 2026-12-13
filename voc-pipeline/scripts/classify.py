"""합성 VOC를 LM Studio로 분류한다.
사용: python scripts/classify.py <model_id> <tag> [N]
VOC_RESUME=1은 동일 실험의 기존 정상 행을 보존하고 실패·누락 행만 처리한다.
VOC_RETRY=0이면 형식 재시도를 끈다. VOC_TIMEOUT은 요청 제한 시간(초, 기본 600)이다.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from prompts import build_system

ROOT = Path(__file__).resolve().parent.parent
API = "http://localhost:1234/v1/chat/completions"
VALID = {"category": ("BUG", "BAL", "MON", "OPS", "COM", "ETC"),
         "severity": ("S1", "S2", "S3", "S4"),
         "sentiment": ("pos", "neu", "neg")}
PRED_FIELDS = [f"pred_{name}" for name in VALID]
FIELDS = ["id", *PRED_FIELDS, "sec", "raw", "tries", "needs_review", "finish", "run_key"]
SCHEMA = {"type": "json_schema", "json_schema": {"name": "voc_label", "strict": True, "schema": {
    "type": "object", "additionalProperties": False, "required": list(VALID),
    "properties": {key: {"type": "string", "enum": values} for key, values in VALID.items()}}}}


def gold_path():
    suffix = {"b": "_b", "c": "_c"}.get(os.environ.get("VOC_SET"), "")
    return ROOT / "data" / (os.environ.get("VOC_GOLD") or f"syn_voc{suffix}_gold.csv")


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        fields = reader.fieldnames or []
        missing = set(required) - set(fields)
        if missing or len(set(fields)) != len(fields):
            raise ValueError(f"{path.name}: CSV 헤더 오류 (누락: {', '.join(sorted(missing)) or '-'})")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"{path.name}: 열 개수가 맞지 않는 행")
    return fields, rows


def id_errors(rows):
    counts = Counter(row["id"] for row in rows)
    problems = []
    if any(not key.strip() for key in counts):
        problems.append("빈 ID")
    dup = sorted(key for key, count in counts.items() if count > 1)
    if dup:
        problems.append(f"중복 ID {len(dup)}건 ({', '.join(dup[:10])})")
    return problems


def completed(row):
    return (row.get("needs_review") != "1" and not row.get("finish", "").startswith("error:")
            and all(row.get(f"pred_{key}") in values for key, values in VALID.items()))


def ask(config, text, timeout):
    body = dict(config, messages=[*config["messages"], {"role": "user", "content": text}])
    req = urllib.request.Request(API, json.dumps(body).encode(), {"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                choice = json.load(response)["choices"][0]
            raw = choice["message"]["content"]
            finish = choice.get("finish_reason")
            return raw if isinstance(raw, str) else "", finish if isinstance(finish, str) else ""
        except urllib.error.HTTPError as error:
            if attempt == 2 or error.code not in (400, 408, 500, 502, 503, 504):
                raise
            time.sleep(15)


def parse(raw):
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        return {}, False
    try:
        data = json.loads(match.group())
    except json.JSONDecodeError:
        return {}, False
    labels = {key: data[key] for key, values in VALID.items() if data.get(key) in values}
    return labels, labels.keys() == data.keys() == VALID.keys()


@contextmanager
def output_lock(path):
    # OS 파일 잠금은 중단으로 프로세스가 사라져도 해제된다. 잠금 파일은 재사용한다.
    with path.with_suffix(".lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError(f"{path.name}: 같은 태그를 다른 프로세스가 처리 중입니다") from error
        yield


def save_snapshot(path, fields, predictions, rows):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, suffix=".tmp",
                                     encoding="utf-8-sig", newline="") as temp:
        snapshot = Path(temp.name)
        try:
            writer = csv.DictWriter(temp, fieldnames=fields)
            writer.writeheader()
            writer.writerows(predictions[row["id"]] for row in rows if row["id"] in predictions)
            temp.flush()
            os.fsync(temp.fileno())
            temp.close()
            snapshot.replace(path)
        finally:
            temp.close()
            snapshot.unlink(missing_ok=True)


def experiment(model):
    """입력 글, 요청 설정, 둘을 합친 실험 식별값(run_key)."""
    _, rows = read_csv(gold_path(), ("id", "text"))
    problems = id_errors(rows)
    if problems or not rows:
        raise ValueError(", ".join(problems) or "입력 행이 없습니다")
    config = {"model": model, "messages": [
        {"role": "system", "content": build_system(os.environ.get("VOC_PROMPT"))}],
        "max_tokens": int(os.environ.get("VOC_MAX_TOKENS", "4000")), "temperature": 0}
    if os.environ.get("VOC_SCHEMA") == "1":
        config["response_format"] = SCHEMA
    run_key = hashlib.sha256(json.dumps([config, [(row["id"], row["text"]) for row in rows]],
                                        sort_keys=True).encode()).hexdigest()
    return rows, config, run_key


def conflicts(fields, previous, rows, run_key):
    """저장된 예측이 이 실험의 것이 아닌 이유. run_key가 없는 옛 파일은 설정을 확인할 수 없어 통과시킨다."""
    problems = id_errors(previous)
    unknown = {row["id"] for row in previous} - {row["id"] for row in rows}
    if unknown:
        problems.append(f"현재 입력에 없는 기존 ID {len(unknown)}건")
    if "in_tok" in fields:
        problems.append("상용 API(classify_api.py) 결과 파일이라 이어서 쓸 수 없습니다")
    if any(row.get("run_key") not in (None, "", run_key) for row in previous):
        problems.append("모델·프롬프트·설정 또는 입력이 기존 실험과 다릅니다")
    return problems


def classify(args, retry, timeout):
    rows, config, run_key = experiment(args.model)
    selected = rows if args.n is None else rows[:args.n]
    out = ROOT / "data" / f"pred_{args.tag}.csv"
    with output_lock(out):
        fields, predictions = FIELDS, {}
        if out.exists():
            if os.environ.get("VOC_RESUME") != "1":
                raise ValueError(f"{out.name}: 기존 결과가 있습니다. 동일 실험이면 VOC_RESUME=1, 새 실험이면 새 태그를 사용하세요")
            old_fields, previous = read_csv(out, ("id", *PRED_FIELDS, "sec", "raw"))
            problems = conflicts(old_fields, previous, rows, run_key)
            if problems:
                raise ValueError(f"{out.name}: {', '.join(problems)}")
            fields = [*old_fields, *(field for field in FIELDS if field not in old_fields)]
            predictions = {row["id"]: row for row in previous}
        failures = 0
        for row in selected:
            existing = predictions.get(row["id"])
            if existing and completed(existing):
                continue
            start = time.monotonic()
            stop = False
            for tries in range(1, retry + 2):
                try:
                    raw, finish = ask(config, row["text"], timeout)
                except (urllib.error.URLError, OSError) as error:
                    reason = getattr(error, "reason", error)
                    if isinstance(reason, TimeoutError):
                        finish = "error:timeout"
                    elif isinstance(error, urllib.error.HTTPError):
                        finish = f"error:http_{error.code}"
                    else:
                        finish = "error:connection"
                    raw, labels, ok, stop = "", {}, False, True
                    break
                except (ValueError, TypeError, KeyError, IndexError, AttributeError):
                    raw, finish = "", "invalid_response"
                labels, ok = parse(raw)
                if ok:
                    break
            sec = round(time.monotonic() - start, 1)
            predictions[row["id"]] = {"id": row["id"], "sec": sec, "raw": re.sub(r"\s+", " ", raw)[:200],
                                      "tries": tries, "needs_review": int(not ok), "finish": finish,
                                      "run_key": run_key,
                                      **{f"pred_{key}": labels.get(key, "") for key in VALID}}
            save_snapshot(out, fields, predictions, rows)
            failures += int(not ok)
            print(row["id"], labels, sec, finish or "-", "needs_review" if not ok else "", flush=True)
            if stop:
                print(f"연결을 확인한 뒤 VOC_RESUME=1로 이어서 실행하세요 ({finish})", file=sys.stderr)
                break
        return int(failures > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("tag")
    parser.add_argument("n", type=int, nargs="?")
    args = parser.parse_args()
    try:
        retry = int(os.environ.get("VOC_RETRY", "1"))
        timeout = float(os.environ.get("VOC_TIMEOUT", "600"))
        if retry < 0 or not 0 < timeout < float("inf") or (args.n is not None and args.n < 1):
            raise ValueError("음이 아닌 VOC_RETRY, 양수 VOC_TIMEOUT 및 양수 N을 사용하세요")
        return classify(args, retry, timeout)
    except (ValueError, OSError, csv.Error) as error:
        print(f"분류 중단: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
