"""배치 잠금(data/batch.lock)을 잡고 명령을 실행한다. 다른 배치가 잡고 있으면 종료 코드 1. steps.sh가 부른다.
OS 파일 잠금이라 프로세스가 강제로 끝나도 풀린다. 종료 신호(SIGTERM)는 배치에 넘기고, 배치가 끝난 뒤에 잠금을 푼다."""
import os
import signal
import subprocess
import sys

from classify import ROOT, output_lock

try:
    with output_lock(ROOT / "data" / "batch"):
        batch = subprocess.Popen(sys.argv[1:], env={**os.environ, "VOC_BATCH": "1"})
        signal.signal(signal.SIGTERM, lambda *_: batch.terminate())
        sys.exit(batch.wait())
except ValueError:
    sys.exit("다른 배치가 실행 중이라 시작하지 않음")
