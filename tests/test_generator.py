import importlib.util
import json
import tempfile
import unittest
import zipfile
from xml.dom.minidom import parseString
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "create_gongwen_docx.py"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def load_generator():
    spec = importlib.util.spec_from_file_location("gongwen_generator", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GeneratorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.generator = load_generator()

    def test_skill_metadata(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: gongwen-docx\n"))
        self.assertIn("description:", text.split("---", 2)[1])

    def test_generates_valid_package_and_layout(self):
        data = {
            "title": "测试通知",
            "lead": "这是帽段。",
            "body": [{"runs": [{"text": "一是", "bold": True}, {"text": "说明。"}]}],
            "sections": [{
                "title": "一、工作要求",
                "subsections": [{
                    "title": "（一）严格执行",
                    "items": [{"title": "1. 及时报送", "text": "按时完成。", "inline": True}]
                }]
            }],
            "attachments": [{"title": "附件1：清单", "paragraphs": ["附件正文。"]}],
            "signature": {"organization": "测试单位", "date": "2026年8月3日"},
        }
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "notice.docx"
            # Check the specified layout independently of the fonts on the test host.
            self.generator.create_docx(data, output, font_names={})
            with zipfile.ZipFile(output) as archive:
                for name in archive.namelist():
                    ET.fromstring(archive.read(name))
                # Writer must be able to discover the document and its font-bearing parts.
                for name in ("[Content_Types].xml", "_rels/.rels", "word/_rels/document.xml.rels"):
                    root = parseString(archive.read(name)).documentElement
                    self.assertIsNone(root.prefix)
                    self.assertIn(root.namespaceURI, (self.generator.CT, self.generator.REL))
                document = ET.fromstring(archive.read("word/document.xml"))
                paragraphs = document.findall(f".//{{{W}}}body/{{{W}}}p")
                texts = ["".join(t.text or "" for t in p.findall(f".//{{{W}}}t")) for p in paragraphs]
                self.assertEqual(texts[0], "测试通知")
                self.assertIn("一、工作要求", texts)
                self.assertIn("附件1：清单", texts)
                sect = document.find(f".//{{{W}}}sectPr")
                self.assertEqual(sect.find(f"{{{W}}}pgSz").attrib[f"{{{W}}}w"], "11906")
                margins = sect.find(f"{{{W}}}pgMar").attrib
                self.assertEqual(margins[f"{{{W}}}top"], "2098")
                self.assertEqual(margins[f"{{{W}}}left"], "1587")
                self.assertEqual(len(sect.findall(f"{{{W}}}footerReference")), 2)
                title_run = paragraphs[0].find(f".//{{{W}}}rFonts")
                self.assertEqual(title_run.attrib[f"{{{W}}}eastAsia"], "方正小标宋_GBK")
                self.assertTrue(any(
                    run.find(f"{{{W}}}rPr/{{{W}}}b") is not None
                    for run in paragraphs[2].findall(f"{{{W}}}r")
                ))


if __name__ == "__main__":
    unittest.main()
