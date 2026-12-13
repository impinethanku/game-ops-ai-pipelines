"""cap2 대 cap3 비교표(2026-11-28). 합성 데이터. LLM 없음, 저장된 pred만 읽는다.
사용: python scripts/compare_cap3.py   -> 마크다운 표를 stdout으로.
Gemma cap2 비교 대상은 같은 설정(16384/12000)으로 잰 gemma_cap2_long, gemma_b_cap2_long, gemma_c_cap2."""
import csv, pathlib, collections
from classify import completed
D = pathlib.Path(__file__).resolve().parent.parent / "data"
SETS = [("B", "syn_voc_b_gold_v3.csv"), ("C", "syn_voc_c_gold.csv"), ("A", "syn_voc_gold_v3.csv")]
TAGS = {("gemma", "A", "cap2"): "gemma_cap2_long", ("gemma", "B", "cap2"): "gemma_b_cap2_long", ("gemma", "C", "cap2"): "gemma_c_cap2"}
def tag(m, s, p):
    return TAGS.get((m, s, p)) or f"{m}{'' if s == 'A' else '_' + s.lower()}_{p}"
def load(f): return list(csv.DictReader(open(D / f, encoding="utf-8-sig")))
rows, conf = [], []
for s, gf in SETS:
    g = {r["id"]: r for r in load(gf)}
    for m in ("gemma", "gptoss"):
        for p in ("cap2", "cap3"):
            t = tag(m, s, p); fp = D / f"pred_{t}.csv"
            if not fp.exists(): continue
            P = load(fp.name); n = len(P)
            def hit(k): return sum(r[f"pred_{k}"] == g[r["id"]][f"gold_{k}"] for r in P)
            neu_t = sum(g[r["id"]]["gold_sentiment"] == "neu" for r in P)
            neu_h = sum(g[r["id"]]["gold_sentiment"] == "neu" and r["pred_sentiment"] == "neu" for r in P)
            empty = sum(not completed(r) for r in P)
            fin = sum(r.get("finish") == "length" for r in P) if "finish" in P[0] else "-"
            sec = sum(float(r["sec"]) for r in P) / n
            rows.append(f"| {m} | {s} | {p} | {n} | {hit('category')} | {hit('severity')} | {hit('sentiment')} | {neu_h}/{neu_t} | {empty} | {fin} | {sec:.1f} |")
            c = collections.Counter()
            for r in P:
                gr = g[r["id"]]
                if gr["gold_sentiment"] == "neu" and r["pred_sentiment"] == "neg": c["neu→neg"] += 1
                if gr["gold_category"] != "ETC" and r["pred_category"] == "ETC": c["불만(비ETC)→ETC"] += 1
                if gr["gold_severity"] == "S3" and r["pred_severity"] == "S2": c["S3→S2"] += 1
                if gr["gold_sentiment"] == "neg" and r["pred_sentiment"] == "neu": c["neg→neu"] += 1
            conf.append(f"| {m} | {s} | {p} | {c['neu→neg']} | {c['불만(비ETC)→ETC']} | {c['S3→S2']} | {c['neg→neu']} |")
print("| 모델 | 세트 | 프롬프트 | 건수 | 범주 | 심각도 | 감성 | 정답 neu 맞힘 | 빈/형식실패 | finish=length | 건당 초 |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
print("\n".join(rows))
print("\n| 모델 | 세트 | 프롬프트 | neu→neg | 비ETC→ETC | S3→S2 | neg→neu(부작용) |")
print("|---|---|---|---|---|---|---|")
print("\n".join(conf))
