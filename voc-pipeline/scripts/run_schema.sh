#!/bin/bash
# 2026-11-19 JSON 스키마 강제 실험: Gemma Set A cap2, 재시도 없음(이전 gemma_cap2와 같은 조건 + response_format만 추가). 합성 데이터.
# 사용: nohup bash scripts/run_schema.sh > data/schema_run.log 2>&1 < /dev/null &   (모두 성공하면 data/schema.done)
cd "$(dirname "$0")/.." || exit 1
. scripts/steps.sh
export VOC_PROMPT=cap2 VOC_SCHEMA=1 VOC_RETRY=0
rm -f data/schema.done
measure google/gemma-4-12b-qat gemma_cap2_schema syn_voc_gold_v3.csv
touch data/schema.done
echo done
