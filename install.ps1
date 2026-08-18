<#
.SYNOPSIS
  安装 mock-interviewer / interview-coach / resume-to-interview-md Skill 到指定的 Trae 工程。

.DESCRIPTION
  将本仓库 .trae/skills 下的 Skill 文件夹（含 _shared 共享目录）复制到目标
  Trae 工程的 .trae/skills 目录。默认跳过已存在的 Skill，可用 -Force 覆盖。

.PARAMETER Target
  目标 Trae 工程的根目录路径。默认为当前目录。

.PARAMETER Force
  覆盖目标目录中已存在的同名 Skill。

.EXAMPLE
  # 安装到当前目录
  .\install.ps1

.EXAMPLE
  # 安装到指定工程
  .\install.ps1 -Target "D:\my-project"

.EXAMPLE
  # 覆盖已存在的 Skill
  .\install.ps1 -Target "D:\my-project" -Force
#>
param(
    [string]$Target = (Get-Location).Path,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

# 源目录：脚本所在目录的 .trae\skills
$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$SourceSkills = Join-Path $ScriptDir ".trae\skills"

if (-not (Test-Path $SourceSkills)) {
    Write-Host "[ERR] 找不到源 Skill 目录：$SourceSkills" -ForegroundColor Red
    exit 1
}

# 目标目录
$TargetSkills = Join-Path $Target ".trae\skills"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  模拟面试 Skill 安装脚本" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "源目录：  $SourceSkills"
Write-Host "目标目录：$TargetSkills"
Write-Host ""

# 创建目标目录（如不存在）
if (-not (Test-Path $TargetSkills)) {
    New-Item -ItemType Directory -Path $TargetSkills -Force | Out-Null
    Write-Host "[OK]  已创建目标目录" -ForegroundColor Green
}

# 复制每个 Skill 文件夹
$SkillDirs = Get-ChildItem -Path $SourceSkills -Directory

foreach ($Skill in $SkillDirs) {
    $Dest = Join-Path $TargetSkills $Skill.Name

    if ((Test-Path $Dest) -and -not $Force) {
        Write-Host "[SKIP] 跳过已存在：$($Skill.Name)（使用 -Force 覆盖）" -ForegroundColor Yellow
        continue
    }

    if (Test-Path $Dest) {
        Remove-Item -Path $Dest -Recurse -Force
    }

    Copy-Item -Path $Skill.FullName -Destination $Dest -Recurse -Force
    Write-Host "[OK]  已安装：$($Skill.Name)" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  安装完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "下一步：" -ForegroundColor Cyan
Write-Host "  1. 重启 Trae IDE 或刷新 Skill 列表"
Write-Host "  2. 上传简历，说出触发词（如「帮我模拟面试」）即可开始"
Write-Host ""
