# Changelog

本项目版本号遵循 `0.X.Y` 约定：`0.X.0 → 0.X.1 → ... → 0.X.9 → 0.(X+1).0`，方便快速确认每次更新。

---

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
