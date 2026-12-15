"""Regression tests for the small helpers that keep analysis scripts byte-safe.

Written as stdlib ``unittest`` cases so they need no dependency beyond Python;
pytest collects them too. They cover the two failures the audit found:

* a ``.json``/``.md`` writer that silently flipped CRLF to LF and dirtied the
  tree on a verification run;
* a manual rerun script whose top-level execution made ``pytest`` fail during
  collection.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bench_env import write_text_preserving_eol  # noqa: E402


class WriteTextPreservingEolTests(unittest.TestCase):
    def test_crlf_file_stays_crlf_and_unchanged_returns_false(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.json"
            path.write_bytes(b'{\r\n  "a": 1\r\n}')
            self.assertFalse(write_text_preserving_eol(path, '{\n  "a": 1\n}'))
            self.assertEqual(path.read_bytes(), b'{\r\n  "a": 1\r\n}')

    def test_lf_file_stays_lf(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.json"
            path.write_bytes(b'{\n  "a": 1\n}')
            self.assertTrue(write_text_preserving_eol(path, '{\n  "a": 2\n}'))
            self.assertEqual(path.read_bytes(), b'{\n  "a": 2\n}')

    def test_new_file_defaults_to_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "new.json"
            self.assertTrue(write_text_preserving_eol(path, '{\n  "a": 1\n}'))
            self.assertEqual(path.read_bytes(), b'{\r\n  "a": 1\r\n}')


class RerunScriptImportTests(unittest.TestCase):
    def test_p27f_script_imports_without_running_against_a_scratch_tree(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "p27f_idempotency_test",
            ROOT / "rerun" / "p27f_idempotency_test.py",
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(callable(module.main))


class DeclaredCountPatternTests(unittest.TestCase):
    def test_modifiers_between_number_and_checks_are_recognised(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "verify_all_under_test",
            ROOT / "paper" / "verify_all.py",
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        patterns = module.CHECK_COUNT_PATTERNS

        # The audit found "59 executable checks" in README.md while L2, whose
        # pattern allowed only `automated`, reported every declaration correct.
        for text in ("59 executable checks", "62 automated checks", "62 checks"):
            self.assertTrue(
                any(pattern.search(text) for pattern in patterns),
                f"L2's patterns miss {text!r}",
            )


if __name__ == "__main__":
    unittest.main()
