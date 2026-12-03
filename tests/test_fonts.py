import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from test_generator import ROOT, W, load_generator


GENERATOR = load_generator()
FONTS = GENERATOR.gongwen_fonts
NS = {"w": W}


class FontTests(unittest.TestCase):
    def test_canonical_wins_over_alias_and_substitute(self):
        available = set(FONTS.RULES) | {"FZKai-Z03_GBK", "方正小标宋-GBK", "仿宋_GB2312"}
        result = FONTS.resolve_fonts(available)
        for name, choice in result.items():
            self.assertEqual(choice, {"name": name, "status": "exact"})

    def test_alias_keeps_registered_spelling_and_other_editions_are_substitutes(self):
        result = FONTS.resolve_fonts({"方正小标宋-ＧＢＫ", "FZKai-Z03_GBK", "楷体",
                                      "仿宋_GB2312", "黑体-简", "TimesNewRoman"})
        self.assertEqual(result[FONTS.FONT_TITLE], {"name": "方正小标宋-ＧＢＫ", "status": "alias"})
        self.assertEqual(result[FONTS.FONT_KAITI], {"name": "FZKai-Z03_GBK", "status": "alias"})
        self.assertEqual(result[FONTS.FONT_LATIN], {"name": "TimesNewRoman", "status": "alias"})
        self.assertEqual(result[FONTS.FONT_FANGSONG], {"name": "仿宋_GB2312", "status": "substitute"})
        self.assertEqual(result[FONTS.FONT_HEITI], {"name": "黑体-简", "status": "substitute"})

    def test_unrelated_fonts_and_failed_inventory_are_distinct(self):
        for available, expected in (({"宋体", "宋体-简 黑体", "行楷-简"}, "missing"),
                                    (None, "unverified")):
            with self.subTest(expected=expected):
                for required, choice in FONTS.resolve_fonts(available).items():
                    self.assertEqual(choice, {"name": required, "status": expected})

    def test_other_founder_editions_take_precedence_over_a_different_family(self):
        result = FONTS.resolve_fonts({"方正仿宋（GB2312）", "仿宋", "方正黑体-GB18030", "SimHei"})
        self.assertEqual(result[FONTS.FONT_FANGSONG], {"name": "方正仿宋（GB2312）", "status": "substitute"})
        self.assertEqual(result[FONTS.FONT_HEITI], {"name": "方正黑体-GB18030", "status": "substitute"})

    def test_native_family_lists(self):
        responses = {
            "Darwin": ('[["FangSong_GB2312","仿宋_GB2312"]]', {"FangSong_GB2312", "仿宋_GB2312"}),
            "Windows": ('["KaiTi","楷体"]', {"KaiTi", "楷体"}),
            "Linux": ("SimHei,黑体\nLiberation Serif\n", {"SimHei", "黑体", "Liberation Serif"}),
        }
        for system, (output, expected) in responses.items():
            with self.subTest(system=system), patch.object(FONTS, "command_output", return_value=output):
                self.assertEqual(FONTS.installed_families(system), expected)

    def test_first_use_and_refresh_write_all_word_font_slots(self):
        data = json.loads((ROOT / "examples" / "notice.json").read_text(encoding="utf-8"))
        available = {"方正小标宋简体", "SimHei", "KaiTi", "仿宋_GB2312", "Liberation Serif"}
        with tempfile.TemporaryDirectory() as tmp:
            profile, docx = Path(tmp) / "fonts.local.json", Path(tmp) / "notice.docx"
            with patch.object(FONTS, "PROFILE_PATH", profile), \
                    patch.object(FONTS, "installed_families", side_effect=[available, set(FONTS.RULES)]):
                GENERATOR.create_docx(data, docx)
                selections = json.loads(profile.read_text(encoding="utf-8"))["fonts"]
                self.assertEqual({choice["name"] for choice in selections.values()}, available)
                with ZipFile(docx) as archive:
                    document = ET.fromstring(archive.read("word/document.xml"))
                    expected_runs = {data["title"]: "方正小标宋简体", "（试行）": "KaiTi",
                                     "一、总体要求": "SimHei", "附件：": "SimHei",
                                     "某某单位": "仿宋_GB2312", "2026": "Liberation Serif"}
                    found = set()
                    for run in document.findall(".//w:r", NS):
                        text = run.findtext("w:t", "", NS)
                        if text in expected_runs:
                            found.add(text)
                            self.assert_font_slots(run.find("w:rPr/w:rFonts", NS), expected_runs[text])
                    self.assertEqual(found, set(expected_runs))
                    styles = ET.fromstring(archive.read("word/styles.xml"))
                    defaults = styles.find(".//w:rFonts", NS)
                    self.assertEqual(defaults.get(f"{{{W}}}eastAsia"), "仿宋_GB2312")
                    for slot in ("ascii", "hAnsi", "cs"):
                        self.assertEqual(defaults.get(f"{{{W}}}{slot}"), "Liberation Serif")
                    for filename in ("word/footer1.xml", "word/footer2.xml"):
                        footer = ET.fromstring(archive.read(filename))
                        fonts = footer.findall(".//w:rFonts", NS)
                        self.assertTrue(fonts)
                        for node in fonts:
                            self.assert_font_slots(node, "Liberation Serif")

                GENERATOR.create_docx(data, docx)
                self.assertTrue(all(x["status"] == "exact" for x in
                                    json.loads(profile.read_text(encoding="utf-8"))["fonts"].values()))
                with ZipFile(docx) as archive:
                    document = ET.fromstring(archive.read("word/document.xml"))
                    self.assert_font_slots(document.find(".//w:rFonts", NS), FONTS.FONT_TITLE)

    def assert_font_slots(self, node, expected):
        self.assertIsNotNone(node)
        for slot in ("ascii", "hAnsi", "eastAsia"):
            self.assertEqual(node.get(f"{{{W}}}{slot}"), expected)
        if f"{{{W}}}cs" in node.attrib:
            self.assertEqual(node.get(f"{{{W}}}cs"), expected)

    def test_failed_check_preserves_required_names(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(FONTS, "PROFILE_PATH", Path(tmp) / "fonts.local.json"), \
                patch.object(FONTS, "installed_families", side_effect=OSError("inventory unavailable")):
            report = FONTS.check_fonts()
        self.assertIn("inventory unavailable", report["error"])
        for required, choice in report["fonts"].items():
            self.assertEqual(choice, {"name": required, "status": "unverified"})


if __name__ == "__main__":
    unittest.main()
