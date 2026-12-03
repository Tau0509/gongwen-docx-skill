#!/usr/bin/env python3
"""Install or update gongwen-docx only when all five font roles are available."""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path


def copy_file(source, destination):
    """Publish complete files, including if an existing install is in use."""
    target = Path(destination)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        shutil.copy2(source, staged)
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    return str(target)


def copy_skill(source, dest):
    # Make the checker available before the generator, and publish SKILL.md last.
    for entry in ("scripts/gongwen_fonts.py", "scripts/create_gongwen_docx.py",
                  "agents", "examples", "references", "tests", ".github", ".gitignore",
                  "README.md", "LICENSE", "install.py", "SKILL.md"):
        item, target = source / entry, dest / entry
        target.parent.mkdir(parents=True, exist_ok=True)
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True, copy_function=copy_file,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        else:
            copy_file(item, target)


def main(argv=None):
    source = Path(__file__).resolve().parent
    codex_dir = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=codex_dir / "skills" / "gongwen-docx",
                        help="技能目录，默认为当前用户的 Codex skills/gongwen-docx")
    dest = parser.parse_args(argv).dest.expanduser().resolve()
    if sys.version_info < (3, 9):
        parser.exit(2, f"安装需要 Python 3.9 或更高版本，当前为 {sys.version.split()[0]}。\n")
    from scripts import gongwen_fonts

    report, status = gongwen_fonts.preflight()
    if status:
        return status
    if dest != source:
        if source in dest.parents or dest in source.parents:
            parser.error("请将技能安装到源码目录及其父目录之外")
        if dest.exists() and any(dest.iterdir()):
            skill_file = dest / "SKILL.md"
            if not skill_file.is_file() or "name: gongwen-docx" not in skill_file.read_text(
                    encoding="utf-8").splitlines():
                parser.error(f"目标目录已有其他内容：{dest}")
            copy_skill(source, dest)
            gongwen_fonts.save_profile(report, dest / "fonts.local.json")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                staged = Path(tmp) / "gongwen-docx"
                copy_skill(source, staged)
                gongwen_fonts.save_profile(report, staged / "fonts.local.json")
                if dest.exists():
                    dest.rmdir()  # Only an empty destination can be replaced.
                staged.rename(dest)
    else:
        gongwen_fonts.save_profile(report, dest / "fonts.local.json")
    print(f"字体检查通过，技能已就绪  {dest}", flush=True)
    return 0


if __name__ == "__main__":
    # An in-place check must also leave an existing skill untouched on failure.
    sys.dont_write_bytecode = True
    try:
        sys.exit(main())
    except OSError as exc:
        sys.exit(f"安装出错：{exc}")
