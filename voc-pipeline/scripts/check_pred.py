"""저장된 예측이 지금 설정의 실험을 끝낸 것인지 확인한다. LLM 없음. 환경 변수(VOC_GOLD, VOC_PROMPT 등)는 classify.py와 같다.
사용: python scripts/check_pred.py <model_id> <tag>   (빠진 글, API 요청 실패, 다른 실험의 결과가 있으면 종료 코드 1)
형식 실패(needs_review=1)는 모델이 낸 결과라 끝난 것으로 센다."""
import csv
import sys

from classify import PRED_FIELDS, ROOT, conflicts, experiment, read_csv

model, tag = sys.argv[1:3]
path = ROOT / "data" / f"pred_{tag}.csv"
try:
    rows, _, run_key = experiment(model)
    fields, predictions = read_csv(path, ("id", *PRED_FIELDS))
except (ValueError, OSError, csv.Error) as error:
    sys.exit(f"{path.name}: {error}")
problems = conflicts(fields, predictions, rows, run_key)
if problems:
    sys.exit(f"{path.name}: {', '.join(problems)}")
done = {row["id"] for row in predictions if not row.get("finish", "").startswith("error:")}
left = [row["id"] for row in rows if row["id"] not in done]
if left:
    sys.exit(f"{path.name}: {len(rows)}건 중 {len(left)}건 남음 ({', '.join(left[:10])})")
