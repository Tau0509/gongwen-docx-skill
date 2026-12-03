import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import install
from scripts import gongwen_fonts as fonts


ROOT = Path(install.__file__).resolve().parent


class InstallTests(unittest.TestCase):
    def test_partial_and_empty_inventories_stop_before_creating_directories(self):
        for inventory in (set(), set(fonts.RULES) - {fonts.FONT_TITLE}):
            with self.subTest(fonts=len(inventory)), tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp) / "skills" / "gongwen-docx"
                with patch.object(fonts, "installed_families", return_value=inventory):
                    self.assertEqual(install.main(["--dest", str(dest)]), 1)
                self.assertFalse(dest.parent.exists())

    def test_failed_update_preserves_files_and_ignores_stale_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "gongwen-docx"
            dest.mkdir()
            (dest / "SKILL.md").write_text("---\nname: gongwen-docx\n---\nold", encoding="utf-8")
            (dest / "fonts.local.json").write_text(json.dumps(fonts.resolve_fonts(fonts.RULES)))
            before = {p.name: p.read_bytes() for p in dest.iterdir()}
            for options, code in (({"return_value": {fonts.FONT_LATIN}}, 1),
                                  ({"side_effect": OSError("字体列表不可用")}, 2)):
                with self.subTest(code=code), patch.object(fonts, "installed_families", **options):
                    self.assertEqual(install.main(["--dest", str(dest)]), code)
                    self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, before)

    def test_install_accepts_a_mix_of_originals_aliases_and_substitutes(self):
        inventory = {"方正小标宋-GBK", "黑体-简", "楷体", "仿宋_GB2312", fonts.FONT_LATIN}
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "gongwen-docx"
            with patch.object(fonts, "installed_families", return_value=inventory) as probe:
                self.assertEqual(install.main(["--dest", str(dest)]), 0)
                probe.assert_called_once()
            self.assertTrue((dest / "SKILL.md").is_file())
            report = json.loads((dest / "fonts.local.json").read_text(encoding="utf-8"))
            self.assertEqual(report["fonts"], fonts.resolve_fonts(inventory))

    def test_native_cli_matches_read_only_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "gongwen-docx"
            report = fonts.inspect_system()
            self.assertNotIn("error", report, report.get("error"))
            ready = all(choice["status"] in ("exact", "alias", "substitute")
                        for choice in report["fonts"].values())
            probe = subprocess.run([sys.executable, str(ROOT / "scripts" / "gongwen_fonts.py"),
                                    "--preflight"], capture_output=True)
            result = subprocess.run([sys.executable, str(ROOT / "install.py"), "--dest", str(dest)],
                                    capture_output=True)
            self.assertEqual(probe.returncode, 0 if ready else 1, probe.stderr)
            self.assertEqual(result.returncode, probe.returncode, result.stderr)
            self.assertEqual(dest.exists(), ready)
            if ready:
                docx = Path(tmp) / "notice.docx"
                subprocess.run([sys.executable, str(dest / "scripts" / "create_gongwen_docx.py"),
                                "--input", str(ROOT / "examples" / "notice.json"),
                                "--output", str(docx)], check=True, capture_output=True)
                with ZipFile(docx) as archive:
                    self.assertIsNone(archive.testzip())


if __name__ == "__main__":
    unittest.main()
