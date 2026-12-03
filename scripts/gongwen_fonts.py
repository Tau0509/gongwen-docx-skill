#!/usr/bin/env python3
"""Inspect installed font families and select the names written to the DOCX."""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path
from typing import NamedTuple


PROFILE_PATH = Path(__file__).resolve().parents[1] / "fonts.local.json"
FONT_TITLE = "方正小标宋_GBK"
FONT_HEITI = "方正黑体_GBK"
FONT_KAITI = "方正楷体_GBK"
FONT_FANGSONG = "方正仿宋_GBK"
FONT_LATIN = "Times New Roman"


class Rule(NamedTuple):
    usage: str
    aliases: tuple[str, ...]
    substitutes: tuple[str, ...]


# Match whole registered family names. Unmarked or differently encoded
# editions belong in substitutes, even when their design or vendor matches.
RULES = {
    FONT_TITLE: Rule("总标题", ("FZXiaoBiaoSong_GBK", "FZXiaoBiaoSong-B05_GBK"),
                     ("方正小标宋简体", "方正小标宋简", "FZXiaoBiaoSong-B05S",
                      "方正小标宋", "FZXiaoBiaoSong-B05", "小标宋")),
    FONT_HEITI: Rule("一级标题、附件标签", ("FZHei_GBK", "FZHei-B01_GBK"),
                     ("方正黑体简体", "FZHei-B01S", "方正黑体", "FZHei-B01",
                      "黑体", "SimHei", "黑体-简", "Heiti SC", "华文黑体", "STHeiti")),
    FONT_KAITI: Rule("副标题、二级标题", ("FZKai_GBK", "FZKai-Z03_GBK"),
                     ("方正楷体简体", "FZKai-Z03S", "方正楷体", "FZKai-Z03",
                      "楷体_GB2312", "KaiTi_GB2312", "楷体", "KaiTi",
                      "楷体-简", "Kaiti SC", "华文楷体", "STKaiti")),
    FONT_FANGSONG: Rule("正文、三级至五级标题、落款", ("FZFangSong_GBK", "FZFangSong-Z02_GBK"),
                        ("方正仿宋简体", "FZFangSong-Z02S", "方正仿宋", "FZFangSong-Z02",
                         "仿宋_GB2312", "FangSong_GB2312", "仿宋", "FangSong",
                         "华文仿宋", "STFangsong")),
    FONT_LATIN: Rule("英文、数字、页码", ("TimesNewRomanPSMT",),
                     ("Liberation Serif", "Tinos", "Times")),
}

STATUS = {"exact": "规范原名", "alias": "同字体异名", "substitute": "同类替代",
          "missing": "无合适字体", "unverified": "未能检查"}

MAC_FAMILIES = """
ObjC.import('AppKit')
const manager = $.NSFontManager.sharedFontManager
const families = ObjC.deepUnwrap(manager.availableFontFamilies)
JSON.stringify(families.map(name => [
    name, ObjC.unwrap(manager.localizedNameForFamilyFace(name, $()))
]))
"""

WINDOWS_FAMILIES = """
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Drawing
$collection = [System.Drawing.Text.InstalledFontCollection]::new()
$names = foreach ($family in $collection.Families) {
    $family.Name
    $family.GetName(2052)
    $family.GetName(1033)
}
ConvertTo-Json -InputObject @($names) -Compress
"""


def command_output(args):
    result = subprocess.run(args, capture_output=True, encoding="utf-8-sig",
                            errors="replace", timeout=30)
    if result.returncode:
        detail = result.stderr.strip() or f"退出码 {result.returncode}"
        raise OSError(f"{Path(args[0]).name}: {detail}")
    return result.stdout


def installed_families(system):
    if system == "Darwin":
        groups = json.loads(command_output(["/usr/bin/osascript", "-l", "JavaScript",
                                           "-e", MAC_FAMILIES]))
        return {name for group in groups for name in group if name}
    if system == "Windows":
        names = json.loads(command_output(["powershell.exe", "-NoProfile", "-NonInteractive",
                                          "-Command", WINDOWS_FAMILIES]))
        return {name for name in names if name}
    if system == "Linux":
        output = command_output(["fc-list", "--format", "%{family}\n"])
        return {name.strip() for line in output.splitlines() for name in line.split(",")
                if name.strip()}
    raise OSError(f"当前平台 {system} 没有可用的字体枚举方式")


