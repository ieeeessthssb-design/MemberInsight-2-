import os
import pandas as pd
from datetime import datetime

# File Paths
MEMBERS_CSV = "members.csv"
CERTS_CSV = "certifications.csv"
EVENTS_CSV = "events.csv"
PARTICIPATIONS_CSV = "event_participation.csv"
SCORES_CSV = "engagement_scores.csv"

REPORT_FILE = "DATA_QUALITY_REPORT.md"

def generate_report():
    report_lines = []
    report_lines.append("# 📊 Data Quality & Integrity Report\n")
    report_lines.append(f"**Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    report_lines.append("---\n")

    # 1. File Status Check
    report_lines.append("## 1. File Overview & Row Counts\n")
    report_lines.append("| Dataset | File Name | Status | Total Rows | Null Values |")
    report_lines.append("| :--- | :--- | :---: | :---: | :---: |")

    files = {
        "Members": MEMBERS_CSV,
        "Certifications": CERTS_CSV,
        "Events": EVENTS_CSV,
        "Participations": PARTICIPATIONS_CSV,
        "Engagement Scores": SCORES_CSV
    }

    dataframes = {}

    for name, file_path in files.items():
        if os.path.exists(file_path):
            df = pd.read_csv(file_path)
            dataframes[name] = df
            null_count = df.isnull().sum().sum()
            report_lines.append(f"| **{name}** | `{file_path}` | 🟢 EXISTS | {len(df)} | {null_count} |")
        else:
            report_lines.append(f"| **{name}** | `{file_path}` | 🔴 MISSING | 0 | N/A |")

    report_lines.append("\n---\n")
    report_lines.append("## 2. Temporal & Logic Checks\n")

    # Check 1: Certifications before join date
    if "Members" in dataframes and "Certifications" in dataframes:
        members_df = dataframes["Members"]
        certs_df = dataframes["Certifications"]

        merged_certs = certs_df.merge(members_df, left_on="member_id", right_on="id")
        merged_certs["date_adhesion"] = pd.to_datetime(merged_certs["date_adhesion"])
        merged_certs["date_obtention"] = pd.to_datetime(merged_certs["date_obtention"])

        invalid_certs = merged_certs[merged_certs["date_obtention"] < merged_certs["date_adhesion"]]
        cert_status = "🔴 FAILED" if not invalid_certs.empty else "🟢 PASSED"
        
        report_lines.append(f"### {cert_status} Certification Dates vs. Join Dates")
        if not invalid_certs.empty:
            report_lines.append(f"> ⚠️ **Issue Found:** {len(invalid_certs)} certifications were obtained **before** the member's join date.\n")
            report_lines.append("#### Sample Invalid Records:")
            report_lines.append("| Member ID | Join Date | Cert Date |")
            report_lines.append("| :--- | :---: | :---: |")
            for _, row in invalid_certs.head(5).iterrows():
                report_lines.append(f"| `{row['member_id'][:8]}...` | {row['date_adhesion'].strftime('%Y-%m-%d')} | {row['date_obtention'].strftime('%Y-%m-%d')} |")
        else:
            report_lines.append("> ✨ All certification dates occur on or after member join dates.\n")

    # Check 2: Event participation dates
    if "Events" in dataframes and "Participations" in dataframes:
        events_df = dataframes["Events"]
        parts_df = dataframes["Participations"]

        merged_parts = parts_df.merge(events_df, left_on="event_id", right_on="id")
        
        date_col_part = "date_x" if "date_x" in merged_parts.columns else "date_participation"
        date_col_event = "date_y" if "date_y" in merged_parts.columns else "date_event"

        if date_col_part in merged_parts.columns and date_col_event in merged_parts.columns:
            merged_parts["p_date"] = pd.to_datetime(merged_parts[date_col_part]).dt.date
            merged_parts["e_date"] = pd.to_datetime(merged_parts[date_col_event]).dt.date

            mismatched = merged_parts[merged_parts["p_date"] != merged_parts["e_date"]]
            part_status = "🔴 FAILED" if not mismatched.empty else "🟢 PASSED"

            report_lines.append(f"\n### {part_status} Participation Dates vs. Event Dates")
            if not mismatched.empty:
                report_lines.append(f"> ⚠️ **Issue Found:** {len(mismatched)} participation records do not match the event's actual scheduled date.\n")
            else:
                report_lines.append("> ✨ All participation dates perfectly match event dates.\n")

    # Write out to Markdown
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print(f"✅ Data quality report successfully generated: {REPORT_FILE}")

if __name__ == "__main__":
    generate_report()