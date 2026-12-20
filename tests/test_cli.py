import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestCatalog(unittest.TestCase):
    def invoke(self, path="-", data=b""):
        return subprocess.run(
            [sys.executable, "-BS", "-m", "codemode_eval", "token-budget", path],
            input=data,
            capture_output=True,
            timeout=10,
            check=False,
        )

    def test_file_and_standard_input_agree(self):
        data = b'[{"name":"a"},{"name":"b"}]'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tools.json"
            path.write_bytes(data)
            result = self.invoke(str(path))
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"tools=2 ", result.stdout)
        self.assertEqual(result.stdout, self.invoke(data=data).stdout)

    def test_reject_invalid_catalogs(self):
        for data in (
            b"null",
            b"{}",
            b"[1]",
            b'[{"PRIVATE":',
            b'[{"x":NaN}]',
            b'[{"x":1e400}]',
            b'[{"schema":{"x":1,"x":2}}]',
        ):
            with self.subTest(data=data):
                result = self.invoke(data=data)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)
                self.assertNotIn(b"PRIVATE", result.stderr)

    def test_invalid_bytes_rejected_on_both_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRIVATE.json"
            for data in (
                b'[{"name":"\xff"}]',
                "[]".encode("utf-16"),
                "[]".encode("utf-32"),
            ):
                path.write_bytes(data)
                for result in (self.invoke(data=data), self.invoke(str(path))):
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")
                    self.assertNotIn(b"Traceback", result.stderr)
                    self.assertNotIn(b"PRIVATE", result.stderr)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.invoke(str(Path(tmp) / "PRIVATE.json"))
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"PRIVATE", result.stderr)
        self.assertEqual(result.stdout, b"")
