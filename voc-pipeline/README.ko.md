# voc-pipeline

[English](README.md)

합성 유저 의견(한·영 혼합) → LLM 분류(카테고리·심각도·감성) → 임베딩 군집 → 급증 감지 → 담당 조직용 요약 → 사람 검수. 저장소의 데이터는 전부 합성입니다. 실제 Steam 공개 리뷰 50건으로도 따로 확인했지만 원문은 넣지 않았습니다.

## 필요한 것과 재현 범위
Python 3.12. 채점(`score.py`), 회귀 검사, 저장된 군집·급증 감지 확인은 표준 라이브러리만으로 되고(군집은 numpy, scipy 추가) LLM이 필요 없습니다. 새 분류·임베딩은 LM Studio 서버(`http://localhost:1234/v1`)와 맞는 모델이 필요하고, 상용 API 분류(`classify_api.py`)는 선택이며 `anthropic` 또는 `google-genai`와 API 키가 필요합니다. 실제 리뷰 50건의 원문과 그 예측은 공개하지 않으므로 그 결과는 이 저장소에서 다시 채점할 수 없습니다. 합성 데이터의 예측과 집계는 공개되어 있습니다.

`score.py`는 정답과 예측의 ID가 맞지 않거나(누락·중복·범위 밖) 예측이 비어 있거나 요청이 끝나지 않은 결과면 점수를 내지 않고 종료 코드 1로 끝납니다. 형식 실패까지 기록하고 끝난 실험은 실패 건수를 표시하며 기존 분모로 채점합니다. 테스트: `python scripts/test_saved_results.py`.

`classify.py`는 연결 실패, 시간 초과, HTTP 오류, 응답 구조와 라벨 오류를 구분해 기록합니다. 연결 실패는 진단 행을 남기고 멈추며, 정상 행은 보존합니다.

## 폴더
- `docs/01_분류기준.md` 카테고리·심각도·감성 기준과 경계 규칙
- `docs/03_사고대응시나리오.md` 공지 오기 → 급증 감지 → 정정 → 재발 방지 한 장
- `docs/04_결과요약.md` 측정 결과와 한계
- `data/syn_voc*_gold*.csv` 합성 의견과 정답(`label_status=confirmed`만 사람이 확정)
- `data/pred_<model>[_b|_c]_<prompt>.csv` 모델 예측(Set A는 세트 표기 없음)
- `scripts/` 생성, 분류, 채점, 임베딩, 군집, 감지, 요약

## 실행
```bash
export PYTHONIOENCODING=utf-8
# 채점만(LLM 없음)
VOC_GOLD=syn_voc_gold_v3.csv python scripts/score.py gemma_cap2 gptoss_cap2
# 분류(LM Studio 필요)
VOC_PROMPT=cap2 python scripts/classify.py google/gemma-4-12b-qat mytag
# 임베딩 → 군집 → 급증 감지
VOC_EMB=m3 python scripts/embed.py a && VOC_EMB=m3 python scripts/cluster.py sweep a && VOC_EMB=m3 python scripts/detect.py oracle a   # 세 명령 모두에 VOC_EMB=m3이 필요(PowerShell은 $env:VOC_EMB='m3')
# 상용 API 분류와 비용(.env에 키 필요)
VOC_PROMPT=cap2 python scripts/classify_api.py claude claude-haiku-5-5 mytag && python scripts/cost.py mytag 0.10 0.50
# 회귀 검사: 기준 대비 후보가 맞던 글을 틀리게 바꿨는지 세 세트에서 확인
bash scripts/eval_all.sh gemma_cap gemma_cap2   # 저장된 예시는 기준보다 나빠진 항목이 있어 FAIL, 종료 코드 1이 정상
python scripts/eval_gate.py syn_voc_gold_v3.csv gemma_cap2 gemma_cap2_schema   # 한 세트만
# 담당 조직용 요약 초안(LM Studio에 Gemma 필요, VOC_REUSE=1이면 LLM 없이 머리말만 다시 계산)
python scripts/summarize.py
# 형식 실패 원인 확인과 재시도 실험
python scripts/probe_fail.py google/gemma-4-12b-qat gemma_cap2
VOC_MAX_TOKENS=12000 python scripts/retry_fail.py google/gemma-4-12b-qat gemma_cap2
```
환경 변수: `VOC_SET=b`(classify.py·score.py만 읽음. Set C나 classify_api.py는 `VOC_GOLD=<파일>`로 고름), `VOC_GOLD=<파일>`, `VOC_PROMPT=cap|cap2|cap3|cap4`, `VOC_RETRY=0|1`, `VOC_MAX_TOKENS`, `VOC_SCHEMA=1`(LM Studio JSON 스키마), `VOC_API_SLEEP`·`VOC_RESUME=1`(`classify_api.py`에서는 API 호출 간격, 오류 행만 다시 호출. `classify.py`에서는 같은 실험이면 완료한 행을 건너뛰고 형식 오류·요청 실패·누락만 다시 처리. 같은 태그로 다른 모델·프롬프트·입력을 돌릴 때는 쓰지 말고 새 태그를 쓴다), `VOC_TIMEOUT`(classify.py 요청 제한 시간, 기본 600초), `VOC_EFFORT`(Claude effort, 기본 low), `VOC_EMB=m3`(bge-m3 임베딩, embed·cluster·detect가 같이 읽음), `VOC_EMB_ID`(embed.py만, 기본 bge-m3), `VOC_CENTER=1`(언어별 평균 벡터를 빼고 군집), `VOC_REUSE=1`·`VOC_DRY=1`(summarize.py: 기존 본문 재사용, LLM 없이 시험). Qwen3는 프롬프트 끝에 `/no_think`. 프롬프트 문구는 `scripts/prompts.py`.

