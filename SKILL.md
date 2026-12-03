---
name: gongwen-docx
description: Generate editable Chinese official-document Word files (.docx) from structured content while applying the supplied government-document layout rules, including A4 page margins, Chinese official fonts, fixed 28-point line spacing, paragraph indents, heading hierarchy, attachments, signatures, and outer-side page numbers. Use when drafting, converting, or formatting Chinese 公文、通知、报告、请示、汇报材料 or other formal Word text that must follow the provided format specification.
---

# 公文 Word 生成器

## 目标

将用户提供的公文内容整理成结构化 JSON，调用 `scripts/create_gongwen_docx.py` 生成可编辑 `.docx`。版式依据 `references/format.md`；该参考文件来自用户提供的《说明型》排版说明及示例。

## 安装与字体检查

**先检测字体，再安装。** 在目标电脑上逐项查找五种用途的规范字体。原名缺失时，依次查找同一字体的其他登记名称、已列入候选的同类字体。只有五项全部有匹配才可安装或更新。任一项找不到，或无法读取系统字体列表，就停止并告诉用户缺项或原因。

将仓库克隆到技能目录之外，在仓库根目录运行 `python3 install.py`（Windows 可用 `py -3 install.py`）。安装器先报告系统、架构、Python 版本和字体结果，检查通过后才写入技能和 `fonts.local.json`。使用其他安装工具时，先在源码目录运行 `python3 scripts/gongwen_fonts.py --preflight`，仅退出码为 0 时才执行复制。例如，正文只有仿宋_GB2312 时，该项可通过，检查结果标为“同类替代”。生成器继续按各用途选中的实际名称写入 Word。

## 工作流

1. 提取内容结构：标题、副标题、帽段、正文段落、一级至五级标题、附件和落款。保留用户的事实、数字和段落顺序，不擅自补写政策内容。
2. 选择层级：一级标题使用 `一、`，二级使用 `（一）`，三级使用 `1.`，四级使用 `（1）`，五级使用 `①`。三级标题可通过 `inline: true` 与正文同段。
3. 写入 JSON 文件。若用户只给出自然语言，先在工作目录创建临时 JSON，不要把 JSON 当作最终交付物。
4. 调用生成器：

   ```bash
   python3 <skill-dir>/scripts/create_gongwen_docx.py \
     --input <content.json> --output <output.docx>
   ```

5. 用 `unzip -t <output.docx>` 检查压缩包完整性，并用 XML 检查页边距、页脚引用和段落格式。能使用 Word 或 LibreOffice 预览时，再做一次视觉检查。
6. 交付 `.docx` 时，根据本机字体检查结果说明使用了哪些替代字体，以及哪些字体仍待补齐。需要严格按指定版本打印时，在装齐规范字体后重新生成并复核分页。

## 输入结构

生成器接受 UTF-8 JSON。最小结构为：

```json
{
  "title": "关于开展专项工作的通知",
  "subtitle": "（副标题，可省略）",
  "lead": "帽段，可省略。",
  "body": ["正文段落。"],
  "sections": [
    {
      "title": "一、总体要求",
      "paragraphs": ["正文段落。"],
      "subsections": [
        {
          "title": "（一）工作原则",
          "items": [
            {"title": "1. 坚持统筹", "text": "正文内容。", "inline": true}
          ]
        }
      ]
    }
  ],
  "attachments": [
    {"title": "附件1：任务分工表", "paragraphs": ["附件正文。"]}
  ],
  "signature": {"organization": "某某单位", "date": "2026年8月3日"}
}
```

字段规则：

- `title` 必填；`subtitle`、`lead`、`body`、`sections`、`attachments`、`signature` 可省略。
- `paragraphs` 和 `body` 可使用字符串，或使用 `{"text": "...", "runs": [{"text": "一是", "bold": true}, {"text": "说明。"}]}` 精确控制加粗。需要正文内分层时，优先将“一是”“二是”“三是”等首句放入加粗 run。
- `sections[].subsections[]` 表示二级标题；`subsections[].items[]` 表示三级标题。四级、五级标题可直接放入 `items` 的 `level` 字段（取 `3`、`4`、`5`）。
- `inline: true` 会把三级标题和其 `text` 放在同一段，并在标题与正文之间补充中文句号（标题已有句末标点时不重复）。默认 `inline: false`，标题单独成行。
- 附件标题使用黑体、顶格，附件正文沿用正文格式。落款的单位和日期右对齐。

## 版式约束

按照 `references/format.md` 执行。生成器按规范设置页面、段落、字号和双面打印外侧页码，并将本机选定的字体名写入正文、默认样式和奇偶页页脚。

## 边界

此 skill 实现的是用户提供的“说明型”正文排版规则，不自动生成带红色版头、发文字号、印章、版记或复杂表格的完整国家标准公文模板。遇到这些元素时，先向用户确认是否需要扩展数据结构，再在现有脚本上增加 OOXML 组件。

## 资源

- `references/format.md`：从示例文档提炼的版式参数、层级规则和 JSON 约定。
- `scripts/create_gongwen_docx.py`：只依赖 Python 标准库的 DOCX 生成器。
