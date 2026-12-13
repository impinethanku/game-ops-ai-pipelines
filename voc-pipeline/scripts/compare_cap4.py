"""cap2·cap3·cap4 비교표(2026-11-28). 합성 데이터. LLM 없음, 저장된 pred만 읽는다.
사용: PYTHONIOENCODING=utf-8 python scripts/compare_cap4.py > data/cap4_compare.md
Gemma cap2 비교 대상은 같은 설정(16384/12000)으로 잰 gemma_cap2_long, gemma_b_cap2_long, gemma_c_cap2."""
import csv, pathlib, re
from classify import completed
D = pathlib.Path(__file__).resolve().parent.parent / "data"
SETS = [("B", "syn_voc_b_gold_v3.csv"), ("C", "syn_voc_c_gold.csv"), ("A", "syn_voc_gold_v3.csv")]
TAGS = {("gemma", "A", "cap2"): "gemma_cap2_long", ("gemma", "B", "cap2"): "gemma_b_cap2_long", ("gemma", "C", "cap2"): "gemma_c_cap2"}
PROMPTS = ("cap2", "cap3", "cap4")
def tag(m, s, p): return TAGS.get((m, s, p)) or f"{m}{'' if s == 'A' else '_' + s.lower()}_{p}"
def load(f): return list(csv.DictReader(open(D / f, encoding="utf-8-sig")))
G, P = {}, {}
for s, gf in SETS:
    G[s] = {r["id"]: r for r in load(gf)}
    for m in ("gemma", "gptoss"):
        for p in PROMPTS: P[m, s, p] = load(f"pred_{tag(m, s, p)}.csv")
rows = []
for s, _ in SETS:
    for m in ("gemma", "gptoss"):
        for p in PROMPTS:
            R, g = P[m, s, p], G[s]; n = len(R)
            hit = lambda k: sum(r[f"pred_{k}"] == g[r["id"]][f"gold_{k}"] for r in R)
            neu_t = sum(g[r["id"]]["gold_sentiment"] == "neu" for r in R)
            neu_h = sum(g[r["id"]]["gold_sentiment"] == "neu" and r["pred_sentiment"] == "neu" for r in R)
            nn = sum(g[r["id"]]["gold_sentiment"] == "neu" and r["pred_sentiment"] == "neg" for r in R)
            gn = sum(g[r["id"]]["gold_sentiment"] == "neg" and r["pred_sentiment"] == "neu" for r in R)
            empty = sum(not completed(r) for r in R)
            sec = sum(float(r["sec"]) for r in R) / n
            rows.append(f"| {m} | {s} | {p} | {n} | {hit('category')} | {hit('severity')} | {hit('sentiment')} | {neu_h}/{neu_t} | {gn} | {nn} | {empty} | {sec:.1f} |")
print("# cap2·cap3·cap4 비교 (2026-11-28, 합성 데이터)\n")
print("cap4 = cap3에서 감성 문장 하나(`scripts/prompts.py`)만 바꾼 것. 나머지 프롬프트·세트·모델·설정은 cap3 측정과 같다(`scripts/run_cap4.sh`). 정답은 A `syn_voc_gold_v3.csv`, B `syn_voc_b_gold_v3.csv`, C `syn_voc_c_gold.csv`(고치지 않음). Gemma cap2는 같은 설정(16384/12000)의 `gemma_cap2_long`·`gemma_b_cap2_long`·`gemma_c_cap2`. Set A는 규칙 출처라 낙관적.\n")
print("| 모델 | 세트 | 프롬프트 | 건수 | 범주 | 심각도 | 감성 | 정답 neu 맞힘 | neg→neu | neu→neg | 빈/형식실패 | 건당 초 |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
print("\n".join(rows))
# 합계(세 세트 310건)
print("\n## 세트 합계(310건)\n")
print("| 모델 | 프롬프트 | 범주 | 심각도 | 감성 | 정답 neu 맞힘 | neg→neu | neu→neg | 형식실패 |")
print("|---|---|---|---|---|---|---|---|---|")
for m in ("gemma", "gptoss"):
    for p in PROMPTS:
        t = dict(c=0, s=0, e=0, nh=0, nt=0, gn=0, nn=0, f=0, n=0)
        for s, _ in SETS:
            g = G[s]
            for r in P[m, s, p]:
                x = g[r["id"]]; t["n"] += 1
                t["c"] += r["pred_category"] == x["gold_category"]; t["s"] += r["pred_severity"] == x["gold_severity"]; t["e"] += r["pred_sentiment"] == x["gold_sentiment"]
                t["nt"] += x["gold_sentiment"] == "neu"; t["nh"] += x["gold_sentiment"] == "neu" and r["pred_sentiment"] == "neu"
                t["gn"] += x["gold_sentiment"] == "neg" and r["pred_sentiment"] == "neu"; t["nn"] += x["gold_sentiment"] == "neu" and r["pred_sentiment"] == "neg"
                t["f"] += not completed(r)
        print(f"| {m} | {p} | {t['c']}/{t['n']} | {t['s']}/{t['n']} | {t['e']}/{t['n']} | {t['nh']}/{t['nt']} | {t['gn']} | {t['nn']} | {t['f']} |")
# 위험 1: 정답 neu인데 neg로 예측한 글 중 장애(정답 BUG)·"실망/아쉽/disappoint" 단어가 있는 글
print("\n## 위험 1: 장애 제보에 \"실망\"이 섞이면 neu→neg가 늘어나는가\n")
print("정답 neu인 글만 센다. (가) 정답 카테고리가 BUG인 글을 neg로 예측한 수, (나) 글에 \"실망·아쉽·disappoint\"가 들어 있는 글(6건: " + ", ".join(
    i for s, _ in SETS for i, x in G[s].items() if x["gold_sentiment"] == "neu" and re.search("실망|아쉽|disappoint", x["text"])) + ")을 neg로 예측한 수.\n")
print("| 모델 | 프롬프트 | (가) 정답 neu·BUG 글 | 그중 neg 예측 | (나) 6건 중 neg 예측 |")
print("|---|---|---|---|---|")
for m in ("gemma", "gptoss"):
    for p in ("cap3", "cap4"):
        a = b = bt = at = 0
        for s, _ in SETS:
            for r in P[m, s, p]:
                x = G[s][r["id"]]
                if x["gold_sentiment"] != "neu": continue
                if x["gold_category"] == "BUG": at += 1; a += r["pred_sentiment"] == "neg"
                if re.search("실망|아쉽|disappoint", x["text"]): bt += 1; b += r["pred_sentiment"] == "neg"
        print(f"| {m} | {p} | {at} | {a} | {b}/{bt} |")
# 위험 2
print("\n## 위험 2: SYNB-0044·SYNB-0049 (정답 BUG·S2·neg, \"당황스럽다+시급히\"·저장 데이터 사라짐)\n")
print("| 모델 | cap2 | cap3 | cap4 |")
print("|---|---|---|---|")
for m in ("gemma", "gptoss"):
    cells = []
    for i in ("SYNB-0044", "SYNB-0049"):
        pass
    line = []
    for p in PROMPTS:
        line.append(" / ".join(f"{i[-4:]}={next(r for r in P[m, 'B', p] if r['id'] == i)['pred_sentiment'] or '실패'}" for i in ("SYNB-0044", "SYNB-0049")))
    print(f"| {m} | " + " | ".join(line) + " |")
