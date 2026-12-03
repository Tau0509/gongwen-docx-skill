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

需要 Python 3.9 或更高版本。克隆仓库后，在目标电脑运行安装器。

```bash
git clone https://github.com/Tau0509/gongwen-docx-skill.git
cd gongwen-docx-skill
python3 install.py
```

Windows 可使用 `py -3 install.py`。安装器默认写入 `~/.codex/skills/gongwen-docx`，也会遵循 `CODEX_HOME`。用 `--dest <技能目录>` 可以指定其他位置。在已有仓库中更新代码后，再运行同一条安装命令即可同步技能并重查字体。重新打开 Codex 后可用 `$gongwen-docx` 调用。

## 让 AI 直接安装

如果使用的 AI 支持安装 Codex skill，直接发送下面这句话即可：

> 请从 https://github.com/Tau0509/gongwen-docx-skill 安装 gongwen-docx，运行仓库的 install.py，并告诉我哪些规范字体齐全、哪些使用了同类替代。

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

安装结果写入技能目录的 `fonts.local.json`。同一字体以其他家族名登记时，Word 使用实际名称。遇到其他版本或同类字体，会列出选中的替代字体。比如仿宋_GB2312 可以用于正文，检查结果会标明方正仿宋_GBK 仍待补齐。无合适候选时保留规范名并提示缺项。文档按名称引用字体，在另一台电脑上打开或打印 Word 文件时，也需在那台电脑上安装对应字体。

如需单独复查，在技能目录运行 `python3 scripts/gongwen_fonts.py`。直接复制技能后，生成第一份文档时也会自动检查。此后每次生成都会重新读取本机字体，安装原版字体后再生成即可采用原版。

## 许可证

本项目采用 MIT License，见 [`LICENSE`](LICENSE)。
