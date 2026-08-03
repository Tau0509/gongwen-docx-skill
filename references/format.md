# 公文正文排版参数

## 页面与段落

| 项目 | 规则 | OOXML 参考值 |
| --- | --- | --- |
| 纸张 | A4 纵向 | `w:pgSz w=11906 h=16838` twips |
| 页边距 | 上 3.7 cm、下 3.5 cm、左 2.8 cm、右 2.6 cm | 2098 / 1984 / 1587 / 1474 twips |
| 页眉、页脚距离 | 页眉 1.5 cm、页脚 2.5 cm | 851 / 1417 twips |
| 正文行距 | 固定值 28 磅 | `w:spacing line=560 lineRule=exact` |
| 段前段后 | 0 行 | `before=0 after=0` |
| 首行 | 2 个汉字 | `firstLineChars=200`（约 634 twips） |
| 对齐 | 标题居中；正文及各级标题两端对齐 | `w:jc both` |

## 字体与字号

字号使用 Word 半磅值：二号为 44，三号为 32，四号为 28。

| 内容 | 中文字体 | 英文、数字 | 字号 |
| --- | --- | --- | --- |
| 总标题 | 方正小标宋_GBK | Times New Roman | 二号 |
| 副标题 | 方正楷体_GBK | Times New Roman | 三号 |
| 一级标题 | 方正黑体_GBK | Times New Roman | 三号 |
| 二级标题 | 方正楷体_GBK | Times New Roman | 三号 |
| 三级至五级标题 | 方正仿宋_GBK | Times New Roman | 三号 |
| 正文、附件正文 | 方正仿宋_GBK | Times New Roman | 三号 |
| 附件标签 | 方正黑体_GBK | Times New Roman | 三号 |
| 页码 | Times New Roman | Times New Roman | 四号 |

方正字体未安装时，Word 会发生字体替代；这不等于文档中没有写入规范字体名称。最终打印前应在目标机器复核分页。

## 层级示例

```text
一、一级标题
（一）二级标题
1. 三级标题
正文内容。
（1）四级标题
正文内容。
① 五级标题
正文内容。
```

三级标题可以单独成行，也可以在同一段接正文；同段时标题后应有句号。正文中“一是……。二是……。三是……”这类明显分层的首句可加粗。

## JSON 结构提示

顶层 `title` 为总标题。`body` 是标题前后的普通正文；`sections` 递归表达一级、二级和三级内容；`attachments` 在正文后输出附件；`signature` 输出右对齐的单位和日期。段落可以是字符串，也可以是带 `runs` 的对象，以保留局部加粗。
