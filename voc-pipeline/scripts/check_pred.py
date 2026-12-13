"""저장된 예측이 정답 파일의 모든 글을 끝냈는지 확인한다. LLM 없음.
사용: python scripts/check_pred.py <gold 파일> <tag>   (빠진 글이나 API 요청 실패가 있으면 종료 코드 1)
형식 실패(needs_review=1)는 모델이 낸 결과라 끝난 것으로 센다."""
import csv
import sys

from classify import PRED_FIELDS, ROOT, read_csv

gold, tag = sys.argv[1:3]
_, rows = read_csv(ROOT / "data" / gold, ("id",))
path = ROOT / "data" / f"pred_{tag}.csv"
if not path.exists():
    sys.exit(f"{path.name}: 없음")
try:
    _, predictions = read_csv(path, ("id", *PRED_FIELDS))
except (ValueError, csv.Error) as error:
    sys.exit(f"{path.name}: {error}")
done = {row["id"] for row in predictions if not row.get("finish", "").startswith("error:")}
left = [row["id"] for row in rows if row["id"] not in done]
if left:
    sys.exit(f"{path.name}: {len(rows)}건 중 {len(left)}건 남음 ({', '.join(left[:10])})")
