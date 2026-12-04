import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.context import offloader
from harness.tools import filesystem


class UnicodeOffloadTests(unittest.TestCase):
    def test_unicode_offload_can_be_read_with_windows_default_encoding(self):
        original_open = Path.open

        def windows_open(path, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
            if "b" not in mode and encoding is None:
                encoding = "cp1252"
            return original_open(path, mode, buffering, encoding, errors, newline)

        content = "head\n" + "x" * (offloader.OFFLOAD_THRESHOLD_TOKENS * 4) + "\u221a\nend"
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(offloader, "WORKSPACE", Path(folder)),
            patch.object(filesystem, "WORKSPACE", Path(folder)),
            patch.object(Path, "open", windows_open),
            patch("builtins.print"),
        ):
            result = offloader.maybe_offload("bash", content)
            self.assertIn("[TRUNCATED:", result)
            files = list((Path(folder) / offloader.OFFLOAD_SUBDIR).glob("*.txt"))
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_text(encoding="utf-8"), content)
            self.assertEqual(filesystem.read(str(files[0].relative_to(folder))), content)
            filesystem.write("unicode.txt", content)
            self.assertEqual((Path(folder) / "unicode.txt").read_text(encoding="utf-8"), content)
            self.assertEqual(filesystem.read("unicode.txt"), content)


if __name__ == "__main__":
    unittest.main()
