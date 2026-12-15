"""Run every case in tests/cases.txt and write the report's test tables.

From the repository root:

    py -m tests.run            run the cases, print a summary
    py -m tests.run --table    also print the full table

Every run writes:
    results/test_cases.md       the full table (input, expected, actual, pass)
    results/test_cases.csv      the same data as CSV
    docs/generated/*.tex        Tables IV and V of the report, built from the same run

Exit code: 0 if every case passes or fails only as a documented discrepancy
(a case marked "known: yes"), 1 otherwise.
"""

import csv
import re
import sys
from pathlib import Path

from tests import SRC  # noqa: F401  (puts src/ on the import path)
from main import check_source

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "tests" / "cases.txt"
REP = re.compile(r"@rep\((.*?),(\d+)\)")


def load_cases(path=CASES):
    """Parse cases.txt into a list of dicts."""
    cases, current, in_input = [], None, False
    for line in path.read_text(encoding="utf-8").split("\n"):
        if line.startswith("==="):
            current = {"id": int(line[3:].strip()), "known": False, "input_lines": []}
            cases.append(current)
            in_input = False
        elif current is None or (not in_input and (line.startswith("#") or not line.strip())):
            continue
        elif in_input:
            current["input_lines"].append(line)
        elif line.startswith("input:"):
            in_input = True
        else:
            key, value = (part.strip() for part in line.split(":", 1))
            current[key] = value if key != "known" else value.lower() == "yes"
    for case in cases:
        case["raw"] = "\n".join(case.pop("input_lines")).rstrip("\n")
        case["source"] = REP.sub(lambda m: m.group(1) * int(m.group(2)), case["raw"])
    return cases


def run_cases(cases):
    for case in cases:
        case["actual"] = check_source(case["source"], semantic=case["mode"] == "semantic")
        case["passed"] = case["actual"] == case["expect"]
    return cases


def short(message):
    """'valid', or the error label ('Syntax error', ...), for the compact table."""
    if message == "valid":
        return "accept"
    return message.split(" error at line")[0] if " error at line" in message else "depth limit"


def shown_input(raw, newline=" ⏎ "):
    return REP.sub(lambda m: f"{m.group(1)}^{m.group(2)}", raw).replace("\n", newline) or "(empty)"


# ----- output writers --------------------------------------------------------

def markdown(cases):
    rows = ["| # | Mode | Input | Expected | Actual | Pass | What it tests |",
            "|---|---|---|---|---|---|---|"]
    for c in cases:
        cells = [str(c["id"]), c["mode"], f"`{shown_input(c['raw'])}`", c["expect"],
                 c["actual"], "✓" if c["passed"] else "✗", c["tests"]]
        rows.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
    return "\n".join(rows)


def write_csv(cases, path):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "mode", "input", "expected", "actual", "pass", "tests"])
        for c in cases:
            writer.writerow([c["id"], c["mode"], c["raw"], c["expect"], c["actual"],
                             "pass" if c["passed"] else "FAIL", c["tests"]])


def tex_escape(text):
    out = []
    for ch in text:
        out.append({"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "_": r"\_",
                    "#": r"\#", "%": r"\%", "&": r"\&", "$": r"\$", "^": r"\^{}",
                    "~": r"\~{}", "\n": r"$\hookleftarrow$\,"}.get(ch, ch))
    return "".join(out)


def tex_input(raw):
    """Typewriter input for LaTeX; @rep(X,N) becomes X with a superscript N."""
    pieces, last = [], 0
    for m in REP.finditer(raw):
        pieces.append(r"\texttt{" + tex_escape(raw[last:m.start()]) + "}")
        pieces.append(r"\texttt{" + tex_escape(m.group(1)) + r"}$^{" + m.group(2) + "}$")
        last = m.end()
    pieces.append(r"\texttt{" + tex_escape(raw[last:]) + "}")
    text = "".join(pieces).replace(r"\texttt{}", "")
    return text or r"\textit{(empty)}"


def tex_tables(cases, folder):
    folder.mkdir(parents=True, exist_ok=True)
    # Table IV: every case, compact
    lines = []
    for c in cases:
        mode = "S" if c["mode"] == "syntax" else "M"
        lines.append(" & ".join([str(c["id"]), mode, tex_input(c["raw"]),
                                 short(c["expect"]), short(c["actual"]),
                                 r"\checkmark" if c["passed"] else r"$\times$",
                                 tex_escape(c["tests"])]) + r" \\")
    (folder / "table_cases.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Table V: every rejected input with the message it produced
    lines = []
    for c in cases:
        if c["actual"] != "valid":
            message = c["actual"]
            label, _, rest = message.partition(" at ")
            if rest:
                position, _, text = rest.partition(": ")
                position = position.replace("line ", "").replace("column ", "")
                message = f"{label.split()[0]} {position}: {text}"
            lines.append(f"{c['id']} & {tex_input(c['raw'])} & {tex_escape(message)}" + r" \\")
    (folder / "table_messages.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Numbers quoted in the report text
    passed = sum(c["passed"] for c in cases)
    numbers = {
        "NumCases": len(cases),
        "NumPassed": passed,
        "NumFailed": len(cases) - passed,
        "NumRejected": sum(c["actual"] != "valid" for c in cases),
    }
    (folder / "numbers.tex").write_text(
        "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in numbers.items()), encoding="utf-8")


def main(argv=None):
    # Windows may default to a legacy encoding when output is redirected to a
    # file; the tables contain non-ASCII symbols (✓, ε), so always use UTF-8.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:] if argv is None else argv
    cases = run_cases(load_cases())
    table = markdown(cases)
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    (results / "test_cases.md").write_text(
        "Produced by `py -m tests.run --table`\n\n" + table + "\n", encoding="utf-8")
    write_csv(cases, results / "test_cases.csv")
    tex_tables(cases, ROOT / "docs" / "generated")

    if "--table" in argv:
        print(table)
        print()
    failed = [c for c in cases if not c["passed"]]
    unexpected = [c for c in failed if not c["known"]]
    print(f"{len(cases)} cases: {len(cases) - len(failed)} passed, {len(failed)} failed "
          f"({len(failed) - len(unexpected)} documented discrepancy, {len(unexpected)} unexpected)")
    for c in failed:
        tag = "documented" if c["known"] else "UNEXPECTED"
        print(f"  case {c['id']} ({tag}): expected {c['expect']!r}, got {c['actual']!r}")
    print("Wrote results/test_cases.md, results/test_cases.csv, docs/generated/")
    return 1 if unexpected else 0


if __name__ == "__main__":
    sys.exit(main())
