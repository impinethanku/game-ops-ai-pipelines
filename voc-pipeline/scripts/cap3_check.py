"""cap3 사전 점검(2026-11-28): pred 파일의 감성 값별 맞힌 수, 빈 응답, finish=length. 사용: cap3_check.py <gold> <tag> [N]"""
import csv, sys, collections, pathlib
from classify import completed
D = pathlib.Path(__file__).resolve().parent.parent / "data"
g = {r["id"]: r for r in csv.DictReader(open(D / sys.argv[1], encoding="utf-8-sig"))}
P = list(csv.DictReader(open(D / f"pred_{sys.argv[2]}.csv", encoding="utf-8-sig")))
if len(sys.argv) > 3: P = P[:int(sys.argv[3])]
c = collections.Counter(); t = collections.Counter()
for r in P:
    gs = g[r["id"]]["gold_sentiment"]; t[gs] += 1; c[gs] += r["pred_sentiment"] == gs
print(sys.argv[2], len(P), "건 | 감성 값별 맞힘:", {k: f"{c[k]}/{t[k]}" for k in t}, "| 예측 분포", dict(collections.Counter(r["pred_sentiment"] for r in P)))
print("  범주", sum(r["pred_category"] == g[r["id"]]["gold_category"] for r in P), "심각도", sum(r["pred_severity"] == g[r["id"]]["gold_severity"] for r in P),
      "감성", sum(c.values()), "빈/형식실패", sum(not completed(r) for r in P), "finish=length", sum(r.get("finish") == "length" for r in P),
      "평균초", round(sum(float(r["sec"]) for r in P) / max(len(P), 1), 1))
