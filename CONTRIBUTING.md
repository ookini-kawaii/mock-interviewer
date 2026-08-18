# 贡献指南

感谢你帮助改进 mock-interviewer。新增面试流程、评分规则或简历解析行为前，请先搜索现有 Issue；较大的行为变化建议先说明目标岗位和使用场景。

## 提交前检查

确认以下文件存在且非空：

- `.trae/skills/mock-interviewer/SKILL.md`
- `.trae/skills/interview-coach/SKILL.md`
- `.trae/skills/resume-to-interview-md/SKILL.md`
- `.trae/skills/_shared/resume-parsing.md`
- `mock_interviewer_exporter/core.py`

PowerShell 安装脚本应通过语法解析：

```powershell
$errors = $null
[void][System.Management.Automation.Language.Parser]::ParseFile(
  (Resolve-Path ./install.ps1),
  [ref]$null,
  [ref]$errors
)
if ($errors.Count -gt 0) { throw ($errors | Out-String) }
```

## 变更要求

- 使用虚构或充分脱敏的简历验证，不提交真实联系方式、证件信息或求职隐私。
- 两个入口 Skill 共用的逻辑优先放入 `_shared`，避免行为漂移。
- 导出器的 Markdown 结构、文件命名和桌面路径逻辑变更时，同步更新 README 与测试。
- 评分标准应具体、可解释，不基于与岗位无关的个人属性。
- 安装方式、目录结构或使用流程变化时同步更新 README。
- PR 保持单一目的，说明验证场景和结果。
