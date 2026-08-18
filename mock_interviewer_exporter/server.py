from __future__ import annotations

from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .core import generate_markdown, parse_resume, build_report, resolve_output_path


mcp = FastMCP(
    "mock-interviewer-exporter",
    instructions=(
        "Generate a Markdown interview prep sheet from a resume and save it to the desktop. "
        "Use this when the user wants interview questions and reference answers derived from a resume."
    ),
)


@mcp.tool(
    name="generate_resume_interview_md",
    description="Generate an interview question-and-answer markdown file from a resume and save it to the desktop.",
)
def generate_resume_interview_md(
    resume_path: str | None = None,
    resume_text: str | None = None,
    title: str | None = None,
    question_count: int = 18,
    output_dir: str | None = None,
    output_name: str | None = None,
) -> str:
    if not resume_path and not resume_text:
        raise ValueError("Provide either resume_path or resume_text.")

    if resume_path:
        output_path, _ = generate_markdown(
            Path(resume_path),
            title=title,
            question_count=question_count,
            output_dir=output_dir,
            output_name=output_name,
        )
        return f"Generated Markdown saved to {output_path}"

    snapshot = parse_resume(resume_text or "", source_name="resume.txt")
    markdown = build_report(snapshot, question_count=question_count, title=title)
    output_path = resolve_output_path(
        "resume.txt",
        output_dir=output_dir,
        output_name=output_name,
        profile=snapshot.profile,
    )
    output_path.write_text(markdown, encoding="utf-8")
    return f"Generated Markdown saved to {output_path}"


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
