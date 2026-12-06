"""저장된 VOC 예측을 정답 CSV와 비교한다. 사용: python scripts/score.py <tag> [<tag> ...]"""
import argparse
import csv
import math
import sys
from collections import Counter

from classify import PRED_FIELDS, ROOT, VALID, completed, gold_path, id_errors, read_csv


def accuracy(rows, gold, key):
    return f"{sum(row[f'pred_{key}'] == gold[row['id']][f'gold_{key}'] for row in rows)}/{len(rows)}" if rows else "-"


def score(tag, gold):
    path = ROOT / "data" / f"pred_{tag}.csv"
    _, predictions = read_csv(path, ("id", *PRED_FIELDS, "sec"))
    ids = {row["id"] for row in predictions}
    problems = id_errors(predictions)
    for title, difference in (("누락 ID", gold.keys() - ids), ("정답에 없는 ID", ids - gold.keys())):
        if difference:
            problems.append(f"{title} {len(difference)}건 ({', '.join(sorted(difference)[:10])})")
    transport = [row["id"] for row in predictions if row.get("finish", "").startswith("error:")]
    if transport:
        problems.append(f"API 요청 미완료 {len(transport)}건 ({', '.join(transport[:10])})")
    print(f"== {tag}  고유 ID {len(ids & gold.keys())}/{len(gold)}건")
    if problems:
        print("  미완료:", ", ".join(problems))
        return False
    durations = [float(row["sec"]) for row in predictions]
    if any(not math.isfinite(sec) or sec < 0 for sec in durations):
        raise ValueError(f"{path.name}: 유효하지 않은 sec")
    groups = {"전체": predictions,
              "확정": [row for row in predictions if gold[row["id"]]["label_status"] == "confirmed"],
              "1차라벨": [row for row in predictions if gold[row["id"]]["label_status"] != "confirmed"],
              "ambiguous 제외": [row for row in predictions if gold[row["id"]]["ambiguous"] != "true"]}
    review = sum(not completed(row) for row in predictions)
    print(f"  평균 {sum(durations) / len(durations):.1f}초/건, 형식 실패·검수 필요 {review}건")
    if review:
        print("  형식 실패가 포함된 실험 점수")
    labels = dict(zip(VALID, ("카테고리", "심각도", "감성")))
    for group, rows in groups.items():
        scores = "  ".join(f"{label} {accuracy(rows, gold, key)}" for key, label in labels.items())
        print(f"  {group:12} {scores}")
    for key in ("category", "severity"):
        mismatches = Counter((gold[row["id"]][f"gold_{key}"], row[f"pred_{key}"])
                             for row in predictions if row[f"pred_{key}"] != gold[row["id"]][f"gold_{key}"])
        print(f"  오답 {labels[key]}(정답→예측):",
              ", ".join(f"{a}→{b} {n}" for (a, b), n in mismatches.most_common(6)))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tags", nargs="+")
    args = parser.parse_args()
    try:
        _, rows = read_csv(gold_path(), ("id", "label_status", "ambiguous", *(f"gold_{key}" for key in VALID)))
        problems = id_errors(rows)
        if problems or not rows:
            raise ValueError(", ".join(problems) or "정답 행이 없습니다")
    except (ValueError, OSError, csv.Error) as error:
        print(f"정답 오류: {error}", file=sys.stderr)
        return 1
    gold = {row["id"]: row for row in rows}
    failed = False
    for tag in args.tags:
        try:
            if not score(tag, gold):
                failed = True
        except (ValueError, OSError, csv.Error) as error:
            print(f"{tag} 채점 실패: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