## 후속 실험: 프롬프트 재측정
기존 결과는 그대로 두고 덧붙였습니다. 합성 의견 310건(세트 A·B·C)을 Gemma 4 12B와 gpt-oss 20B로 다시 분류했습니다. `cap3`은 감성(neu) 정의와 경계 규칙을 더한 프롬프트, `cap4`는 `cap3`에서 감성 문장 하나만 바꾼 프롬프트입니다(`scripts/prompts.py`).

| 모델 | 프롬프트 | 감성 맞힘(/310) | 정답 중립 맞힘(/93) |
|---|---|---|---|
| Gemma | cap2 → cap3 → cap4 | 220 → 258 → 250 | 10 → 78 → 54 |
| gpt-oss | cap2 → cap3 → cap4 | 218 → 231 → 232 | 2 → 32 → 17 |

감성 줄 원문:

```
cap2 (처음)
감성: pos / neu / neg (어조만. 심각도와 독립)

cap3 (남김)
감성(어조만, 심각도와 독립): neg 짜증·화·욕설·비난·위협·빈정댐이 보임 / neu 감정 표현 없이 사실을 말하거나 정중하게 요청·질문함(심각한 문제여도, "ㅠㅠ"가 붙은 정중한 부탁도 neu) / pos 칭찬·기쁨

cap4 (되돌림, cap3에서 이 줄만 교체)
감성(어조만, 심각도와 독립): neg 짜증·화·욕설·비난·위협·빈정댐이 보이거나, 실망·아쉬움·지루함·억울함을 직접 말함 / neu 접속·결제·점검·제재 같은 사실을 전하고 확인·처리를 부탁함(당황·걱정 한마디나 "ㅠㅠ"가 있어도 neu) / pos 칭찬·기쁨
```
cap3 → cap4에서 바뀐 곳: neg에 "실망·아쉬움·지루함·억울함을 직접 말함"을 더했고, neu의 설명을 "감정 표현 없이 사실을 말하거나 정중하게 요청·질문함(심각한 문제여도 …)"에서 "접속·결제·점검·제재 같은 사실을 전하고 확인·처리를 부탁함(당황·걱정 한마디나 …)"으로 바꿨다. 원문은 `scripts/prompts.py`(`CAP2_RULES`·`BASE`, `CAP3`, `CAP4`).

- `cap3`은 남겼고 `cap4`는 되돌렸습니다. `cap4`는 정답이 부정인 글을 중립으로 읽는 오류를 줄였지만(Gemma 32 → 18, gpt-oss 16 → 1) 정답이 중립인 글을 부정으로 읽는 오류가 늘어(Gemma 11 → 35, gpt-oss 56 → 71) 합계가 오르지 않았습니다.
- `cap3`에서 gpt-oss의 심각도 정답 수는 275 → 267로 내려갔습니다(원인 미확인).
- 프롬프트마다 한 번씩만 돌려 반복 흔들림은 재지 않았습니다(미확인). 합성 데이터이고 Set A는 규칙을 뽑은 세트라 낙관적입니다.
