# 简历解析（共享逻辑）

> 本文件被 `mock-interviewer` 和 `interview-coach` 两个 Skill 共同引用。
> 修改本文件会同时影响两个 Skill 的简历解析行为，改一处即可同步生效。

---

## 支持的文件格式与读取方式

| 格式 | 读取方式 |
|---|---|
| `.pdf` | 使用 `run_mcp` 调用 `mcp_pdf-reader-mcp` 的 `read_pdf` 工具 |
| `.docx` / `.doc` | 使用 `Read` 工具直接读取；若解析异常，用 PowerShell 兜底 |
| `.txt` / `.md` | 使用 `Read` 工具直接读取 |

### PDF 读取参数

```json
{
  "server_name": "mcp_pdf-reader-mcp",
  "tool_name": "read_pdf",
  "args": {
    "sources": [{"path": "<简历文件相对路径>"}],
    "include_full_text": true,
    "include_metadata": false,
    "include_page_count": false
  }
}
```

### DOCX/DOC 兜底方案

若 `Read` 无法正确解析 DOCX/DOC，可使用 PowerShell 读取：
- `Get-Content` 做简单文本提取
- 或通过 Word COM 对象：`New-Object -ComObject Word.Application`

---

## 需提取的关键信息

- **工作经历**：最近 1-3 份工作（公司、职位、起止时间）
- **项目经验**：项目名称、角色、技术栈、成果数据
- **技能列表**：编程语言、工具、软技能
- **教育背景**：学校、学历、专业
- **成就数据**：量化指标、获奖
- **潜在弱点**：跳槽频繁、空白期、学历与目标岗位不匹配等

---

## 解析失败处理

如果简历无法读取（格式不支持 / 工具不可用 / 文件损坏）：

1. 诚实告知用户读取失败的原因
2. 请用户直接粘贴简历文本，或口述关键经历
3. **严禁**凭空编造简历中不存在的内容
