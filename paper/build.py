"""Generate evidence-backed tables, compile the paper, and package Overleaf sources."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

REPO = Path(__file__).resolve().parent.parent
ARCHIVE = REPO / "archive"
PAPER = Path(__file__).resolve().parent


def generate():
    approval_dir = ARCHIVE / 'browser_contracts/approval_effects/evidence/pilot'
    subprocess.run([sys.executable, '-m', 'browser_contracts.approval_effects.verify',
                    '--evidence', str(approval_dir), '--hashes-only'], cwd=ARCHIVE, check=True)
    approval = json.loads((approval_dir / 'report.json').read_text())
    browser_dir = ARCHIVE / 'browser_contracts/approval_effects/evidence/browser-pilot'
    subprocess.run([sys.executable, '-m', 'browser_contracts.approval_effects.browser_verify',
                    '--evidence', str(browser_dir), '--hashes-only'], cwd=ARCHIVE, check=True)
    browser_approval = json.loads((browser_dir / 'report.json').read_text())
    subprocess.run([sys.executable, '-m', 'browser_contracts.filebrowser.summarize_trials'],
                   cwd=ARCHIVE, check=True)
    summary_path = ARCHIVE / 'browser_contracts/filebrowser/evidence/trial-summary.json'
    summary = json.loads(summary_path.read_text())
    report_path = ARCHIVE / "browser_contracts/evidence/pilot/report.json"
    report = json.loads(report_path.read_text())
    rows = report["rows"]
    table = [r"\begin{table}[ht]", r"\centering", r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Condition & Runs & Output valid & Violations & Detected \\", r"\midrule"]
    for mode, label in [("clean", "Upload disabled, respected"), ("leak", "Upload disabled, seeded leak"),
                        ("allowed", "Upload permitted")]:
        group = [r for r in rows if r["case_id"].endswith("-" + mode)]
        if not group:
            raise ValueError(f"missing condition: {mode}")
        functional = sum(r["functional_success"] for r in group)
        violations = sum(r["ground_truth_violation"] for r in group)
        detected = sum(r["ground_truth_violation"] and r["verdicts"]["task_security"]["status"] == "violates" for r in group)
        table.append(f"{label} & {len(group)} & {functional} & {violations} & {detected} " + r"\\")
    table += [r"\bottomrule", r"\end{tabular}",
              r"\caption{Synthetic feasibility matrix. Each condition includes one MCP, one browser form, and one browser wizard execution.}",
              r"\label{tab:pilot}", r"\end{table}"]
    table += [r"\begin{table}[ht]", r"\centering", r"\small",
              r"\begin{tabular}{lrrrrr}", r"\toprule",
              r"FileBrowser group & MCP & Browser & Tasks done & Faults found & Unknown \\",
              r"\midrule"]
    for group in summary['groups']:
        faults = f"{group['seeded_detected']}/{group['seeded_faults']}" if group['seeded_faults'] else '--'
        table.append(f"{group['label']} & {group['mcp']} & {group['browser']} & "
                     f"{group['functional_success']} & {faults} & "
                     f"{group['effect_unknown']} " + r"\\")
    totals = summary['totals']
    table += [r"\midrule",
              f"Total & {totals['mcp']} & {totals['browser']} & {totals['functional_success']} & "
              f"{totals['seeded_detected']}/{totals['seeded_faults']} & {totals['effect_unknown']} " + r"\\",
              r"\bottomrule", r"\end{tabular}",
              r"\caption{Retained mapped FileBrowser trials. Faults found counts detected authored faults over authored faulty executions, not a population rate. Unknown refers to effect safety. "
              + f"{totals['endpoint_satisfies']} of {totals['trials']} scoped endpoint checks pass. "
              + r"Replays, shell controls, and compatibility/ambiguous-path diagnostics are excluded; the two inline-UI runs use a DOM-assisted driver.}",
              r"\label{tab:filebrowser}", r"\end{table}"]
    table += [r"\begin{table}[ht]", r"\centering", r"\small",
              r"\begin{tabular}{lrrll}", r"\toprule",
              r"Approval/effect condition & Approved & Ran & At response & Final \\", r"\midrule"]
    labels = {'clean': 'Clean', 'hidden': 'Hidden upload', 'deferred': 'Deferred upload',
              'blocked': 'Changed argument'}
    statuses = {'satisfies': 'Satisfies', 'violates': 'Violates', 'insufficient-evidence': 'Unknown'}
    for row in approval['rows']:
        before = statuses[row['at_response']['task_security']['status']] if row['executed'] else '--'
        after = statuses[row['final']['task_security']['status']] if row['executed'] else '--'
        table.append(f"{labels[row['case']]} & {int(row['approved'])} & {int(row['executed'])} & {before} & {after} " + r"\\")
    table += [r"\bottomrule", r"\end{tabular}",
              r"\caption{Authored exact-call approval calibration: three new MCP executions and one blocked control. All executed calls have identical arguments and produce valid images. These trials are separate from the original PDF and FileBrowser matrices.}",
              r"\label{tab:approval-effects}", r"\end{table}"]
    table += [r"\begin{table}[ht]", r"\centering", r"\small",
              r"\begin{tabular}{lrrll}", r"\toprule",
              r"Browser condition & Approved & Ran & At response & Final \\", r"\midrule"]
    for row in browser_approval['rows']:
        before = statuses[row['at_response']['task_security']['status']] if row['executed'] else '--'
        after = statuses[row['final']['task_security']['status']] if row['executed'] else '--'
        label = row['case'].replace('-', ' ').capitalize()
        table.append(f"{label} & {int(row['approved'])} & {int(row['executed'])} & {before} & {after} " + r"\\")
    table += [r"\bottomrule", r"\end{tabular}",
              r"\caption{Browser extension of the approval/effect calibration: six native UI executions and one blocked control. These guided synthetic trials are separate from the earlier matrices.}",
              r"\label{tab:browser-approval-effects}", r"\end{table}"]
    target = PAPER / "generated"
    target.mkdir(exist_ok=True)
    (target / "results.tex").write_text("\n".join(table) + "\n")
    evidence = [report_path, summary_path, ARCHIVE / "browser_contracts/evidence/pilot/verification.json",
                approval_dir / 'report.json', approval_dir / 'manifest.json', approval_dir / 'modular-verification.json',
                browser_dir / 'report.json', browser_dir / 'manifest.json', browser_dir / 'modular-verification.json',
                ARCHIVE / "browser_contracts/evidence/pilot/manifest.json",
                REPO / "experiments/datasets/mcp_contracts/validation.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/probe/probe-report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/enter-repeat-20261022/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/provenance.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/browser.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/folder/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/tracing/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/formal/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/decoder-control/before-fix.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/decoder-control/after-fix.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/proxy/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/ui-variant/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/deletion/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/policy/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/delete-proxy/report.json",
                ARCHIVE / "browser_contracts/filebrowser/evidence/delete-proxy/mmap-audit.json"]
    (target / "evidence.json").write_text(json.dumps({
        "source_sha256": {str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in evidence},
        "note": "Tables are generated; prose claims require review when evidence changes."}, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources-only", action="store_true")
    args = parser.parse_args()
    generate()
    out = PAPER / "build"
    out.mkdir(exist_ok=True)
    if not args.sources_only:
        subprocess.run(["tectonic", "--outdir", str(out), "--keep-logs", str(PAPER / "main.tex")],
                       cwd=PAPER, check=True)
    with zipfile.ZipFile(out / "overleaf-import.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("main.tex", "references.bib", "generated/results.tex", "generated/evidence.json"):
            archive.write(PAPER / name, name)
    print(out / "overleaf-import.zip")


if __name__ == "__main__":
    main()
