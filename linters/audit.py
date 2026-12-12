"""Run the repository's lint checks and retain every tool's diagnostics."""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

REPORTS = Path("lint-results")


def tracked(*patterns):
    output = subprocess.check_output(["git", "ls-files", "-z", "--", *patterns])
    return [os.fsdecode(name) for name in output.split(b"\0") if name]


def checks():
    python = tracked("*.py")
    workflows = tracked(".github/workflows/*.yml", ".github/workflows/*.yaml")
    prose = tracked("*.py", "*.rst", "*.md", "*.yaml", "*.yml", "*.toml",
                    "*Makefile", "*Dockerfile", "CHANGE_LOG", "LICENSE.txt")
    # Each entry specifies the command, report format and exit code for findings.
    return [
        (["flake8", "--jobs=1", "--format=%(path)s:%(row)d:%(col)d: %(code)s %(text)s",
          "--no-show-source", *python], "flake8", 1),
        (["ruff", "check", "--output-format=json", *python, *tracked("*.ipynb")], "json", 1),
        (["ty", "check", "--output-format", "gitlab", "numerous"], "json", 1),
        (["bandit", "-q", "-r", "numerous", "-f", "json"], "bandit", 1),
        (["deptry", "numerous", "--json-output", str(REPORTS / "deptry.json")], "deptry", 1),
        (["codespell", "--count", *prose], "codespell", 65),
        (["sphinx-lint", "-j", "1", *tracked("*.rst")], "locations", 1),
        (["rumdl", "check", "--output-format", "json", *tracked("*.md")], "json", 1),
        (["yamllint", "-f", "parsable", *tracked("*.yml", "*.yaml")], "locations", 1),
        (["actionlint", "-format", "{{json .}}", *workflows], "json", 1),
        (["zizmor", "--offline", "--no-exit-codes", "--format", "json", *workflows], "json", 0),
        (["hadolint", "--format", "json", *tracked("*Dockerfile")], "json", 1),
        (["validate-pyproject", "pyproject.toml"], "schema", 1),
    ]


def findings(format_name, stdout, stderr):
    if format_name == "flake8":
        return len(re.findall(r"^.+?:\d+:\d+: [A-Z]+\d+ ", stdout, re.MULTILINE))
    if format_name == "locations":
        return len(re.findall(r"^.+?:\d+(?::\d+)?: ", stdout + "\n" + stderr, re.MULTILINE))
    if format_name == "schema":
        return len(re.findall(r"^Invalid file:", stdout, re.MULTILINE))
    if format_name == "codespell":
        return int(stderr.strip().splitlines()[-1])
    if format_name == "deptry":
        stdout = (REPORTS / "deptry.json").read_text(encoding="utf-8")
    report = json.loads(stdout)
    if format_name == "bandit":
        if report["errors"]:
            raise ValueError(f"Bandit could not scan {len(report['errors'])} file(s)")
        report = report["results"]
    if not isinstance(report, list):
        raise ValueError("Expected a JSON array of diagnostics")
    return len(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-only", action="store_true", help="Exit successfully if only lint findings occur")
    args = parser.parse_args()
    REPORTS.mkdir(exist_ok=True)
    # deptry writes its JSON directly, so an earlier report must not mask a failed run.
    (REPORTS / "deptry.json").unlink(missing_ok=True)
    rows = ["| Tool | Findings |", "| --- | ---: |"]
    total = 0
    failed = False
    for command, format_name, findings_exit in checks():
        name = command[0]
        try:
            result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", check=False)
            if format_name in {"json", "bandit"}:
                (REPORTS / f"{name}.json").write_text(result.stdout, encoding="utf-8")
                (REPORTS / f"{name}.log").write_text(result.stderr, encoding="utf-8")
            else:
                (REPORTS / f"{name}.log").write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
            if result.returncode not in {0, findings_exit}:
                raise ValueError(f"exit code {result.returncode}")
            count = findings(format_name, result.stdout, result.stderr)
            if result.returncode and not count:
                raise ValueError(f"exit code {result.returncode} with no recognized findings")
        except (OSError, ValueError, KeyError, IndexError) as exc:
            rows.append(f"| {name} | Tool error |")
            print(f"{name}: {exc}", flush=True)
            failed = True
        else:
            rows.append(f"| {name} | {count} |")
            total += count
    label = "Subtotal of completed checks" if failed else "Total"
    rows.append(f"| **{label}** | **{total}** |")
    summary = "\n".join(rows) + "\n"
    (REPORTS / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    if failed:
        return 2
    return int(bool(total) and not args.report_only)


if __name__ == "__main__":
    raise SystemExit(main())
