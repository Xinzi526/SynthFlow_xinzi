import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestSynthFlowIntegration(unittest.TestCase):
    def test_cli_single_turn_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = subprocess.run(
                [
                    sys.executable,
                    "main.py",
                    "--query",
                    "给我一个稳健投资组合建议",
                    "--storage-dir",
                    temp_dir,
                ],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            runs_path = Path(temp_dir) / "runs.jsonl"
            self.assertTrue(runs_path.exists())

        self.assertEqual(result.returncode, 0)
        self.assertIn("Intent: decision", result.stdout)
        self.assertIn("StructuredSample:", result.stdout)
        self.assertIn('"type": "investment_plan"', result.stdout)
        self.assertIn("Evaluation:", result.stdout)
        self.assertIn("Persistence:", result.stdout)
        self.assertIn('"status": "passed"', result.stdout)

    def test_cli_interactive_multi_turn_session(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = subprocess.run(
                [sys.executable, "main.py", "--storage-dir", temp_dir],
                cwd=PROJECT_ROOT,
                input="给我一个稳健投资组合建议\n再保守一点\nexit\n",
                capture_output=True,
                text=True,
                check=False,
            )

            runs_path = Path(temp_dir) / "runs.jsonl"
            self.assertTrue(runs_path.exists())

        self.assertEqual(result.returncode, 0)
        self.assertIn("进入多轮对话模式", result.stdout)
        self.assertGreaterEqual(result.stdout.count("Intent:"), 2)
        self.assertIn("前 1 轮对话上下文", result.stdout)

    def test_cli_invalid_query_returns_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = subprocess.run(
                [sys.executable, "main.py", "--query", "   ", "--storage-dir", temp_dir],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 1)
        self.assertIn("query must not be empty", result.stderr.lower())


if __name__ == "__main__":
    unittest.main()