def name_key(name):
    return re.sub(r"[\s_()‐‑–—-]+", "", unicodedata.normalize("NFKC", name)).casefold()


def first_registered(candidates, by_key):
    for candidate in candidates:
        actual = by_key.get(name_key(candidate))
        if actual:
            return actual
    return None


def resolve_fonts(installed):
    """None means the inventory failed. An empty inventory is a successful check."""
    names = set(installed or ())
    by_key = {name_key(name): name for name in sorted(names, reverse=True)}
    choices = {}
    for required, rule in RULES.items():
        name, status = required, "unverified" if installed is None else "missing"
        if required in names:
            status = "exact"
        else:
            editions = ()
            if required.endswith("_GBK"):
                base = required.removesuffix("_GBK")
                editions = tuple(base + suffix for suffix in
                                 ("简繁", "_GB18030", "_GB18030-2000", "_GB18030-2022-L2",
                                  "_GB2312", "_GB2312-80"))
            for match_type, candidates in (("alias", (required, *rule.aliases)),
                                           ("substitute", (*editions, *rule.substitutes))):
                match = first_registered(candidates, by_key)
                if match:
                    name, status = match, match_type
                    break
        choices[required] = {"name": name, "status": status}
    return choices


def inspect_system():
    system = platform.system()
    version = platform.mac_ver()[0] if system == "Darwin" else platform.release()
    report = {
        "system": f"{'macOS' if system == 'Darwin' else system} {version}",
        "architecture": platform.machine(), "python": platform.python_version(),
        "font_source": {"Darwin": "AppKit", "Windows": "System.Drawing",
                        "Linux": "fontconfig (fc-list)"}.get(system, system),
    }
    try:
        names = installed_families(system)
    except subprocess.TimeoutExpired:
        report["error"] = "读取系统字体列表超时"
        names = None
    except (OSError, ValueError) as exc:
        report["error"] = str(exc)
        names = None
    report["fonts"] = resolve_fonts(names)
    return report


def save_profile(report, path):
    data = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    try:
        if path.read_text(encoding="utf-8") == data:
            return False
    except (FileNotFoundError, UnicodeDecodeError):
        pass
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=".gongwen-fonts-")
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as tmp:
            tmp.write(data)
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)
    return True


def describe(report):
    lines = [f"{report['system']} · {report['architecture']} · Python {report['python']} · "
             f"{report['font_source']}"]
    if "error" in report:
        lines.append(report["error"])
    counts = Counter(choice["status"] for choice in report["fonts"].values())
    lines.append(f"规范字体匹配 {counts['exact'] + counts['alias']}/{len(RULES)}，"
                 f"同类替代 {counts['substitute']}，无合适字体 {counts['missing']}，"
                 f"未能检查 {counts['unverified']}。")
    for required, choice in report["fonts"].items():
        label = f"{RULES[required].usage}  {required}"
        if choice["status"] in ("exact", "alias", "substitute"):
            label += f" → {choice['name']}"
        lines.append(f"{label}（{STATUS[choice['status']]}）")
    return "\n".join(lines)


def preflight():
    """Inspect this host without writing a profile or touching the destination."""
    report = inspect_system()
    print(describe(report), file=sys.stderr)
    if "error" in report:
        print("无法核实本机字体，已停止安装。请恢复系统字体列表的读取后重试。", file=sys.stderr)
        return report, 2
    if any(choice["status"] not in ("exact", "alias", "substitute")
           for choice in report["fonts"].values()):
        print("字体未配齐，已停止安装。请补齐上面缺项对应的字体后重试。", file=sys.stderr)
        return report, 1
    return report, 0


def check_fonts(*, verbose=False):
    report = inspect_system()
    try:
        changed = save_profile(report, PROFILE_PATH)
    except OSError as exc:
        print(f"无法保存字体检查结果，本次使用已检测的映射。{exc}", file=sys.stderr)
        changed = True
    if verbose or changed or any(item["status"] in ("missing", "unverified")
                                 for item in report["fonts"].values()):
        print(describe(report), file=sys.stderr)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true",
                        help="只检查安装条件。五种用途均可用时返回 0，不写配置")
    if parser.parse_args().preflight:
        raise SystemExit(preflight()[1])
    raise SystemExit(1 if "error" in check_fonts(verbose=True) else 0)
