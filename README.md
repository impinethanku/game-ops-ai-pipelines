# game-ops-ai-pipelines

[한국어](README.ko.md)

I often play Monster Hunter with friends in Korea and with friends who speak English. We're playing the same game, but monster and skill names differ a lot between languages, and sometimes we honestly can't tell what the other person is talking about.

Knowing the English name doesn't let you guess the Korean one, and Pokémon has the same problem. That made official game terms a good subject for testing how accurately AI can translate them. (Skill names are what started this; what I actually measured are the item and monster names in the glossary.)

I focused on local language models that run at home, and tried them on two tasks: translating game notices and classifying player feedback. I compared them with commercial APIs too.

I first tested feedback classification on test data I had generated. I wanted to know whether real reviews would give similar results, so I labeled 50 Steam reviews by hand and tested again. On real reviews the models did noticeably worse.

The prompts, scripts and results from the experiments are here, including the approaches that didn't work.

I used Claude Code for the implementation. I did the experiment design, the evaluation criteria, the data labeling and the analysis of results myself.

| Folder | What it does |
|---|---|
| [`l10n-pipeline/`](l10n-pipeline/) | Translates game notices (EN to KO/JA/ES) while locking item and monster names to their official terms, then checks numbers, dates, probabilities and text length with rules |
| [`voc-pipeline/`](voc-pipeline/) | Classifies player feedback by category, severity and sentiment, clusters it with embeddings, detects spikes and drafts summaries for the owning team |
| [`PROMPTS.md`](PROMPTS.md) | Full system prompts for both pipelines, extracted from the code |

The rule throughout: the model drafts, rules and a person check.

## Key results

Models: Gemma 4 12B (QAT), gpt-oss 20B and Qwen3 14B, all quantized and run locally in LM Studio (RTX 4080 SUPER 16GB). Both pipelines were also measured on two lightweight commercial APIs (Claude Haiku 5.5 and Gemini 3.5 Flash-Lite) with the same inputs and prompts. Krafton's local model Raon-1 mini (Q4_K_M, served by llama-server from a dedicated llama.cpp build), released on 2026-11-25, was added on its release day with the same inputs and prompts.

**l10n-pipeline** (100 Monster Hunter term sentences, official-name matches in ko / ja / es)

| | Gemma | gpt-oss | Qwen3 | Raon-1 mini | Claude Haiku 5.5 | Gemini 3.5 Flash-Lite |
|---|---|---|---|---|---|---|
| Plain translation | 6 / 10 / 39 | 4 / 7 / 34 | 4 / 6 / 32 | 8 / 13 / 27 | 6 / 13 / 34 | 26 / 41 / 43 |
| Term-protected | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |

- **100% with term protection means the protected terms came out in their official form.** It is not the quality or accuracy of the whole translation. Because the official names no longer depend on the model, you can pick the fastest one (gpt-oss, about 3 s per sentence; Gemma about 15 s).
- Commercial APIs: Haiku matched the local models. Gemini got 4 to 5 times more Korean names right but still missed over 70%, sometimes swapping in the official name of a different monster or item tier, which a person can easily overlook. The same held on 20 notice-style templates (Gemini ko 28/100, after a person corrected one partial match to a miss, `results/score_overrides.tsv`). Cost for 200 sentences across both conditions: Haiku $0.019, Gemini $0.044.
- Raon-1 mini: Korean 8/100 (10/100 on notice templates), the best of the local models but far behind Gemini; like the others it spelled out the English sound (Lavasioth became 라바시오스). About 16 s per sentence (about 24 s for notices).
- Korean review test (15 sentences with 10 planted errors): one person found 8/10 in 193 s; the checker found 10/10 in about 6 ms. The checker only catches errors its rules cover (see Limitations).
- Checker rule update, kept apart from the numbers above (those are the original measurements): re-judging the 30 saved result files with the stricter rules, with no new LLM calls, first changed 23 verdicts, all in plain-translation files. 8 were new false positives (Spanish names split by a space, which the original measurement accepted). After restoring that tolerance, 15 verdicts differ: 10 Spanish plurals such as "hierbas" for Hierba, 3 where the official name only sits inside another word ("Net"), 1 "helecho floral", 1 Japanese 応急薬グレート (a different glossary entry). No term-protected result changed. Details in [`l10n-pipeline/README.md`](l10n-pipeline/README.md).

**voc-pipeline** (synthetic player feedback; each set is scored only against labels a person confirmed)

Correct categories with the final prompt (cap2, gold v3), including two commercial APIs on the same prompt.

| Set | Gemma | gpt-oss | Raon-1 mini | Claude Haiku 5.5 | Gemini 3.5 Flash-Lite |
|---|---|---|---|---|---|
| A synthetic (150) | 139 | 133 | 142 | 145 | 144 |
| B synthetic (80) | 77 | 72 | 78 | 77 | 80 |
| C synthetic (80) | 73 | 64 | 70 | 76 | 71 |
| Real reviews (50) | 29 | 33 | 33 | 34 | 34 |

