#!/bin/bash
# cap3(prompt-engineer A안, 2026-11-28) 재측정. 순서: 검증용 Set B -> C -> A(규칙 출처라 낙관적). Gemma 먼저, 그다음 gpt-oss(두 LLM 동시 로드 금지). 합성 데이터.
# Gemma는 cap2 비교 대상(gemma_cap2_long, gemma_b_cap2_long, gemma_c_cap2)과 같은 설정(컨텍스트 16384, max_tokens 12000), gpt-oss는 기본 4000.
# 정답: A syn_voc_gold_v3.csv, B syn_voc_b_gold_v3.csv, C syn_voc_c_gold.csv (cap2와 같음). 이미 다 찬 pred 파일은 건너뛴다.
# 2026-11-28: LM Studio 기본 PARALLEL 4는 컨텍스트를 요청마다 나눠 긴 추론이 "Context size has been exceeded"(HTTP 400)로 끊긴다 -> --parallel 1. 큐는 하나만 돌릴 것.
# 사용: nohup bash scripts/run_cap3.sh > data/cap3_run.log 2>&1 < /dev/null &   (끝나면 data/cap3.done)
cd "$(dirname "$0")/.." || exit 1
export PYTHONIOENCODING=utf-8 VOC_PROMPT=cap3
rm -f data/cap3.done
full() { [ -f "data/pred_$1.csv" ] && [ "$(wc -l < data/pred_$1.csv)" -ge "$2" ]; }
run() { full "$2" "$4" && return; echo "$(date +%T) start $2"; VOC_GOLD=$3 python scripts/classify.py "$1" "$2" > "data/classify_$2.log" 2>&1; echo "$(date +%T) end $2"; }
lms unload --all
lms load google/gemma-4-12b-qat -c 16384 --parallel 1 --ttl 600 -y
export VOC_MAX_TOKENS=12000
run google/gemma-4-12b-qat gemma_b_cap3 syn_voc_b_gold_v3.csv 81
run google/gemma-4-12b-qat gemma_c_cap3 syn_voc_c_gold.csv 81
run google/gemma-4-12b-qat gemma_cap3 syn_voc_gold_v3.csv 151
unset VOC_MAX_TOKENS
lms unload --all
lms load openai/gpt-oss-20b --parallel 1 --ttl 600 -y
run openai/gpt-oss-20b gptoss_b_cap3 syn_voc_b_gold_v3.csv 81
run openai/gpt-oss-20b gptoss_c_cap3 syn_voc_c_gold.csv 81
run openai/gpt-oss-20b gptoss_cap3 syn_voc_gold_v3.csv 151
lms unload --all
touch data/cap3.done
echo done
