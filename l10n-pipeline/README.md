# l10n-pipeline

[한국어](README.ko.md)

A multilingual (Korean, English, Japanese, Spanish) notice pipeline that protects official terms, plus rule-based automatic checking. The service is fictional (`{SERVICE}`), and the terms come only from Monster Hunter and Pokémon text data (no images or logos). Japanese was not verified by a person.

It started when my friends and I, some Korean-speaking and some English-speaking, kept getting confused playing Monster Hunter because the same monsters and items have different names in each language. Skill names are one such example, but what I measured are the item and monster names in the glossary.

**What "100% with term protection" means**: the share of protected terms that came out in their official form, because code puts the official spelling into the term's slot. It is not the quality or accuracy of the whole translation. The rest of the sentence (word order, tone, wording outside the terms) is not covered by this number.

## Flow
Mark term IDs in the source text (`{T:potion}`) → send the LLM only `[[T1]]` placeholders so it translates just the surrounding sentence → insert each language's official name with code → checker (terms, numbers and dates, missing language, length, probabilities summing to 100%, leftover placeholders) → human approval report.

## Layout
- `glossary/pokeapi_terms.csv`: 552 Pokémon and item entries (EN, KO, JA, ES; PokéAPI). `glossary/몬헌_기입용.csv`: 6 Monster Hunter entries (Korean filled in and confirmed by me, Japanese and Spanish from a fan site's game data tables). `glossary/mhw_poedb_terms.csv`: Monster Hunter terms (mhw.poedb.tw, fetched with `fetch_mhw_poedb.py`); only the 288 rows a person checked are used in the measurements.
- `notices/notices_src.json`: the 5 source notices (EN, KO). `notices/translated_<model>.json`: each model's translation and check results.
- `results/`: measurement results (`<model>_baseline|protected[_mhw][_notice].json`), `baseline_분석.md`, alias judgments (`alias_judgments.tsv`) and score corrections (`score_overrides.tsv`), and the run scripts (`run_*.sh`).
- `out/`: generated HTML (`summary.html` model comparison, `report_<model>.html` approval reports, `manual_test_ko.html` the manual test sheet).
- `CASE.md`: case write-up (Korean and English).

## Run (LM Studio server `http://localhost:1234/v1`, one model loaded at a time)
```bash
export PYTHONIOENCODING=utf-8
python scripts/fetch_pokeapi.py                                   # glossary (already included, uses the cache)
python scripts/measure.py --model google/gemma-4-12b-qat --mode baseline --n 40   # or protected
python scripts/measure.py --model google/gemma-4-12b-qat --mode baseline --glossary mhw --n 100 [--tpl notice]   # Monster Hunter terms (--tpl notice for notice-style templates)
python scripts/translate_notices.py --model google/gemma-4-12b-qat                # translate and check the 5 notices
# For Qwen3 put NOTHINK=1 in front (adds /no_think to the end of the prompt)
python scripts/fetch_mhw_poedb.py                                 # fetch the Monster Hunter glossary (only the rows a person checked count as answers)
# Commercial API runs (ANTHROPIC_API_KEY, GEMINI_API_KEY as environment variables or in ../voc-pipeline/.env)
# L10N_EFFORT (Claude effort, default low), L10N_API_SLEEP (seconds between calls), L10N_RESUME=1 (re-call only the sentences that hit an API error)
python scripts/measure_api.py claude claude-haiku-5-5 --mode baseline --glossary mhw --n 100
```
Things that need no LLM:
```bash
python scripts/compare.py            # model comparison table (console)
python scripts/summarize.py          # match rate per result file (ko/ja/es, by item type)
python scripts/analyze_baseline.py   # error types
python scripts/plant_errors.py       # detection rate for the 11 planted errors
python scripts/test_checker.py       # checker unit tests (15 cases, exit code 1 on failure)
python scripts/build_outputs.py      # build the HTML in out/
python scripts/score_alias.py        # Korean baseline scoring with aliases (strict / + symbols / + aliases)
python scripts/make_manual_test_ko.py   # manual test sheet (answer key goes to out/manual_answer_key_ko.json; an existing one is only rebuilt with --force)
KEY_PATH=out/manual_answer_key_ko.json python scripts/score_manual.py "<result text from the test sheet>"   # score the sheet
```
These are reasoning models, so too small a `max_tokens` gives empty output (measured: some empty outputs at 4000). Translation runs with 7000.

## Requirements and what you can reproduce
- Python 3.12. The checker, scoring and table-building scripts ("Things that need no LLM" above) use only the standard library and need no model or internet. They reproduce from the saved results in this repository.
- New translations and measurements need LM Studio and the matching model. Commercial API runs (`measure_api.py`) are optional and need `anthropic` or `google-genai` and an API key.
- The Monster Hunter glossary holds only the 288 rows checked by a person (`glossary/mhw_poedb_terms.csv`). The Pokémon terms (`fetch_pokeapi.py`) use the saved CSV directly; fetching them again needs the network.
- Replace Bash's `export NAME=value` and `NAME=value python ...` with `$env:NAME='value'` in PowerShell.
- `score_manual.py` needs an answer key: build one with `make_manual_test_ko.py`, or point `KEY_PATH` at the included `out/manual_answer_key_ko.json`.
- The checker re-check above is a saved record: the two JSON files and the adjudication table are included, but no script here regenerates them. You can redo the term check by calling `term_present` in `scripts/checker.py` on the saved responses, and `test_checker.py` (15 cases) and `summarize.py` run as they are (`summarize.py` prints the original recorded matches, not the re-check).
- Not reproducible from this repository: the private experiments and the 50 real reviews on the VOC side, my Korean manual check timings (8/10 in 193 s), and any new translation, which needs the model and server. The Korean alias judgments and score corrections are included as `results/alias_judgments.tsv` and `results/score_overrides.tsv`.

## What the checker does and doesn't
`scripts/checker.py` checks whether the official term appears in the translation (respecting word boundaries and longer names), whether numbers, dates and probabilities, and the subject they attach to (a price, a daily cap), match the source, whether placeholders were dropped, duplicated or altered, missing languages, and length. `test_checker.py` runs 15 cases: correct sentences and error types such as swapped numbers, partial matches, and duplicated, missing or altered placeholders. It exits with code 1 if any fails.

- The rules cover only the cases above. They can't judge every quantity-to-subject relation in ordinary sentences or look-alike spellings outside the glossary. For example, the new rules still couldn't tell "응급약" from "응급약 G" in the Gemini notice results (which is why a person's 28/100 and the saved JSON's 29/100 differ).
- The rules and the planted errors were designed together, so the detection rate holds only within what I designed.
- Results from before the checker was changed are kept as they were; the numbers in the tables and in `results/*_baseline*.json` are the original ones. The verdicts from the new rules are a separate re-check of the 30 saved result files, with no new LLM calls:
  - First pass (`results/checker_revalidation_20261206.json`): 23 verdicts changed, all in baseline files (none in protected). 8 of them were new false positives: Spanish names the model split with a space ("Mega Nutrientes" for Meganutrientes, "Mega Bomba de Barril"), which the original measurement accepted by ignoring spaces.
  - After restoring that space tolerance (`results/checker_revalidation_followup_20261206.json`): 15 verdicts differ from the original, all among the first 23, and none in protected. 10 are Spanish plurals ("hierbas" for the official Hierba), 3 are English "Net" or "tempered ... Net" where the official name only sits inside another word, 1 is "helecho floral" with extra letters at the end, and 1 is Japanese 応急薬グレート, a different glossary entry.
  - Each of the 23 is listed with its reason in `results/checker_adjudication_20261206.md`. The plural cases follow the official-spelling criterion, which has no allowed variants; whether to accept grammatical plurals is still undecided.
