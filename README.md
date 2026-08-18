# mock-interviewer

[![Version](https://img.shields.io/badge/version-v0.3.1-EA6B2D)](CHANGELOG.md)
[![Skills](https://img.shields.io/badge/skills-3-7B61FF)](.trae/skills/)
[![CI](https://github.com/ookini-kawaii/mock-interviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/ookini-kawaii/mock-interviewer/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Trae](https://img.shields.io/badge/Trae-Skills-00A6FF)](.trae/skills/)
[![Last Commit](https://img.shields.io/github/last-commit/ookini-kawaii/mock-interviewer?label=last%20commit)](https://github.com/ookini-kawaii/mock-interviewer/commits/main)

基于 Trae IDE 的模拟面试 Skill 套件，同时提供可在其他 MCP 客户端和命令行中使用的简历导出器。

## 包含 Skill

| Skill | 说明 |
|---|---|
| **mock-interviewer** | 严格面试官 — 基于简历按模块顺序提问、追问、评分 |
| **interview-coach** | 面试教练 — 结合简历提供 STAR 拆解、参考答案、追问预警 |
| **resume-to-interview-md** | 简历题库导出器 — 生成 Markdown 面试题库并保存到桌面 |

## 通用入口

除了 Trae Skill，本仓库还提供一个可直接运行的本地导出器和 MCP Tool，适合在其他 MCP 客户端或命令行里使用：

```bash
pip install -e .
python -m mock_interviewer_exporter --resume your-resume.pdf
```

导出器会根据简历的技能、项目和实习经历自动选择题库：网络工程师偏 VLAN/OSPF/NAT/ACL 等，安服与渗透偏 Web 漏洞、应急响应、Linux、WAF 等；文件名和正文标题也会随方向变化。

MCP Tool 名称：`generate_resume_interview_md`

MCP 启动命令：`python -m mock_interviewer_exporter.server`

## 版本

当前版本：**0.3.1**（版本记录见 [CHANGELOG.md](CHANGELOG.md)）

版本号约定：`0.X.0 → 0.X.1 → ... → 0.X.9 → 0.(X+1).0`，方便快速确认每次更新。

## 安装方式

### 方式一：让 AI 安装（推荐，最省事）

把下面这段提示词复制给你的 AI（Trae / Cursor / Claude Code 等），它就会自动完成安装：

```text
请帮我把「模拟面试 Skill 套件」安装到当前工程。

仓库地址：https://github.com/ookini-kawaii/mock-interviewer

需要安装的内容（位于仓库 .trae/skills/ 目录下）：
- mock-interviewer/   严格面试官 Skill
- interview-coach/    面试教练 Skill
- _shared/            两个 Skill 共享的简历解析逻辑（必须一并安装）
- resume-to-interview-md/ 简历导出 Skill

操作步骤：
1. 从上面的仓库下载 .trae/skills/ 下的全部内容（可 clone 仓库或通过 GitHub API 获取）
2. 把这四个文件夹放到当前工程的 .trae/skills/ 目录下（目录不存在就创建）
3. 确认 _shared 文件夹也复制了，否则几个 Skill 都无法正常解析简历
4. 安装完成后提示我重启 Trae IDE 或刷新 Skill 列表

安装后用法：上传简历说「帮我模拟面试」启动面试官；面试中卡住说「不会」切换教练。
```

### 方式二：安装脚本

在仓库根目录执行 PowerShell 脚本：

```powershell
# 安装到当前目录
.\install.ps1

# 安装到指定 Trae 工程
.\install.ps1 -Target "D:\your-trae-project"

# 覆盖已存在的 Skill
.\install.ps1 -Target "D:\your-trae-project" -Force
```

脚本会自动把 `.trae/skills/` 下的所有 Skill（含 `_shared` 共享目录）复制到目标工程。

> 若提示执行策略受限，先运行：`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

### 方式三：手动复制

将 `.trae/skills/` 下的对应文件夹复制到你的 Trae 工程目录的 `.trae/skills/` 下即可。注意 `_shared` 目录是两个 Skill 共享的简历解析逻辑，需一并复制。

## 使用方式

### mock-interviewer

上传简历后说出触发词即可：

> "帮我模拟面试" / "mock interview" / "针对我的简历面试我"

### resume-to-interview-md

上传简历后说：

> "帮我生成面试题 md" / "把简历导出成题库" / "保存到桌面"

### interview-coach

在面试中卡住时调用：

> "不会" / "帮我想想" / "优化回答" / "切换教练模式"

## 注意事项

- 两个 Skill 建议**分开使用**，不要在同一个对话中同时运行，会破坏面试真实感
- 简历文件不会被上传到仓库（.gitignore 已排除 PDF/DOCX）
