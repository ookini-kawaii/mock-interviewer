from __future__ import annotations

import tempfile
from pathlib import Path
import unittest

from mock_interviewer_exporter.core import (
    build_report,
    generate_markdown,
    load_resume_text,
    parse_resume,
    resolve_output_path,
)


SAMPLE_RESUME = """
张三
项目经历
- 负责用户增长平台改造，推动转化率提升 18%
- 独立完成数据看板重构，支持业务日常分析

工作经历
- 在某互联网公司担任后端开发，负责订单与支付链路
- 参与接口稳定性治理，减少线上告警 30%

技能
- Python, FastAPI, PostgreSQL, Docker

教育背景
- XX 大学 计算机科学与技术 本科
""".strip()

SECURITY_RESUME = """
李四
项目经历
- 在授权靶场完成 Web 漏洞验证，覆盖 SQL 注入、XSS、文件上传和越权。
- 参与 Linux 服务器安全巡检，分析 Web 日志和异常进程。

实习经历
- 某安全公司 安服实习生，参与漏洞验证、报告编写和应急响应演练。

技能
- 熟悉 Burp Suite、Nmap、SQLMap、Linux Shell、WAF 和 OWASP Top 10。
""".strip()


class ExporterTests(unittest.TestCase):
    def test_parse_resume_detects_sections(self) -> None:
        snapshot = parse_resume(SAMPLE_RESUME, source_name="sample.md")
        self.assertIn("project_experience", snapshot.sections)
        self.assertTrue(snapshot.sections["project_experience"])
        self.assertIn("Python", " ".join(snapshot.keywords))

    def test_build_report_contains_question_blocks(self) -> None:
        snapshot = parse_resume(SAMPLE_RESUME, source_name="sample.md")
        report = build_report(snapshot, question_count=4, title="示例题库")
        self.assertIn("# 示例题库", report)
        self.assertIn("## 理论知识高频追问", report)
        self.assertIn("### Q1", report)
        self.assertIn("简历依据", report)
        self.assertIn("面试官问法", report)
        self.assertIn("参考答案要点", report)
        self.assertEqual(report.count("### Q"), 4)

    def test_build_report_fills_requested_question_count(self) -> None:
        snapshot = parse_resume("只有一段很短的简历文本", source_name="resume.txt")
        report = build_report(snapshot, question_count=20)
        self.assertEqual(report.count("### Q"), 20)
        questions = [
            line for line in report.splitlines() if line.startswith("**面试官问法**")
        ]
        self.assertEqual(len(questions), len(set(questions)))

    def test_resume_driven_questions_quote_skills_and_projects(self) -> None:
        snapshot = parse_resume(SAMPLE_RESUME, source_name="张三-简历.md")
        report = build_report(snapshot, question_count=18)
        self.assertIn("我看到你项目经历里写着", report)
        self.assertIn("我看你专业技能里写着", report)
        self.assertIn("用户增长平台改造", report)

    def test_legacy_doc_has_actionable_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "resume.doc"
            source.write_bytes(b"legacy doc placeholder")
            with self.assertRaisesRegex(RuntimeError, "docx.*pdf"):
                load_resume_text(source)

    def test_security_resume_uses_security_profile_and_questions(self) -> None:
        snapshot = parse_resume(SECURITY_RESUME, source_name="李四-安服简历.md")
        report = build_report(snapshot, question_count=8)
        self.assertEqual(snapshot.profile, "security_service")
        self.assertIn("安服与渗透技术面题库", report)
        self.assertIn("SQL 注入", report)
        self.assertIn("文件上传", report)
        self.assertIn("简历依据", report)
        self.assertNotIn("VLAN 的作用", report)

    def test_generate_markdown_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "resume.md"
            source.write_text(SAMPLE_RESUME, encoding="utf-8")
            output_path, markdown = generate_markdown(source, output_dir=tmp, output_name="result.md")
            self.assertTrue(output_path.exists())
            self.assertEqual(output_path.name, "result.md")
            self.assertIn("理论知识高频追问", markdown)

    def test_resolve_output_path_defaults_to_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = resolve_output_path("my resume.pdf", output_dir=tmp, profile="security_service")
            self.assertEqual(path.suffix, ".md")
            self.assertIn("安服与渗透", path.name)
            explicit = resolve_output_path("resume.pdf", output_dir=tmp, output_name="面试题库")
            self.assertEqual(explicit.name, "面试题库.md")
            with self.assertRaisesRegex(ValueError, "file name"):
                resolve_output_path("resume.pdf", output_dir=tmp, output_name="nested/题库")


if __name__ == "__main__":
    unittest.main()
