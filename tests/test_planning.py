import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.tools import registry
from harness import planning


class PlanPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.workspace = Path(self.directory.name)
        workspace_patch = patch.object(planning, "WORKSPACE", self.workspace)
        workspace_patch.start()
        self.addCleanup(workspace_patch.stop)
        self.path = self.workspace / planning.PLAN_FILENAME

    def test_repeated_updates_preserve_plan_with_windows_default_encoding(self):
        original_open = Path.open

        def windows_open(path, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
            if "b" not in mode and encoding is None:
                encoding = "cp1252"
            return original_open(path, mode, buffering, encoding, errors, newline)

        with patch.object(Path, "open", windows_open):
            planning.update_plan("First step", "todo", notes="Keep these notes")
            planning.update_plan("Second step", "todo")
            planning.update_plan("First step", "done")
            planning.update_plan("Third step \u221a", "blocked", notes="Needs review \u2192")
            planning.update_plan("Second step", "done")

            content = self.path.read_text(encoding="utf-8")
            self.assertEqual(planning._extract_goal(content), "First step")
            self.assertEqual(planning._parse_tasks(content), [
                {"text": "First step", "status": "done", "notes": "Keep these notes"},
                {"text": "Second step", "status": "done", "notes": None},
                {"text": "Third step \u221a", "status": "blocked", "notes": "Needs review \u2192"},
            ])
            self.assertEqual(len(planning._extract_log(content)), 6)
            self.assertTrue(planning.has_open_items())
            self.assertEqual(planning.load_plan_for_injection(), content)
            planning.update_plan("Third step \u221a", "done")
            self.assertFalse(planning.has_open_items())

    def test_encoding_failure_preserves_existing_plan(self):
        planning.update_plan("First step", "todo")
        original = self.path.read_bytes()

        with patch("builtins.print"):
            result = registry.dispatch("update_plan", {"task": "Invalid \ud800", "status": "todo"})

        self.assertIn("error: UnicodeEncodeError:", result)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.workspace.iterdir()), [self.path])

    def test_replace_failure_preserves_existing_plan_and_cleans_temporary_file(self):
        planning.update_plan("First step", "todo")
        original = self.path.read_bytes()

        with patch.object(Path, "replace", side_effect=OSError("replacement failed")):
            result = registry.dispatch("update_plan", {"task": "Second step", "status": "todo"})

        self.assertIn("error: OSError: replacement failed", result)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.workspace.iterdir()), [self.path])


if __name__ == "__main__":
    unittest.main()
