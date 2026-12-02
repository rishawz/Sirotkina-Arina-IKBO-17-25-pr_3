"""Тесты интерфейса командной строки и примеров."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from confconv.cli import EXIT_ERROR, EXIT_OK, convert, main

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
EXPECTED_ARGPARSE_EXIT = 2


class CliTest(unittest.TestCase):
    """Проверяет запуск из консоли с ключами -i/-o и коды возврата."""
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.input = Path(self.directory.name) / "in.cfg"
        self.output = Path(self.directory.name) / "out.xml"

    def run_main(self):
        stderr = io.StringIO()
        arguments = ["--input", str(self.input), "--output", str(self.output)]
        with contextlib.redirect_stderr(stderr):
            code = main(arguments)
        return code, stderr.getvalue()

    def test_success(self):
        self.input.write_text("def a := 1.;", encoding="utf-8")
        code, _ = self.run_main()
        self.assertEqual(code, EXIT_OK)
        self.assertIn("<number>1.0</number>", self.output.read_text("utf-8"))

    def test_short_keys(self):
        self.input.write_text("def a := 1.;", encoding="utf-8")
        code = main(["-i", str(self.input), "-o", str(self.output)])
        self.assertEqual(code, EXIT_OK)
        self.assertTrue(self.output.exists())

    def test_utf8_with_bom(self):
        self.input.write_text("def a := 'я';", encoding="utf-8-sig")
        code, _ = self.run_main()
        self.assertEqual(code, EXIT_OK)

    def test_syntax_error(self):
        self.input.write_text("def a := ;", encoding="utf-8")
        code, message = self.run_main()
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("синтаксическая ошибка", message)
        self.assertFalse(self.output.exists())

    def test_evaluation_error(self):
        self.input.write_text("def a := ^[+ b 1.];", encoding="utf-8")
        code, message = self.run_main()
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("не объявлена", message)

    def test_missing_input_file(self):
        code, message = self.run_main()
        self.assertEqual(code, EXIT_ERROR)
        self.assertIn("Ошибка", message)

    def test_missing_arguments(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as context:
                main([])
        self.assertEqual(context.exception.code, EXPECTED_ARGPARSE_EXIT)


class ExamplesTest(unittest.TestCase):
    """Сверяет, что все примеры в examples/ дают эталонный XML."""
    def test_examples_match_expected_xml(self):
        sources = sorted(EXAMPLES_DIR.glob("*.cfg"))
        self.assertTrue(sources)
        for source in sources:
            with self.subTest(example=source.name):
                text = source.read_text(encoding="utf-8")
                expected = source.with_suffix(".xml").read_text("utf-8")
                self.assertEqual(convert(text), expected)


if __name__ == "__main__":
    unittest.main()
