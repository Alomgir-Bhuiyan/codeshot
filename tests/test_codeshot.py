import json
import os
import tempfile
import unittest

from PIL import Image

import codeshot


class ParseRowsTests(unittest.TestCase):
    def test_marks_and_line_numbers(self):
        rows = codeshot.parse_rows("  a\n+ b\n- c\nd", 10)
        self.assertEqual(rows, [
            (" ", 10, 10, "a"),
            ("+", None, 11, "b"),
            ("-", 11, None, "c"),
            (" ", 12, 12, "d"),
        ])

    def test_empty_diff_lines_and_tabs(self):
        rows = codeshot.parse_rows("+\n-\n  \tx", 1)
        self.assertEqual(rows, [
            ("+", None, 1, ""),
            ("-", 1, None, ""),
            (" ", 2, 2, "  x"),
        ])


class WrapPiecesTests(unittest.TestCase):
    def test_wraps_across_colored_pieces(self):
        pieces = [("abcd", "#fff"), ("efgh", "#0f0"), ("ij", "#f00")]
        self.assertEqual(
            codeshot.wrap_pieces(pieces, 5),
            [[("abcd", "#fff"), ("e", "#0f0")], [("fgh", "#0f0"), ("ij", "#f00")]],
        )


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_render_creates_png(self):
        path = os.path.join(self.tmp.name, "sample.png")
        code = "  def hello():\n+     return 'world'\n"
        cfg = codeshot.Config(title="hello.py", language="python")
        self.assertEqual(codeshot.render(code, cfg, path), path)
        with Image.open(path) as img:
            self.assertEqual(img.mode, "RGBA")
            self.assertGreater(img.width, 0)
            self.assertGreater(img.height, 0)

    def test_render_light_theme_plain_text(self):
        path = os.path.join(self.tmp.name, "plain.png")
        cfg = codeshot.Config(
            theme="light", language="", line_numbers=False, signs=False
        )
        codeshot.render("just text", cfg, path)
        with Image.open(path) as img:
            self.assertGreater(img.height, 0)

    def test_render_all_examples(self):
        config = os.path.join(os.path.dirname(codeshot.__file__), "examples", "images.json")
        with open(config, encoding="utf-8") as fh:
            blocks = [k for k in json.load(fh) if k != "_defaults"]
        out_dir = os.path.join(self.tmp.name, "out")
        created = codeshot.render_all(config, out_dir)
        self.assertEqual(len(created), len(blocks))
        for name in ("trivy-fix.png", "rust-error-handling.png"):
            self.assertTrue(os.path.isfile(os.path.join(out_dir, name)))

    def test_render_all_rejects_invalid_blocks(self):
        config = os.path.join(self.tmp.name, "bad.json")
        with open(config, "w", encoding="utf-8") as fh:
            json.dump({"broken": {"title": "no code here"}}, fh)
        with self.assertRaises(SystemExit):
            codeshot.render_all(config, os.path.join(self.tmp.name, "out"))

        with open(config, "w", encoding="utf-8") as fh:
            json.dump({"broken": {"code": "x", "bogus": 1}}, fh)
        with self.assertRaises(SystemExit):
            codeshot.render_all(config, os.path.join(self.tmp.name, "out"))


if __name__ == "__main__":
    unittest.main()
