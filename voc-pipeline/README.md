# voc-pipeline

[한국어](README.ko.md)

Synthetic player feedback (Korean and English) → LLM classification (category, severity, sentiment) → embedding clusters → spike detection → summaries for the owning team → human review. All data in this repository is synthetic. I also ran a separate check on 50 real public Steam reviews, but the texts are not included.

## Requirements and what you can reproduce
Python 3.12. Scoring (`score.py`), the regression gate and checking the saved clusters and spike detection need only the standard library (clustering also needs numpy and scipy) and no LLM. New classification and embeddings need a LM Studio server (`http://localhost:1234/v1`) and the matching model. Commercial API classification (`classify_api.py`) is optional and needs `anthropic` or `google-genai` plus an API key. The 50 real reviews and their predictions are not published, so those results can't be re-scored from this repository; the predictions and aggregates on the synthetic data are.

`score.py` prints no score and exits with code 1 when the gold and prediction IDs don't match (missing, duplicated or out of range), a prediction is empty, or the run is unfinished. A run that finished with recorded format failures shows the failure count and is scored on the original denominator. Test: `python scripts/test_saved_results.py`.

`classify.py` records connection failures, timeouts, HTTP errors and response-structure or label errors separately. On a connection failure it leaves a diagnostic row and stops; rows that finished fine are kept.

## Layout
- `docs/01_분류기준.md`: category, severity and sentiment criteria and boundary rules (Korean)
- `docs/03_사고대응시나리오.md`: one-page walkthrough: wrong notice → spike detection → correction → prevention (Korean)
- `docs/04_결과요약.md`: measured results and limitations (Korean)
- `data/syn_voc*_gold*.csv`: synthetic posts with labels (only `label_status=confirmed` rows were confirmed by a person)
- `data/pred_<model>[_b|_c]_<prompt>.csv`: model predictions (Set A has no set suffix)
- `scripts/`: generation, classification, scoring, embedding, clustering, detection, summaries

## Run
```bash
export PYTHONIOENCODING=utf-8
# score saved predictions (no LLM)
VOC_GOLD=syn_voc_gold_v3.csv python scripts/score.py gemma_cap2 gptoss_cap2
# classify (needs LM Studio)
VOC_PROMPT=cap2 python scripts/classify.py google/gemma-4-12b-qat mytag
# embed, cluster, detect spikes
VOC_EMB=m3 python scripts/embed.py a && VOC_EMB=m3 python scripts/cluster.py sweep a && VOC_EMB=m3 python scripts/detect.py oracle a   # all three need VOC_EMB=m3 (PowerShell: $env:VOC_EMB='m3')
# commercial API classification and cost (keys in .env)
VOC_PROMPT=cap2 python scripts/classify_api.py claude claude-haiku-5-5 mytag && python scripts/cost.py mytag 0.10 0.50
# regression gate: did the candidate break posts the baseline got right? checked on all three sets
bash scripts/eval_all.sh gemma_cap gemma_cap2   # the saved example gets worse than the baseline on some items, so FAIL and exit code 1 is the expected result
python scripts/eval_gate.py syn_voc_gold_v3.csv gemma_cap2 gemma_cap2_schema   # one set
# summaries for the owning team (needs Gemma in LM Studio; with VOC_REUSE=1 only the header is recomputed, no LLM)
python scripts/summarize.py
# probe format failures and retry them
python scripts/probe_fail.py google/gemma-4-12b-qat gemma_cap2
VOC_MAX_TOKENS=12000 python scripts/retry_fail.py google/gemma-4-12b-qat gemma_cap2
```
Environment variables: `VOC_SET=b` (read only by classify.py and score.py; for Set C or classify_api.py pick the file with `VOC_GOLD=<file>`), `VOC_GOLD=<file>`, `VOC_PROMPT=cap|cap2|cap3|cap4`, `VOC_RETRY=0|1`, `VOC_MAX_TOKENS`, `VOC_SCHEMA=1` (LM Studio JSON schema), `VOC_API_SLEEP` and `VOC_RESUME=1` (in `classify_api.py`: delay between API calls, and re-call only error rows; in `classify.py`: for the same experiment, skip finished rows and redo only format errors, failed requests and missing rows. Don't use it when running a different model, prompt or input under the same tag; use a new tag), `VOC_TIMEOUT` (classify.py request timeout, default 600 s), `VOC_EFFORT` (Claude effort, default low), `VOC_EMB=m3` (bge-m3 embeddings, read by embed, cluster and detect alike), `VOC_EMB_ID` (embed.py only, default bge-m3), `VOC_CENTER=1` (subtract each language's mean vector before clustering), `VOC_REUSE=1` and `VOC_DRY=1` (summarize.py: reuse existing text, dry run without an LLM). For Qwen3 add `/no_think` to the end of the prompt. The prompt text is in `scripts/prompts.py`.

## Follow-up: prompt re-measurement
Added without changing the earlier results. The same 310 synthetic posts (sets A, B, C) were classified again with Gemma 4 12B and gpt-oss 20B. `cap3` adds a definition and boundary rules for neutral sentiment; `cap4` changes one sentiment sentence in `cap3` (`scripts/prompts.py`).

| Model | Prompt | Sentiment correct (of 310) | Gold-neutral hit (of 93) |
|---|---|---|---|
| Gemma | cap2 → cap3 → cap4 | 220 → 258 → 250 | 10 → 78 → 54 |
| gpt-oss | cap2 → cap3 → cap4 | 218 → 231 → 232 | 2 → 32 → 17 |

The sentiment line of each prompt (the prompts are in Korean):

```
cap2 (처음)
감성: pos / neu / neg (어조만. 심각도와 독립)

cap3 (남김)
감성(어조만, 심각도와 독립): neg 짜증·화·욕설·비난·위협·빈정댐이 보임 / neu 감정 표현 없이 사실을 말하거나 정중하게 요청·질문함(심각한 문제여도, "ㅠㅠ"가 붙은 정중한 부탁도 neu) / pos 칭찬·기쁨

cap4 (되돌림, cap3에서 이 줄만 교체)
감성(어조만, 심각도와 독립): neg 짜증·화·욕설·비난·위협·빈정댐이 보이거나, 실망·아쉬움·지루함·억울함을 직접 말함 / neu 접속·결제·점검·제재 같은 사실을 전하고 확인·처리를 부탁함(당황·걱정 한마디나 "ㅠㅠ"가 있어도 neu) / pos 칭찬·기쁨
```
Going from cap3 to cap4, I added "says disappointment, regret, boredom or resentment outright" to neg, and changed the neu description from "states facts without emotion, or asks or inquires politely (even about a serious problem)" to "reports facts such as login, payment, maintenance or sanctions and asks for a check or handling (neu even with a worried remark or 'ㅠㅠ')". The full text is in `scripts/prompts.py` (`CAP2_RULES` and `BASE`, `CAP3`, `CAP4`).

- `cap3` was kept and `cap4` reverted: `cap4` cut gold-negative-read-as-neutral errors (Gemma 32 → 18, gpt-oss 16 → 1) but raised gold-neutral-read-as-negative errors (Gemma 11 → 35, gpt-oss 56 → 71), so the total did not improve.
- With `cap3`, gpt-oss severity correct went from 275 to 267 (cause not checked).
- Each prompt was run once, so run-to-run variation was not measured. The data is synthetic and Set A is where the rules came from, so the numbers are optimistic.
