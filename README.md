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

将仓库克隆到 Codex skill 目录即可：

```bash
git clone https://github.com/Tau0509/gongwen-docx-skill.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/gongwen-docx"
```

也可以把仓库目录复制到该路径。重新打开 Codex 后，使用 `$gongwen-docx` 调用。

## 让 AI 直接安装

如果使用的 AI 支持安装 Codex skill，直接发送下面这句话即可：

> 请为我安装 `gongwen-docx` skill。GitHub 仓库地址是：https://github.com/Tau0509/gongwen-docx-skill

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

需要 Python 3.10 或更高版本。运行本地测试：

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/create_gongwen_docx.py
```

GitHub Actions 会在推送和 Pull Request 时运行同样的检查。

## 字体提示

文档会写入“方正小标宋_GBK”“方正黑体_GBK”“方正楷体_GBK”“方正仿宋_GBK”和 Times New Roman 字体名。若目标机器没有方正字体，Word 会发生字体替代；最终打印前应在目标环境安装字体并复核分页。

## 许可证

本项目采用 MIT License，见 [`LICENSE`](LICENSE)。
