# mock-interviewer

基于 Trae IDE 的模拟面试 Skill 套件。

## 包含 Skill

| Skill | 说明 |
|---|---|
| **mock-interviewer** | 严格面试官 — 基于简历按模块顺序提问、追问、评分 |
| **interview-coach** | 面试教练 — 结合简历提供 STAR 拆解、参考答案、追问预警 |

## 安装方式

将 `.trae/skills/` 下的对应文件夹复制到你的 Trae 工程目录的 `.trae/skills/` 下即可。

## 使用方式

### mock-interviewer

上传简历后说出触发词即可：

> "帮我模拟面试" / "mock interview" / "针对我的简历面试我"

### interview-coach

在面试中卡住时调用：

> "不会" / "帮我想想" / "优化回答" / "切换教练模式"

## 注意事项

- 两个 Skill 建议**分开使用**，不要在同一个对话中同时运行，会破坏面试真实感
- 简历文件不会被上传到仓库（.gitignore 已排除 PDF/DOCX）