- **Synthetic versus real**: on 50 public Steam reviews (25 Korean, 25 English, labeled by hand), category accuracy was 22.7 to 34.7 percentage points lower than the same model's Set A score (Gemma 34.7, gpt-oss 22.7, Raon-1 mini 28.7, Haiku 28.7, Gemini 28.0). The misses were mostly on the line between casual comments and balance or bug complaints. The review texts are not published. It is one game and one labeler, so it shows direction only.
- Raon-1 mini missed the most severity labels on real reviews (17/50). Re-asking those 17 and reading the reasoning (reasoning_content), all 17 reproduced and 16 were rated more severe than the label. Topics like force closing, lost saves or insults pushed even resolved problems, past tense, jokes and praise to S2 or S3. About 7 to 14 s per post.
- A review agent (Claude Sonnet, no access to the labels) on top of gpt-oss's first pass raised real-review category accuracy from 33 to 39/50. Most of the gain came from changes the agent flagged as unsure, though; applying only its confident changes gives 34. Unsure cases go to a person.
- Commercial APIs matched local accuracy. The gains were zero format failures and speed (about 1 s per post; Gemma about 14 s). Cost for 150 posts: Haiku $0.021, Gemini $0.031 (measured tokens times the list price at the time).
- Schema-constrained JSON output (LM Studio) cut Gemma's format failures from 8 to 7. The rest are empty answers after reasoning used up the token budget, which a schema can't prevent; retries and human review handle them.
- Embeddings: switching to bge-m3 raised cluster agreement (ARI) from 0.24 to 0.93 on Set A and kept a 25-post spike in a single cluster.
- Details and interpretation: [`voc-pipeline/docs/04_결과요약.md`](voc-pipeline/docs/04_결과요약.md) (in Korean)

## Run

Python 3.12. The parts that need no LLM use only the standard library; VOC embeddings and clustering also need numpy and scipy. New classification, translation and embeddings need LM Studio's OpenAI-compatible server (`http://localhost:1234/v1`) with the matching model. Commercial API runs are optional and need `anthropic` or `google-genai` plus an API key. These commands work right away on the saved results:

```bash
export PYTHONIOENCODING=utf-8     # PowerShell: $env:PYTHONIOENCODING='utf-8'
cd l10n-pipeline
python scripts/test_checker.py && python scripts/plant_errors.py && python scripts/compare.py
cd ../voc-pipeline
VOC_GOLD=syn_voc_c_gold.csv python scripts/score.py gemma_c_cap2 gptoss_c_cap2
```

To measure something new, start LM Studio and run, for example, `python scripts/classify.py google/gemma-4-12b-qat mytag`. Each folder's README and the scripts' docstrings explain the rest. From this repository alone you can re-score the saved results, rebuild the tables, run the checker tests and check the saved embedding clusters; measuring a model needs the model and the server. The 50 real reviews and their predictions are not published, so those results can't be re-scored. The checker re-check above is a saved record (two JSON files and a table in `l10n-pipeline/results/`); no script here regenerates it, and the private experiments and my Korean manual check timings can't be redone either.

## Failure handling

- A malformed response is retried once with the same request, then flagged `needs_review=1` for a person (`voc-pipeline/scripts/classify.py`). Connection failures and timeouts are recorded separately, and rows that already finished are kept when you continue with `VOC_RESUME=1`.
- Raw responses and the finish reason (`finish_reason`) are saved to find out why an output was empty (reasoning used up the tokens) (`l10n-pipeline/scripts/measure.py`).
- Long measurements skip finished steps when started again (`voc-pipeline/scripts/run_setc_measure.sh`).
- Checker regression tests: `l10n-pipeline/scripts/test_checker.py` (exit code 1 on failure). The scorer `score.py` refuses to print a score when the gold and prediction IDs don't match or the run is incomplete.

## Limitations

- The VOC training and measurement data is synthetic (LLM-generated). The real-review check is 50 public Steam reviews of one game labeled by one person, so it shows direction only.
- The l10n answer terms are real official names (PokéAPI, and 288 Monster Hunter terms checked by a person), but the sentence templates are hand-made. Japanese was not verified by a person.
- The checker rules and the planted errors were designed together, so the detection rate holds only within what I designed. It does not catch every quantity-to-subject relation in ordinary sentences or look-alike spellings outside the glossary.
- Only two lightweight commercial models were compared (no higher-tier models). For l10n only the Korean spelling was judged by a person. Single seed and small samples: differences of a few items are not meaningful.

## Data and rights

- Game names and terms belong to their owners; this repository is an unofficial personal study. There are no images or logos.
- Term sources: [PokéAPI](https://pokeapi.co/) and mhw.poedb.tw (Monster Hunter; only the 288 rows checked by a person are included). The download scripts are `fetch_*.py`.
- The service name is fictional (`{SERVICE}`), and all notices and player posts are made up.
