# l10n-pipeline

[English](README.md)

용어 보호 방식의 다국어(한·영·일·스페인어) 공지 파이프라인 + 규칙 기반 자동 검수. 서비스는 가상(`{SERVICE}`), 용어는 몬스터헌터·포켓몬의 텍스트 데이터만 사용한다(이미지·로고 없음). 일본어는 사람이 검증하지 않았다.

한국어 친구들과도, 영어권 친구들과도 몬스터 헌터를 하다가 같은 몬스터와 아이템의 이름이 언어마다 달라 헷갈린 데서 출발한 실험이다. 스킬 이름도 그런 예지만, 측정한 것은 용어집의 아이템·몬스터 이름이다.

**"용어 보호 100%"가 뜻하는 것**: 보호할 용어 자리에 공식 표기를 코드로 넣는 절차가 그 용어를 공식 표기로 내놓은 비율이다. 문장 전체의 번역 품질이나 정확도가 아니다. 문장의 나머지(어순, 어투, 용어 밖의 표현)는 이 수치가 말해 주지 않는다.

## 흐름
원문에 용어 ID 표시(`{T:potion}`) → LLM에는 `[[T1]]` 자리표시자만 보내 주변 문장만 번역 → 언어별 공식명을 코드로 삽입 → 검수기(용어, 숫자·날짜, 언어 누락, 글자 수, 확률 합 100%, 자리표시자 잔존) → 사람 승인 리포트.

## 폴더
- `glossary/pokeapi_terms.csv` 포켓몬·아이템 552개(영·한·일·스페인어, PokéAPI). `glossary/몬헌_기입용.csv` 몬헌 6개(ko는 사람이 직접 기입해 확정, ja/es는 팬 사이트 게임 데이터 표). `glossary/mhw_poedb_terms.csv` 몬헌 용어(mhw.poedb.tw, `fetch_mhw_poedb.py`로 받음). 측정에는 사람이 검수한 288행만 쓴다.
- `notices/notices_src.json` 공지 5종 원문(영·한). `notices/translated_<모델>.json` 모델별 번역과 검수 결과.
- `results/` 측정 결과(`<모델>_baseline|protected[_mhw][_notice].json`), `baseline_분석.md`, 별명 판정(`alias_judgments.tsv`)과 점수 정정(`score_overrides.tsv`), 실행 스크립트(`run_*.sh`).
- `out/` 생성 HTML(`summary.html` 모델 비교, `report_<모델>.html` 승인용 리포트, `manual_test_ko.html` 수작업 시험지).
- `CASE.md` 케이스 정리(KR+EN).

## 실행 (LM Studio 서버 `http://localhost:1234/v1`, 모델은 한 번에 하나만 로드)
```bash
export PYTHONIOENCODING=utf-8
python scripts/fetch_pokeapi.py                                   # 용어집(이미 있음, 캐시 사용)
python scripts/measure.py --model google/gemma-4-12b-qat --mode baseline --n 40   # 또는 protected
python scripts/measure.py --model google/gemma-4-12b-qat --mode baseline --glossary mhw --n 100 [--tpl notice]   # 몬헌 용어(공지체 틀은 --tpl notice)
python scripts/translate_notices.py --model google/gemma-4-12b-qat                # 공지 5종 번역+검수
# Qwen3는 NOTHINK=1 을 앞에 붙임(프롬프트 끝 /no_think)
python scripts/fetch_mhw_poedb.py                                 # 몬헌 용어집 받기(ko는 사람이 검수한 행만 정답으로 씀)
# 상용 API 측정(ANTHROPIC_API_KEY, GEMINI_API_KEY 환경 변수 또는 ../voc-pipeline/.env)
# L10N_EFFORT(Claude effort, 기본 low), L10N_API_SLEEP(호출 사이 초), L10N_RESUME=1(API 오류 문장만 다시 호출)
python scripts/measure_api.py claude claude-haiku-5-5 --mode baseline --glossary mhw --n 100
```
LLM 없이 되는 것:
```bash
python scripts/compare.py            # 모델 비교표(콘솔)
python scripts/summarize.py          # 측정 결과 파일별 일치율(ko/ja/es, 항목 종류별)
python scripts/analyze_baseline.py   # 오답 유형
python scripts/plant_errors.py       # 심은 오류 11개 검출률
python scripts/test_checker.py       # 검수기 단위 테스트(15건, 실패하면 종료 코드 1)
python scripts/build_outputs.py      # out/ HTML 생성
python scripts/score_alias.py        # 한국어 baseline 별명 보정 채점(엄격 / +기호 / +별명)
python scripts/make_manual_test_ko.py   # 수작업 시험지(정답은 out/manual_answer_key_ko.json, 이미 있으면 --force로만 다시 만듦)
KEY_PATH=out/manual_answer_key_ko.json python scripts/score_manual.py "<시험지 결과 글>"   # 시험지 채점
```
## 필요한 것과 재현 범위
- Python 3.12. 검수기·채점·표 만들기(위 "LLM 없이 되는 것")는 표준 라이브러리만으로 돌아가며 모델도 인터넷도 필요 없다. 저장소의 저장된 결과로 그대로 재현된다.
- 새 번역·측정은 LM Studio 서버와 해당 모델이 필요하다. 상용 API 측정(`measure_api.py`)은 선택이며 `anthropic` 또는 `google-genai` 패키지와 API 키가 필요하다.
- 몬헌 용어집은 사람이 검수한 288행(`glossary/mhw_poedb_terms.csv`)만 들어 있다. 포켓몬 용어(`fetch_pokeapi.py`)는 저장된 CSV를 바로 쓰고, 다시 받으려면 네트워크가 필요하다.
- Bash 문법의 `export NAME=value`와 `NAME=value python ...`은 PowerShell에서 `$env:NAME='value'`로 바꿔 쓴다.
- `score_manual.py`는 먼저 `make_manual_test_ko.py`로 정답 키를 만들거나, 제공된 `out/manual_answer_key_ko.json`을 `KEY_PATH`로 지정한다.

## 검수기가 하는 일과 한계
`scripts/checker.py`는 번역문에 공식 용어가 들어갔는지(단어 경계와 더 긴 이름 포함), 숫자·날짜·확률과 그것이 붙은 대상(가격, 일일 상한 등)이 원문과 맞는지, 자리표시자가 빠지거나 겹치거나 변조되지 않았는지, 언어 누락과 글자 수를 본다. `test_checker.py`는 정상 문장과 오류 유형(숫자 교환, 부분 일치, 자리표시자 중복·누락·변조 등) 15건을 확인하며, 하나라도 틀리면 종료 코드 1로 끝난다.

- 규칙은 위에 적은 경우만 본다. 일반 문장의 수량과 대상의 관계나 용어집에 없는 비슷한 표기까지 모두 판정하지는 못한다. 예를 들어 Gemini 공지체의 "응급약"과 "응급약 G"는 새 규칙도 구분하지 못했다(사람이 매긴 28/100과 저장 JSON의 29/100이 다른 이유).
- 규칙과 심은 오류를 같은 쪽에서 설계했으므로 검출률은 설계한 범위 안의 값이다.
- 검수기를 고치기 전의 결과는 그대로 두었다. 새 규칙으로 다시 판정한 값은 `results/checker_revalidation_20261206.json`에 따로 있다(바뀐 판정은 baseline 10개 파일에서 23건이고 protected는 0건).

reasoning 모델이라 `max_tokens`가 모자라면 빈 출력이 나온다(실측: 4000에서 일부 빈 출력). 번역은 7000으로 돌린다.
