"""Checks the code rules: file <= ~150 lines, function <= ~30 lines, comment above each def."""

import ast
import sys
from pathlib import Path

MAX_FILE, MAX_FUNC = 155, 32
ROOT = Path(__file__).resolve().parent.parent
SKIP = {".venv", "venv", "docs", "__pycache__", "versions"}


# Returns True when the line above the def (or its first decorator) is a # comment.
def _has_comment(lines: list[str], node: ast.AST) -> bool:
    first = min([node.lineno] + [d.lineno for d in node.decorator_list])
    return first >= 2 and lines[first - 2].strip().startswith("#")


# Reports every rule a Python file breaks.
def check_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    problems = [f"{path}: {len(lines)} lines"] if len(lines) > MAX_FILE else []
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            size = node.end_lineno - node.lineno + 1
            if size > MAX_FUNC:
                problems.append(f"{path}:{node.lineno} {node.name} is {size} lines")
            if not _has_comment(lines, node):
                problems.append(f"{path}:{node.lineno} {node.name} has no comment above it")
    return problems


# Walks the project and prints all problems; exits 1 if there are any.
def main() -> int:
    files = [p for p in ROOT.rglob("*.py") if not SKIP & set(p.parts)]
    problems = [msg for path in sorted(files) for msg in check_file(path)]
    print("\n".join(problems) or "all Python files follow the rules")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
