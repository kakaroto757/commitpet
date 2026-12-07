"""Testes da revisão estática de código (sem IA)."""

import tempfile
import unittest
from pathlib import Path

from commitpet import review


class LanguageTests(unittest.TestCase):
    def test_by_extension(self):
        self.assertEqual(review.detect_language(Path("a.py")), "Python")
        self.assertEqual(review.detect_language(Path("a.tsx")), "TypeScript")
        self.assertEqual(review.detect_language(Path("a.json")), "JSON")

    def test_by_shebang(self):
        self.assertEqual(review.detect_language(Path("run"), "#!/usr/bin/env python3"), "Python")
        self.assertEqual(review.detect_language(Path("run"), "#!/bin/bash"), "Shell")
        self.assertEqual(review.detect_language(Path("run"), "#!/usr/bin/node"), "JavaScript")

    def test_unknown(self):
        self.assertIsNone(review.detect_language(Path("arquivo.xyz")))


class PythonTests(unittest.TestCase):
    def findings(self, source):
        return review._check_python(source)

    def test_syntax_error(self):
        found = self.findings("def quebrada(:\n    pass\n")
        self.assertTrue(any(f.severity == "bug" and "sintaxe" in f.message for f in found))

    def test_bare_except(self):
        found = self.findings("try:\n    x = 1\nexcept:\n    pass\n")
        self.assertTrue(any("except sem tipo" in f.message for f in found))

    def test_silent_except(self):
        found = self.findings("try:\n    x = 1\nexcept Exception:\n    pass\n")
        self.assertTrue(any("except silencioso" in f.message for f in found))

    def test_typed_except_is_fine(self):
        found = self.findings("try:\n    x = 1\nexcept ValueError:\n    x = 0\n")
        self.assertFalse(any("except" in f.message for f in found))

    def test_mutable_default(self):
        found = self.findings("def f(items=[]):\n    return items\n")
        self.assertTrue(any("mutável" in f.message for f in found))

    def test_compare_with_none(self):
        found = self.findings("if x == None:\n    pass\n")
        self.assertTrue(any("None" in f.message for f in found))

    def test_is_with_literal(self):
        found = self.findings('if x is "abc":\n    pass\n')
        self.assertTrue(any("'is' com literal" in f.message for f in found))

    def test_is_with_bool_is_allowed(self):
        found = self.findings("if x is True:\n    pass\n")
        self.assertFalse(any("'is' com literal" in f.message for f in found))

    def test_duplicate_dict_key(self):
        found = self.findings('d = {"a": 1, "a": 2}\n')
        self.assertTrue(any("duplicada" in f.message for f in found))

    def test_zero_is_not_false(self):
        found = self.findings("if x == 0:\n    pass\n")
        self.assertFalse(any("True/False" in f.message for f in found))

    def test_eval(self):
        found = self.findings("eval('1 + 1')\n")
        self.assertTrue(any(f.severity == "risco" for f in found))

    def test_unused_import(self):
        found = self.findings("import os\n\nx = 1\n")
        self.assertTrue(any("import não usado" in f.message for f in found))

    def test_used_import_is_not_flagged(self):
        found = self.findings("import os\n\nprint(os.getcwd())\n")
        self.assertFalse(any("import não usado" in f.message for f in found))

    def test_future_import_is_not_flagged(self):
        found = self.findings("from __future__ import annotations\n\nx: int = 1\n")
        self.assertFalse(any("import não usado" in f.message for f in found))

    def test_unreachable_code(self):
        found = self.findings("def f():\n    return 1\n    x = 2\n")
        self.assertTrue(any("inalcançável" in f.message for f in found))

    def test_open_without_close(self):
        found = self.findings("f = open('a.txt')\n")
        self.assertTrue(any("open()" in f.message for f in found))

    def test_clean_code_has_no_findings(self):
        found = self.findings(
            "def soma(a, b):\n"
            "    '''Soma dois números.'''\n"
            "    return a + b\n"
        )
        self.assertEqual(found, [])


