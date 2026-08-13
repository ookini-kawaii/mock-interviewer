# mock-interviewer

[![Version](https://img.shields.io/badge/version-v0.1.1-EA6B2D)](CHANGELOG.md)
[![Skills](https://img.shields.io/badge/skills-2-7B61FF)](.trae/skills/)
[![CI](https://github.com/ookini-kawaii/mock-interviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/ookini-kawaii/mock-interviewer/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Trae](https://img.shields.io/badge/Trae-Skills-00A6FF)](.trae/skills/)
[![Last Commit](https://img.shields.io/github/last-commit/ookini-kawaii/mock-interviewer?label=last%20commit)](https://github.com/ookini-kawaii/mock-interviewer/commits/main)

基于 Trae IDE 的模拟面试 Skill 套件。

## 包含 Skill

| Skill | 说明 |
|---|---|
| **mock-interviewer** | 严格面试官 — 基于简历按模块顺序提问、追问、评分 |
| **interview-coach** | 面试教练 — 结合简历提供 STAR 拆解、参考答案、追问预警 |

## 版本

当前版本：**0.1.1**（版本记录见 [CHANGELOG.md](CHANGELOG.md)）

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

操作步骤：
1. 从上面的仓库下载 .trae/skills/ 下的全部内容（可 clone 仓库或通过 GitHub API 获取）
2. 把这三个文件夹放到当前工程的 .trae/skills/ 目录下（目录不存在就创建）
3. 确认 _shared 文件夹也复制了，否则两个 Skill 都无法正常解析简历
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

### interview-coach

在面试中卡住时调用：

> "不会" / "帮我想想" / "优化回答" / "切换教练模式"

## 注意事项

- 两个 Skill 建议**分开使用**，不要在同一个对话中同时运行，会破坏面试真实感
- 简历文件不会被上传到仓库（.gitignore 已排除 PDF/DOCX）
