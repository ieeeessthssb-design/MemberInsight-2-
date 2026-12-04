import json
import os
import sys

def main():
    summary_file = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary_file:
        print("GITHUB_STEP_SUMMARY not set.")
        sys.exit(0)

    bandit_status = os.getenv("BANDIT_STATUS", "failed")
    pytest_status = os.getenv("PYTEST_STATUS", "failed")
    linter_status = os.getenv("LINTER_STATUS", "failed")

    coverage_pct = "N/A"
    try:
        with open("coverage.json") as f:
            cov_data = json.load(f)
            pct = cov_data.get("totals", {}).get("percent_covered", 0)
            coverage_pct = f"{pct:.1f}%"
    except Exception:
        pass

    with open(summary_file, "a") as out:
        out.write("## 📊 CI Pipeline Execution Report\n")
        out.write("---\n")
        out.write("### 🛡️ Execution Summary\n")
        out.write("| Check | Status | Info |\n")
        out.write("| :--- | :---: | :--- |\n")
        
        b_badge = "🟢 PASSED" if bandit_status == "success" else "🔴 FAILED"
        p_badge = "🟢 PASSED" if pytest_status == "success" else ("⏸️ SKIPPED" if pytest_status == "skipped" else "🔴 FAILED")
        l_badge = "🟢 PASSED" if linter_status == "success" else ("⏸️ SKIPPED" if linter_status == "skipped" else "🔴 FAILED")
        
        out.write(f"| **Bandit Security Scan** | {b_badge} | Static analysis |\n")
        out.write(f"| **Pytest Suite** | {p_badge} | Coverage: **{coverage_pct}** |\n")
        out.write(f"| **Flake8 Linter** | {l_badge} | Code style enforcement |\n")

    try:
        with open("bandit_results.json") as f:
            data = json.load(f)
        
        results = data.get("results", [])
        if results:
            with open(summary_file, "a") as out:
                out.write("\n### 🚨 Detailed Security Issues Found\n\n")
                out.write("| Severity | File | Line | Issue Description | Rule |\n")
                out.write("| :---: | :--- | :---: | :--- | :--- |\n")
                for issue in results:
                    sev = issue.get("issue_severity", "LOW")
                    badge = "🔴 HIGH" if sev == "HIGH" else ("🟠 MEDIUM" if sev == "MEDIUM" else "🟡 LOW")
                    fname = issue.get("filename", "")
                    line = issue.get("line_number", "")
                    text = issue.get("issue_text", "")
                    test_id = issue.get("test_id", "")
                    out.write(f"| {badge} | `{fname}` | `{line}` | {text} | `{test_id}` |\n")
        else:
            with open(summary_file, "a") as out:
                out.write("\n✨ **No security vulnerabilities found!**\n")
    except Exception as e:
        with open(summary_file, "a") as out:
            out.write(f"\n*Could not load detailed security report: {e}*\n")

if __name__ == "__main__":
    main()