class JavaScriptTests(unittest.TestCase):
    def test_loose_equality(self):
        found = review._check_javascript("if (a == b) { console.log(1); }\n")
        self.assertTrue(any("igualdade fraca" in f.message for f in found))

    def test_assignment_in_if(self):
        found = review._check_javascript("if (x = 1) { }\n")
        self.assertTrue(any("atribuição" in f.message for f in found))

    def test_comparison_in_if_is_fine(self):
        found = review._check_javascript("if (x === 1) { }\n")
        self.assertFalse(any("atribuição" in f.message for f in found))

    def test_unbalanced_braces(self):
        found = review._check_javascript("function f() {\n  return 1;\n")
        self.assertTrue(any("nunca foi fechado" in f.message for f in found))

    def test_strings_do_not_break_balance(self):
        found = review._check_javascript('const s = "{{{";\n')
        self.assertFalse(any("fecha" in f.message or "nunca" in f.message for f in found))

    def test_regex_literal_is_not_equality(self):
        found = review._check_javascript("const r = /==\\s*None/g;\n")
        self.assertFalse(any("igualdade fraca" in f.message for f in found))

    def test_regex_with_brackets_does_not_break_balance(self):
        found = review._check_javascript("const r = /[)]/;\n")
        self.assertFalse(any("fecha" in f.message or "nunca" in f.message for f in found))


class CLikeTests(unittest.TestCase):
    def test_gets(self):
        found = review._check_c_like("char buf[10];\ngets(buf);\n", "C")
        self.assertTrue(any("gets" in f.message for f in found))

    def test_unbalanced_braces(self):
        found = review._check_c_like("int main() {\n  return 0;\n", "C")
        self.assertTrue(any("nunca foi fechado" in f.message for f in found))

    def test_rust_unwrap(self):
        found = review._check_c_like("let x = algo().unwrap();\n", "Rust")
        self.assertTrue(any("unwrap" in f.message for f in found))


class ShellTests(unittest.TestCase):
    def test_rm_rf_with_unquoted_variable(self):
        found = review._check_shell("rm -rf $DIR\n")
        self.assertTrue(any("rm -rf" in f.message for f in found))

    def test_quoted_variable_is_fine(self):
        found = review._check_shell('rm -rf "$DIR"\n')
        self.assertFalse(any("rm -rf" in f.message for f in found))


class JsonTests(unittest.TestCase):
    def test_invalid_json(self):
        found = review._check_json('{"a": }')
        self.assertTrue(any("JSON inválido" in f.message for f in found))

    def test_duplicate_key(self):
        found = review._check_json('{\n  "a": 1,\n  "a": 2\n}')
        self.assertTrue(any("duplicada" in f.message for f in found))
        self.assertTrue(any(f.line == 3 for f in found))


class OtherFormatTests(unittest.TestCase):
    def test_conflict_markers(self):
        found = review._generic_checks("<<<<<<< HEAD\nx = 1\n=======\ny = 2\n>>>>>>> branch\n")
        self.assertEqual(len(found), 2)
        self.assertTrue(all(f.severity == "bug" for f in found))

    def test_yaml_tabs(self):
        found = review._check_yaml("chave:\n\tvalor: 1\n")
        self.assertTrue(found)

    def test_unclosed_markdown_fence(self):
        found = review._check_markdown("# título\n```python\nprint(1)\n")
        self.assertTrue(found)

    def test_closed_markdown_fence_is_fine(self):
        found = review._check_markdown("```python\nprint(1)\n```\n")
        self.assertEqual(found, [])

    def test_sql_delete_without_where(self):
        found = review._check_sql("DELETE FROM users;\n")
        self.assertTrue(any("WHERE" in f.message for f in found))

    def test_sql_delete_with_where_is_fine(self):
        found = review._check_sql("DELETE FROM users WHERE id = 1;\n")
        self.assertEqual(found, [])

    @unittest.skipIf(review.tomllib is None, "tomllib só existe no Python 3.11+")
    def test_invalid_toml(self):
        found = review._check_toml("nome = \n")
        self.assertTrue(found)


class ReviewFileTests(unittest.TestCase):
    def test_reviews_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "exemplo.py"
            path.write_text("import os\n", encoding="utf-8")
            report = review.review_file(path)
            self.assertIsNotNone(report)
            self.assertEqual(report.language, "Python")
            self.assertTrue(report.findings)

    def test_skips_unknown_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "arquivo.xyz"
            path.write_text("nada", encoding="utf-8")
            self.assertIsNone(review.review_file(path))

    def test_skips_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "binario.py"
            path.write_bytes(b"\x00\x01\x02")
            self.assertIsNone(review.review_file(path))

    def test_collect_files_from_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "b.py").write_text("y = 2\n", encoding="utf-8")
            found = review.collect_files(root)
            self.assertEqual([path.name for path in found], ["a.py"])


if __name__ == "__main__":
    unittest.main()
