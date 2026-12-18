#!/usr/bin/env python3
"""Apply the repository's whitespace and Python formatting rules."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _is_python_source(path: Path, contents: bytes) -> bool:
    if path.suffix in {".py", ".pyi"}:
        return True

    first_line = contents.splitlines()[0] if contents else b""
    return first_line.startswith(b"#!") and b"python" in first_line.lower()


def _strip_trailing_whitespace(contents: bytes) -> bytes:
    cleaned_lines = []
    for line in contents.splitlines(keepends=True):
        if line.endswith(b"\r\n"):
            body, ending = line[:-2], b"\r\n"
        elif line.endswith((b"\n", b"\r")):
            body, ending = line[:-1], line[-1:]
        else:
            body, ending = line, b""
        cleaned_lines.append(body.rstrip(b" \t") + ending)
    return b"".join(cleaned_lines)


def _tab_indentation_lines(contents: bytes) -> list[int]:
    lines = []
    for line_number, line in enumerate(contents.splitlines(), start=1):
        indentation = line[: len(line) - len(line.lstrip(b" \t"))]
        if b"\t" in indentation:
            lines.append(line_number)
    return lines


def _print_walkthrough(
    modified_paths: list[Path],
    tab_indentation: dict[Path, list[int]],
    black_failed: bool,
) -> None:
    print("\nFormatting checks failed.", file=sys.stderr)

    if modified_paths:
        print("The hook reformatted these files:", file=sys.stderr)
        for path in modified_paths:
            print(f"  - {path}", file=sys.stderr)

    if tab_indentation:
        print("Python indentation used tabs on these lines:", file=sys.stderr)
        for path, line_numbers in tab_indentation.items():
            displayed = ", ".join(str(number) for number in line_numbers[:10])
            suffix = " ..." if len(line_numbers) > 10 else ""
            print(f"  - {path}: {displayed}{suffix}", file=sys.stderr)
        print("Use four spaces for each indentation level.", file=sys.stderr)

    if black_failed:
        print(
            "Black could not format one or more Python files. Fix the syntax error shown "
            "above before retrying.",
            file=sys.stderr,
        )

    print(
        "\nTo finish the commit:\n"
        "  1. Review the automatic edits with: git diff\n"
        "  2. Run every check with: pre-commit run --all-files\n"
        "  3. Stage the corrected files with: git add <files>\n"
        "  4. Retry the commit.\n",
        file=sys.stderr,
    )


def main(arguments: list[str]) -> int:
    paths = sorted({Path(argument) for argument in arguments})
    original_contents: dict[Path, bytes] = {}
    python_paths = []
    tab_indentation: dict[Path, list[int]] = {}

    for path in paths:
        if not path.is_file():
            continue

        contents = path.read_bytes()
        original_contents[path] = contents
        cleaned_contents = _strip_trailing_whitespace(contents)
        if cleaned_contents != contents:
            path.write_bytes(cleaned_contents)

        if _is_python_source(path, cleaned_contents):
            python_paths.append(path)
            tab_lines = _tab_indentation_lines(cleaned_contents)
            if tab_lines:
                tab_indentation[path] = tab_lines

    black_failed = False
    if python_paths:
        result = subprocess.run(
            [sys.executable, "-m", "black", "--quiet", *map(str, python_paths)],
            check=False,
        )
        black_failed = result.returncode != 0

    modified_paths = [
        path
        for path, contents in original_contents.items()
        if path.read_bytes() != contents
    ]
    if modified_paths or tab_indentation or black_failed:
        _print_walkthrough(modified_paths, tab_indentation, black_failed)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
