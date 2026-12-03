# gongwen-docx-skill

本仓库提供名为 `gongwen-docx` 的 Codex skill，用于生成符合指定公文排版要求的中文 Word 文档。

它把结构化 JSON 转换为可编辑的 `.docx`，固定 A4 页面、页边距、页眉页脚距离、28 磅固定行距、首行缩进、中文公文字体、标题层级、附件、落款和双面打印外侧页码。生成器只使用 Python 标准库，不依赖 `python-docx` 或其他第三方包。

## 适用范围

- 通知、报告、请示、汇报材料等公文正文排版
- 一级至五级标题和三级标题同段接正文
- 正文中“一是、二是、三是”等分层首句加粗
- 附件标题、附件正文和右对齐落款

本仓库实现的是用户提供的“说明型”正文规范，不自动生成红色版头、发文字号、印章、版记或复杂表格等完整国家标准公文组件。

## 名称与网址

- GitHub 仓库名：`gongwen-docx-skill`
- GitHub 地址：[https://github.com/Tau0509/gongwen-docx-skill](https://github.com/Tau0509/gongwen-docx-skill)
- Codex skill 名称：`gongwen-docx`
- Codex 调用方式：`$gongwen-docx`

仓库名和 skill 名称不同：克隆仓库时使用 `gongwen-docx-skill`，安装后的 skill 目录和调用名使用 `gongwen-docx`。

## 作为 Codex skill 安装

**先检测字体，再安装。五种用途中的任何一项找不到规范字体、同字体异名或已支持的同类字体，就停止安装。** 安装器会列出缺项。系统字体列表无法读取时也会停止。新装和更新执行相同的检查，只有通过后才写入目标目录。

需要 Python 3.9 或更高版本。请将仓库克隆到 Codex 技能目录之外，在目标电脑运行安装器。

```bash
git clone https://github.com/Tau0509/gongwen-docx-skill.git
cd gongwen-docx-skill
python3 install.py
```

Windows 可使用 `py -3 install.py`。安装器默认写入 `~/.codex/skills/gongwen-docx`，也会遵循 `CODEX_HOME`。用 `--dest <技能目录>` 可以指定其他位置。在已有仓库中更新代码后，再运行同一条安装命令即可同步技能并重查字体。重新打开 Codex 后可用 `$gongwen-docx` 调用。

## 让 AI 直接安装

如果使用的 AI 支持安装 Codex skill，直接发送下面这句话即可：

> 请从 https://github.com/Tau0509/gongwen-docx-skill 安装 gongwen-docx。先用 install.py 检查五种字体，原名缺失时查找异名和支持的同类字体。任一项仍缺失就停止安装并告诉我缺哪一款。

安装完成后，使用下面的方式调用：

> 使用 `$gongwen-docx` 按公文格式生成一个可编辑的 Word 文档。

## 直接生成 Word

准备 UTF-8 JSON，例如：

```json
{
  "title": "关于开展专项工作的通知",
  "lead": "为进一步规范工作流程，现就有关事项通知如下。",
  "sections": [
    {
      "title": "一、总体要求",
      "subsections": [
        {
          "title": "（一）工作原则",
          "items": [
            {"title": "1. 坚持统筹", "text": "建立工作机制。", "inline": true}
          ]
        }
      ]
    }
  ],
  "signature": {"organization": "某某单位", "date": "2026年8月3日"}
}
```

运行：

```bash
python3 scripts/create_gongwen_docx.py \
  --input content.json --output notice.docx
unzip -t notice.docx
```

完整字段和版式参数见 [`SKILL.md`](SKILL.md) 与 [`references/format.md`](references/format.md)。

## 开发与验证

运行本地测试：

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q scripts install.py
```

GitHub Actions 会在推送和 Pull Request 时运行同样的检查。

## 字体检查

规范指定方正小标宋_GBK、方正黑体_GBK、方正楷体_GBK、方正仿宋_GBK 和 Times New Roman。安装器报告操作系统、架构、Python 版本和每种字体的匹配结果。macOS 从 AppKit、Windows 从系统字体集合、Linux 通过 `fc-list`（fontconfig）读取已安装的字体家族。

安装通过后，各用途的字体映射写入技能目录的 `fonts.local.json`。例如，方正仿宋_GBK 原名和异名都缺失，但系统装有仿宋_GB2312，正文这一项通过并记为“同类替代”。若总标题仍缺小标宋及其候选，即使另外四项齐全，也会停止整次安装。文档按名称引用字体，在另一台电脑上打开或打印 Word 文件时，也需在那台电脑上安装对应字体。

只检查安装条件可运行 `python3 scripts/gongwen_fonts.py --preflight`。该命令只读，五项齐全返回 0，缺少匹配返回 1，读取系统字体失败返回 2。其他安装工具也应在复制前运行此命令，仅在返回 0 时继续。生成文档时会重新读取本机字体，补装原版后再次生成即可采用原版。

## 许可证

本项目采用 MIT License，见 [`LICENSE`](LICENSE)。
