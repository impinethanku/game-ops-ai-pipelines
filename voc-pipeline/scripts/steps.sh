# run_*.sh가 같이 쓰는 함수. 필수 단계가 하나라도 실패하면 거기서 멈춘다.
# 그래서 맨 끝의 data/<이름>.done은 모든 단계가 끝났을 때만 생긴다.
set -eo pipefail
export PYTHONIOENCODING=utf-8

# 모델을 바꿔 올리므로 배치는 한 번에 하나만 돌린다. 배치가 부른 다른 배치는 같은 잠금을 쓴다.
if [ -z "$VOC_BATCH" ]; then
  if ! mkdir data/batch.lock 2>/dev/null; then
    if kill -0 "$(cat data/batch.lock/pid 2>/dev/null)" 2>/dev/null; then echo "다른 배치가 실행 중이라 시작하지 않음"; exit 1; fi
  fi
  echo $$ > data/batch.lock/pid
  export VOC_BATCH=$$
  trap 'rm -rf data/batch.lock' EXIT
fi

load() {  # 두 LLM을 동시에 올리지 않는다. 사용: load <모델> [lms load 옵션]
  lms unload --all || true
  lms load "$@" -y
}

# 사용: measure <모델> <tag> <정답 파일>. 이미 끝난 예측은 건너뛰고, 중간에 멈춘 예측은 이어서 돌린다.
# 다른 모델, 프롬프트, 설정, 입력으로 만든 예측이 같은 태그에 있으면 멈춘다.
measure() {
  local VOC_GOLD=$3; export VOC_GOLD
  if python scripts/check_pred.py "$1" "$2" > /dev/null 2>&1; then echo "$2 이미 끝남"; return; fi
  echo "$(date +%T) start $2"
  # 형식 실패가 있으면 classify.py는 1로 끝나므로, 끝까지 돌았는지는 저장된 파일로 확인한다.
  VOC_RESUME=1 python scripts/classify.py "$1" "$2" > "data/classify_$2.log" 2>&1 || true
  python scripts/check_pred.py "$1" "$2"
  echo "$(date +%T) end $2"
}
