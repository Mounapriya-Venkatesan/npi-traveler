"""Write the technician traveler and the lab report as Markdown."""
from __future__ import annotations

from collections import Counter
from pathlib import Path


def traveler(proc, serial="__________"):
    """A printable work instruction with sign-off blanks for each step."""
    L = [f"# Traveler: {proc['title']}", "",
         f"Document {proc['doc']} rev {proc['rev']} ({proc['kind']} procedure). "
         "Synthetic example, not a real product procedure.", "",
         f"Serial: {serial}    Operator: ________    Date: ________    ESD check done: [ ]", "",
         "| Step | Instruction | Tools | Cert | ESD | Record | Tech | Inspector |",
         "|---|---|---|---|---|---|---|---|"]
    for s in proc["steps"]:
        m = s.get("measure")
        rec = f"{m['name']} ____ {m['unit']} ({m['min']}–{m['max']})" if m else "done [ ]"
        if s["hold"]:
            rec += " **HOLD: stop for engineering**"
        L.append(f"| {s['id']} | {s['text']} | {', '.join(s['tools']) or '-'} | {s['cert'] or '-'} | "
                 f"{'yes' if s['esd'] else 'no'} | {rec} | ____ | {'____' if s['inspect'] else '-'} |")
    return "\n".join(L) + "\n"


def lab_report(results, maint, gaps, needed_certs, readiness_rows, today):
    ncrs = [n for r in results for n in r.ncrs]
    issues = [i for r in results for i in r.issues]
    builds = [r for r in results]
    fpy = sum(r.first_pass for r in builds) / len(builds) if builds else 0
    L = ["# NPI lab report (synthetic data)", "",
         f"As of {today}. All units, people, tools and procedures are invented for illustration.", "",
         "## Summary", "",
         f"- Build and repair records audited: {len(builds)}",
         f"- First-pass rate (no issues of any kind): {fpy:.0%}",
         f"- Nonconformance reports raised: {len(ncrs)}",
         f"- Process issues found: {len(issues)}", ""]
    L += ["## Issue Pareto", "", "| Issue type | Count | Share |", "|---|---|---|"]
    for kind, n in Counter(i.kind for i in issues).most_common():
        L.append(f"| {kind} | {n} | {n / len(issues):.0%} |")
    L += ["", "## Out-of-limit steps (NCR Pareto)", "", "| Procedure step | NCRs |", "|---|---|"]
    for (doc, step), n in Counter((x.procedure, x.step) for x in ncrs).most_common():
        L.append(f"| {doc} {step} | {n} |")
    L += ["", "## Nonconformance reports", "",
          "| NCR | Serial | Step | Measurement | Value | Limits | Disposition |", "|---|---|---|---|---|---|---|"]
    for x in ncrs:
        L.append(f"| {x.number} | {x.serial} | {x.step} | {x.defect} | {x.measured} | "
                 f"{x.limits[0]}–{x.limits[1]} | {x.disposition} |")
    L += ["", "## All process issues", "", "| Serial | Step | Type | Detail |", "|---|---|---|---|"]
    for i in issues:
        L.append(f"| {i.serial} | {i.step or '-'} | {i.kind} | {i.detail} |")
    L += ["", "## Readiness check for the next shift", "", "| Operator | Procedure | Result | Reasons |", "|---|---|---|---|"]
    for op, doc, go, reasons in readiness_rows:
        L.append(f"| {op} | {doc} | {'GO' if go else 'NO-GO'} | {'; '.join(reasons) or '-'} |")
    L += ["", "## Calibration and preventive maintenance due in 30 days", "",
          "| Tool | Name | Type | Due | Status |", "|---|---|---|---|---|"]
    for tid, name, kind, due, status in maint:
        L.append(f"| {tid} | {name} | {kind} | {due} | {status} |")
    L += ["", f"## Training matrix gaps (certifications needed: {', '.join(needed_certs)})", "",
          "| Technician | Name | Certification | Expires | Status |", "|---|---|---|---|---|"]
    for pid, name, cert, exp, status in gaps:
        L.append(f"| {pid} | {name} | {cert} | {exp or '-'} | {status} |")
    return "\n".join(L) + "\n"


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
