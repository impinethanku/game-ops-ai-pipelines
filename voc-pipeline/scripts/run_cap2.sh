#!/bin/bash
# cap2 재측정(02 4단계): 새 심각도 경계 규칙 프롬프트 + 정답 v3. Gemma 먼저, 그다음 gpt-oss(두 LLM 동시 로드 금지). 합성 데이터.
# 사용: nohup bash scripts/run_cap2.sh > data/cap2_run.log 2>&1 < /dev/null &   (모두 성공하면 data/cap2_v3.done)
cd "$(dirname "$0")/.." || exit 1
. scripts/steps.sh
export VOC_PROMPT=cap2
rm -f data/cap2_v3.done
load google/gemma-4-12b-qat
measure google/gemma-4-12b-qat gemma_cap2 syn_voc_gold_v3.csv
measure google/gemma-4-12b-qat gemma_b_cap2 syn_voc_b_gold_v3.csv
load openai/gpt-oss-20b
measure openai/gpt-oss-20b gptoss_cap2 syn_voc_gold_v3.csv
measure openai/gpt-oss-20b gptoss_b_cap2 syn_voc_b_gold_v3.csv
touch data/cap2_v3.done
echo done
