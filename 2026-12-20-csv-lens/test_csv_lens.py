import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from csv_lens import dashboard, main, profile


class ProfileTests(unittest.TestCase):
    def test_sample(self):
        with Path(__file__).with_name("sample.csv").open() as f:
            r = profile(f, ["amount"])
        self.assertEqual((r["rows"], r["duplicates"], r["missing"], r["invalid"]), (6, 1, 2, 1))

    def test_empty(self):
        for data in ["", "a,b\n", ",b\n1,2", "a, a\n1,2"]:
            with self.assertRaises(ValueError):
                profile(io.StringIO(data))

    def test_width(self):
        with self.assertRaises(ValueError):
            profile(io.StringIO("a,b\n1"))

    def test_quotes(self):
        r = profile(io.StringIO('a,b\n"x,y","z\nq"\n'))
        self.assertEqual(r["status"], "pass")

    def test_duplicates(self):
        self.assertEqual(profile(io.StringIO("x\n a\na\na\n"))["duplicates"], 2)

    def test_nonfinite(self):
        r = profile(io.StringIO("x\nNaN\n-inf\n2e4\n"), ["x"])
        self.assertEqual(r["invalid"], 2)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            profile(io.StringIO("x\n2"), ["missing"])

    def test_privacy(self):
        r = profile(io.StringIO("<script>\nsecret_value"), ["<script>"])
        self.assertNotIn("secret_value", json.dumps(r) + dashboard(r))
        self.assertNotIn("<script>", dashboard(r))
        self.assertIn("&lt;script&gt;", dashboard(r))

    def test_limit(self):
        with patch("csv_lens.MAX_ROWS", 1), self.assertRaises(ValueError):
            profile(io.StringIO("x\na\nb"))

    def test_blank_column(self):
        r = profile(io.StringIO("x,y\n ,1"))
        self.assertEqual(r["columns"][0]["kind"], "empty")


class CommandTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "input.csv"

    def run_cli(self, *args):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
            code = main([str(self.path), *args])
        return code, out.getvalue()

    def test_bom(self):
        self.path.write_bytes(b"\xef\xbb\xbfx\n5")
        code, data = self.run_cli("--strict", "--numeric", "x")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(data)["status"], "pass")

    def test_strict(self):
        self.path.write_text("x\na\na")
        self.assertEqual(self.run_cli("--strict")[0], 1)
        self.assertEqual(self.run_cli()[0], 0)

    def test_no_overwrite(self):
        self.path.write_text("x\na")
        self.assertEqual(self.run_cli("--html", str(self.path))[0], 2)
        self.assertEqual(self.path.read_text(), "x\na")

    def test_bad_input(self):
        for raw in [b'x\n"missing quote', b'x\n\xff']:
            self.path.write_bytes(raw)
            self.assertEqual(self.run_cli(), (2, ""))

    def test_size(self):
        self.path.write_text("x\na")
        with patch("csv_lens.MAX_BYTES", 2):
            self.assertEqual(self.run_cli()[0], 2)


if __name__ == "__main__":
    unittest.main()
