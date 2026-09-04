# 📊 Data Quality & Integrity Report

**Generated on:** 2026-08-03 00:20:12

---

## 1. File Overview & Row Counts

| Dataset | File Name | Status | Total Rows | Null Values |
| :--- | :--- | :---: | :---: | :---: |
| **Members** | `members.csv` | 🟢 EXISTS | 100 | 0 |
| **Certifications** | `certifications.csv` | 🟢 EXISTS | 258 | 0 |
| **Events** | `events.csv` | 🟢 EXISTS | 15 | 0 |
| **Participations** | `event_participation.csv` | 🟢 EXISTS | 301 | 0 |
| **Engagement Scores** | `engagement_scores.csv` | 🟢 EXISTS | 100 | 0 |

---

## 2. Temporal & Logic Checks

### 🔴 FAILED Certification Dates vs. Join Dates
> ⚠️ **Issue Found:** 111 certifications were obtained **before** the member's join date.

#### Sample Invalid Records:
| Member ID | Join Date | Cert Date |
| :--- | :---: | :---: |
| `efe4be36...` | 2024-11-04 | 2024-06-15 |
| `2b3281f4...` | 2024-09-30 | 2023-08-19 |
| `98df7a85...` | 2025-07-22 | 2024-10-20 |
| `369d0580...` | 2025-02-23 | 2025-02-15 |
| `369d0580...` | 2025-02-23 | 2024-05-25 |

### 🔴 FAILED Participation Dates vs. Event Dates
> ⚠️ **Issue Found:** 301 participation records do not match the event's actual scheduled date.
