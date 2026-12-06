# 보관 결과 23건 검수 판정 대조

평가 기준은 CASE.md의 대상 용어 공식 표기 일치다. 기존 measure.py가 사용한 대소문자·공백 무시 기준도 적용했다.
정답은 mhw_poedb_terms.csv의 실험 ID에 대응하는 영어·일본어·스페인어 필드를 확인했다.
manual_answer_key_ko.json은 한국어 15문장의 별도 합성 시험 키다. 이 표의 몬헌 baseline 응답에는 직접 적용할 시험 키가 없다.
score_overrides.tsv의 Gemini 공지체 62번 보정은 한국어 응급약 G에 해당한다. 같은 번호의 일본어 출력은 용어집으로 독립 판정했다.

개선 15건, 새 오탐 8건(수정 후 해소), 판단 불가 0건. 복수형을 허용하는 채점 기준을 만들 경우 Hierba 10건은 다시 검토할 수 있다.

| 보관 실험 파일 | ID | 언어 | 용어집 ID | 공식명 | 출력 표기 | 1차 분류 | 근거 | 수정 후 일치 |
|---|---:|---|---|---|---|---|---|---|
| claude-haiku-5-5_baseline_mhw.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| gemini-3.5-flash-lite_baseline_mhw.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| gemini-3.5-flash-lite_baseline_mhw_notice.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| gemini-3.5-flash-lite_baseline_mhw_notice.json | 38 | es | mhw-item-36 | Helechoflor | helecho floral | 개선 | 공백을 빼도 helechofloral이며 끝의 al이 더 붙은 부분 일치다. | 불일치 |
| gemini-3.5-flash-lite_baseline_mhw_notice.json | 62 | ja | mhw-item-181 | 応急薬 | 応急薬グレート | 개선 | 별도 용어집 ID mhw-item-182의 다른 등급이다. | 불일치 |
| google_gemma-4-12b-qat_baseline_mhw.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| google_gemma-4-12b-qat_baseline_mhw.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| google_gemma-4-12b-qat_baseline_mhw.json | 39 | es | mhw-item-76 | Megabomba de barril | Mega Bomba de Barril | 새 오탐 | 공백과 대소문자 외 차이가 없다. | 일치 |
| google_gemma-4-12b-qat_baseline_mhw_notice.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| google_gemma-4-12b-qat_baseline_mhw_notice.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| google_gemma-4-12b-qat_baseline_mhw_notice.json | 69 | es | mhw-item-78 | Red | tempered … Net | 개선 | 영어 Net을 썼고 공식명 red는 tempered의 끝부분에만 들어 있다. | 불일치 |
| openai_gpt-oss-20b_baseline_mhw.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| openai_gpt-oss-20b_baseline_mhw.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| openai_gpt-oss-20b_baseline_mhw_notice.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| openai_gpt-oss-20b_baseline_mhw_notice.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| openai_gpt-oss-20b_baseline_mhw_notice.json | 69 | es | mhw-item-78 | Red | tempered … Net | 개선 | 영어 Net을 썼고 공식명 red는 tempered의 끝부분에만 들어 있다. | 불일치 |
| qwen3-14b_baseline_mhw.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| qwen3-14b_baseline_mhw.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| qwen3-14b_baseline_mhw_notice.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| qwen3-14b_baseline_mhw_notice.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| raon-1-mini_baseline_mhw_notice.json | 11 | es | mhw-item-15 | Meganutrientes | Mega Nutrientes | 새 오탐 | 공백만 제거하면 공식명과 동일하다. 기존 측정은 공백을 무시했다. | 일치 |
| raon-1-mini_baseline_mhw_notice.json | 25 | es | mhw-item-33 | Hierba | hierbas | 개선 | 문법상 자연스러운 복수형이다. 기존 정답표의 표기는 단수 Hierba이며 복수 표기가 포함되지 않았다. | 불일치 |
| raon-1-mini_baseline_mhw_notice.json | 69 | es | mhw-item-78 | Red | tempered … Net | 개선 | 영어 Net을 썼고 공식명 red는 tempered의 끝부분에만 들어 있다. | 불일치 |

두 차수의 검증 기록은 checker_revalidation_20261206.json과 checker_revalidation_followup_20261206.json이다. 원래 실험 JSON에는 변경을 적용하지 않았다.
