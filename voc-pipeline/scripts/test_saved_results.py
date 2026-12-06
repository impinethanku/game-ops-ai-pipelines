"""VOC 분류 실패·재개와 채점 범위 회귀 시험. LM Studio 호출 없음."""
import csv
import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import classify
import score

VALID_RESPONSE = {"choices": [{"message": {"content": '{"category":"BUG","severity":"S3","sentiment":"neu"}'},
                                "finish_reason": "stop"}]}


def reply(payload=VALID_RESPONSE):
    return io.BytesIO(json.dumps(payload).encode())


class SavedResultsTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(directory)
        self.data = root / "data"
        self.data.mkdir()
        self.enterContext(patch.object(classify, "ROOT", root))
        self.enterContext(patch.object(score, "ROOT", root))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.rows = [{"id": f"ID-{i}", "text": f"Synthetic text {i}", "label_status": "confirmed",
                      "ambiguous": "false", "gold_category": "BUG", "gold_severity": "S3",
                      "gold_sentiment": "neu"} for i in range(3)]
        self.write(self.data / "syn_voc_gold.csv", self.rows)
        self.pred_path = self.data / "pred_trial.csv"

    def write(self, path, rows):
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def run_classify(self, responses, *args):
        with (patch("sys.argv", ["classify.py", *args]),
              patch.object(classify.urllib.request, "urlopen", side_effect=responses) as request,
              redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
            status = classify.main()
        return status, request.call_count

    def run_score(self):
        with (patch("sys.argv", ["score.py", "trial"]),
              redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO())):
            status = score.main()
        return status, stdout.getvalue()

    def test_network_failure_and_resume(self):
        self.assertEqual(self.run_classify(
            [reply(), urllib.error.URLError("connection failed")], "model", "trial"), (1, 2))
        _, previous = classify.read_csv(self.pred_path, classify.FIELDS)
        self.assertEqual([row["finish"] for row in previous], ["stop", "error:connection"])
        status, output = self.run_score()
        self.assertEqual(status, 1)
        self.assertIn("누락 ID 1건", output)
        self.assertIn("API 요청 미완료 1건", output)
        self.assertNotIn("카테고리", output)
        initial = self.pred_path.read_bytes()
        self.assertEqual(self.run_classify([], "model", "trial"), (1, 0))
        self.assertEqual(self.pred_path.read_bytes(), initial)
        with patch.dict(os.environ, {"VOC_RESUME": "1"}):
            self.assertEqual(self.run_classify([], "other-model", "trial"), (1, 0))
            self.assertEqual(self.run_classify([reply(), reply()], "model", "trial"), (0, 2))
            self.assertEqual(self.run_classify([], "model", "trial", "1"), (0, 0))
        _, resumed = classify.read_csv(self.pred_path, classify.FIELDS)
        self.assertEqual(resumed[0], previous[0])
        self.assertEqual(len(resumed), 3)
        self.assertIn("카테고리 3/3", self.run_score()[1])

    def test_timeout_and_format_responses(self):
        self.assertEqual(self.run_classify([TimeoutError()], "model", "trial"), (1, 1))
        _, previous = classify.read_csv(self.pred_path, classify.FIELDS)
        self.assertEqual(previous[0]["finish"], "error:timeout")
        bad_label = {"choices": [{"message": {"content": '{"category":[],"severity":"S3","sentiment":"neu"}'}}]}
        with patch.dict(os.environ, {"VOC_RESUME": "1"}):
            self.assertEqual(self.run_classify([reply({}), reply(bad_label)], "model", "trial", "1"), (1, 2))
            _, failed = classify.read_csv(self.pred_path, classify.FIELDS)
            self.assertEqual((failed[0]["needs_review"], failed[0]["tries"]), ("1", "2"))
            self.assertEqual(self.run_classify([reply(bad_label), reply()], "model", "trial", "1"), (0, 2))

    def test_lock_prevents_concurrent_output(self):
        with classify.output_lock(self.pred_path):
            self.assertEqual(self.run_classify([], "model", "trial"), (1, 0))
        self.assertEqual(self.run_classify([reply()], "model", "trial", "1"), (0, 1))

    def test_duplicate_unknown_and_missing_ids(self):
        row = {"id": "ID-0", "pred_category": "BUG", "pred_severity": "S3", "pred_sentiment": "neu",
               "sec": "0", "raw": ""}
        self.write(self.pred_path, [row, row, dict(row, id="extra")])
        status, output = self.run_score()
        self.assertEqual(status, 1)
        for diagnostic in ("중복 ID 1건", "누락 ID 2건", "정답에 없는 ID 1건"):
            self.assertIn(diagnostic, output)
        self.assertNotIn("카테고리", output)

    def test_old_partial_csv_and_terminal_format_failure(self):
        row = {"id": "ID-0", "pred_category": "BUG", "pred_severity": "S3", "pred_sentiment": "neu",
               "sec": "2.3", "raw": "old format"}
        self.write(self.pred_path, [row])
        with patch.dict(os.environ, {"VOC_RESUME": "1", "VOC_RETRY": "0"}):
            self.assertEqual(self.run_classify([reply({}), reply()], "model", "trial"), (1, 2))
        _, rows = classify.read_csv(self.pred_path, classify.FIELDS)
        self.assertEqual({key: rows[0][key] for key in row}, row)
        status, output = self.run_score()
        self.assertEqual(status, 0)
        self.assertIn("형식 실패·검수 필요 1건", output)
        self.assertIn("카테고리 2/3", output)


if __name__ == "__main__":
    unittest.main()
