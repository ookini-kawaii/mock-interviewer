from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .core import generate_markdown, parse_resume, build_report, resolve_output_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mock-interviewer-export",
        description="Generate a resume-based interview question and answer Markdown file.",
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--resume", type=Path, help="Path to a resume file (.pdf/.docx/.txt/.md).")
    source.add_argument("--text", help="Raw resume text pasted directly on the command line.")
    parser.add_argument("--title", help="Override the markdown title.")
    parser.add_argument("--output-dir", type=Path, help="Directory to write the markdown file into.")
    parser.add_argument("--output-name", help="Explicit markdown file name.")
    parser.add_argument("--questions", type=int, default=18, help="Number of question-answer blocks to generate.")
    parser.add_argument("--stdout", action="store_true", help="Print the markdown to stdout after writing the file.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.resume:
        output_path, markdown = generate_markdown(
            args.resume,
            title=args.title,
            question_count=args.questions,
            output_dir=args.output_dir,
            output_name=args.output_name,
        )
    else:
        snapshot = parse_resume(args.text, source_name="pasted-resume.txt")
        markdown = build_report(snapshot, question_count=args.questions, title=args.title)
        output_path = resolve_output_path(
            "pasted-resume.txt",
            output_dir=args.output_dir,
            output_name=args.output_name,
            profile=snapshot.profile,
        )
        output_path.write_text(markdown, encoding="utf-8")

    print(f"Markdown written to: {output_path}")
    if args.stdout:
        print()
        sys.stdout.write(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
