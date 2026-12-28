"""Reproducible code size and complexity metrics for DoorShare.

Usage:
    .venv/bin/python dev/code_metrics.py
    .venv/bin/python dev/code_metrics.py --compare HEAD
    .venv/bin/python dev/code_metrics.py --compare v0.7.5
"""

from __future__ import annotations

import argparse
import ast
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent.parent
PKG_DIR = ROOT / "custom_components" / "doorshare"
WWW_DIR = PKG_DIR / "www"


def _measure_python_source(src: str, filename: str) -> tuple[int, int, int, int, int]:
    lines = src.splitlines()
    loc = len(lines)
    sloc = sum(1 for line in lines if line.strip() and not line.strip().startswith("#"))
    tree = ast.parse(src, filename=filename)
    stmts = sum(1 for node in ast.walk(tree) if isinstance(node, ast.stmt))
    nodes = sum(1 for _ in ast.walk(tree))
    funcs = sum(
        1
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    return loc, sloc, stmts, nodes, funcs


def _measure_current() -> tuple[
    dict[str, tuple[int, int, int, int, int]], dict[str, tuple[int, int]]
]:
    py_metrics = {
        path.name: _measure_python_source(path.read_text(encoding="utf-8"), str(path))
        for path in sorted(PKG_DIR.glob("*.py"))
    }
    www_metrics = {}
    for path in sorted(WWW_DIR.glob("*")):
        if path.suffix in (".js", ".html"):
            lines = path.read_text(encoding="utf-8").splitlines()
            www_metrics[path.name] = (
                len(lines),
                sum(1 for line in lines if line.strip()),
            )
    return py_metrics, www_metrics


def _measure_git_ref(ref: str) -> dict[str, tuple[int, int, int, int, int]]:
    git = shutil.which("git")
    if git is None:
        return {}
    metrics: dict[str, tuple[int, int, int, int, int]] = {}
    for path in sorted(PKG_DIR.glob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        res = subprocess.run(  # noqa: S603
            [git, "show", f"{ref}:{rel}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            metrics[path.name] = _measure_python_source(res.stdout, rel)
    return metrics


def _sum_py(
    metrics: dict[str, tuple[int, int, int, int, int]],
) -> tuple[int, int, int, int, int]:
    return (
        sum(v[0] for v in metrics.values()),
        sum(v[1] for v in metrics.values()),
        sum(v[2] for v in metrics.values()),
        sum(v[3] for v in metrics.values()),
        sum(v[4] for v in metrics.values()),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure DoorShare code metrics.")
    parser.add_argument(
        "--compare",
        metavar="GIT_REF",
        help="Compare current Python totals against a git ref (e.g. HEAD, v0.7.5).",
    )
    args = parser.parse_args()

    py_metrics, www_metrics = _measure_current()
    totals = _sum_py(py_metrics)

    print(f"{'File':<22} {'LOC':>5} {'SLOC':>5} {'Stmts':>6} {'AST':>6} {'Funcs':>5}")
    print("-" * 55)
    for name, (loc, sloc, stmts, nodes, funcs) in py_metrics.items():
        print(f"{name:<22} {loc:>5} {sloc:>5} {stmts:>6} {nodes:>6} {funcs:>5}")
    print("-" * 55)
    print(
        f"{'TOTAL':<22} {totals[0]:>5} {totals[1]:>5} {totals[2]:>6} {totals[3]:>6} {totals[4]:>5}"
    )

    if args.compare:
        base_metrics = _measure_git_ref(args.compare)
        base = _sum_py(base_metrics)
        diff = tuple(cur - old for cur, old in zip(totals, base, strict=True))
        print(
            f"{'DELTA vs ' + args.compare:<22} "
            f"{diff[0]:>+5} {diff[1]:>+5} {diff[2]:>+6} {diff[3]:>+6} {diff[4]:>+5}"
        )

    print()
    for name, (loc, sloc) in www_metrics.items():
        print(f"{name:<22} {loc:>5} {sloc:>5}")

    ruff = shutil.which("ruff") or str(ROOT / ".venv" / "bin" / "ruff")
    if Path(ruff).is_file():
        res = subprocess.run(  # noqa: S603
            [
                ruff,
                "check",
                "--select",
                "C901,SIM,RET",
                "--output-format=concise",
                "--quiet",
                str(PKG_DIR),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        print()
        issues = [
            line
            for line in res.stdout.splitlines()
            if line.strip() and not line.startswith("Found ")
        ]
        print(f"ruff C901/SIM/RET findings: {len(issues)}")


if __name__ == "__main__":
    main()
