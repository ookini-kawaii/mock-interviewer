# Changelog

本项目版本号遵循 `0.X.Y` 约定：`0.X.0 → 0.X.1 → ... → 0.X.9 → 0.(X+1).0`，方便快速确认每次更新。

---

## [0.3.1] - 2026-08-18

### Added
- 追问答案库 `follow_up_answers.py`：为全部 178 条追问补充简短参考答案
- 导出的题库中每条「继续追问」下方新增「参考答案」要点，先给结论再给原理/命令/排查步骤

### Changed
- `build_report` 渲染逻辑：追问从纯问题列表改为「问题 + 参考答案」两级结构
- 未收录的新追问使用统一的兜底回答模板，保证导出内容完整

## [0.3.0] - 2026-08-18

### Added
- 简历导出器新增岗位方向自动识别：网络工程师、安服与渗透、通用技术
- 新增安服与渗透题库，覆盖 SQL 注入、XSS、文件上传、Web 登录框测试、应急响应、WAF/防火墙、Linux 日志与 HTTPS
- 新增安服项目深挖题，覆盖授权渗透测试流程、Windows/域环境基础和 Web 项目安全

### Changed
- 技能、项目和实习经历在岗位识别中权重更高，避免仅因“网络安全”字样误判方向
- 导出文件名和文档标题按识别岗位生成，例如“安服与渗透技术面题库”

## [0.2.0] - 2026-08-18

### Added
- 新增 `resume-to-interview-md` Skill，可把简历导出为 Markdown 面试题库并保存到桌面
- 新增 `mock_interviewer_exporter` 通用导出器，提供 CLI `mock-interviewer-export` 和 MCP Tool `generate_resume_interview_md`
- 新增 `tests/test_exporter.py`，覆盖简历解析、Markdown 生成和输出路径逻辑

### Changed
- README 增加通用 CLI / MCP 入口说明，Skills 数量更新为 3
- CONTRIBUTING 增加导出器相关检查项

## [0.1.1] - 2026-08-04

### Added
- README 新增「方式一：让 AI 安装」——提供一段可复制提示词，用户直接交给 AI（Trae / Cursor / Claude Code 等）自动完成安装
- 安装方式重排：AI 安装为推荐方式，脚本次之，手动复制最后

## [0.1.0] - 2026-08-04

### Added
- 新增 `install.ps1` 安装脚本，支持 `-Target` 指定目标工程、`-Force` 覆盖已存在 Skill
- 新增 `CHANGELOG.md` 版本记录
- 新增 `.trae/skills/_shared/resume-parsing.md` 共享简历解析逻辑，供两个 Skill 引用
- 新增 `.trae/skills/mock-interviewer/question-bank.md` 独立面试问题库

### Changed
- `mock-interviewer/SKILL.md` 简历解析段改为引用 `_shared/resume-parsing.md`，消除重复
- `mock-interviewer/SKILL.md` 面试问题库改为引用 `question-bank.md`
- `interview-coach/SKILL.md` 简历解析段改为引用 `_shared/resume-parsing.md`，消除重复
- `README.md` 增加版本号、安装脚本说明、CHANGELOG 链接

### Historical
- 初始提交 `a9b4c83`：添加 mock-interviewer 和 interview-coach 两个 Skill
