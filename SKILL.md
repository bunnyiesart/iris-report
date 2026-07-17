Generate a SOC shift report PDF from IRIS case data.

---

## Dependencies

- **mcp-iris** MCP server must be configured and running ([bunnyiesart/mcp-iris](https://github.com/bunnyiesart/mcp-iris))
- **fpdf2** Python library: `pip install fpdf2`
- **gen_report.py** must be present in the same directory as this SKILL.md

---

## Workflow

### Step 1 — Ask period

Ask the user in chat:

> "Qual período do relatório? (ex: 14-17 Jul, semana passada, ontem)"

Parse the natural language response into `start` (YYYY-MM-DD) and `end` (YYYY-MM-DD).
If the year is ambiguous, use the current year.

### Step 2 — Ask analysts

Ask the user in chat:

> "Quais analistas incluir? (nomes, logins separados por vírgula)"

Accept any format — full names, logins, or a mix. Each entry becomes one analyst section in the report.

### Step 3 — Load config

Look for `config.json` in the same directory as SKILL.md. If not found, fall back to `config.example.json`. Extract:
- `org_name` — displayed in the report header
- `palette` — optional color overrides (RED, BLACK, WHITE)
- `output_dir` — where to save the PDF (default: `~/Desktop`)
- `analyst_colors` — optional map of login → RGB color for the analyst chip

### Step 4 — Collect data from IRIS

For each analyst provided in Step 2, call `mcp__iris__list_cases` with:
```
start=<start>, end=<end>, case_owner_id=<id>, page=1
```

To resolve `case_owner_id`, call `mcp__iris__get_reference_data(types=["users"])` and match the analyst login or name.

Paginate until `has_more=False`. Results may be saved to tool-results files if too large — parse them with jq or Python as instructed by the tool output.

Collect all cases across all pages. A case belongs to the period if its `initial_date` (not `open_date`) falls within `start` to `end` (inclusive).

> **IMPORTANT:** `open_date` is an artificial timestamp (always midnight UTC). Always use `initial_date` for period filtering and `modification_date - initial_date` for resolution time. Never use `open_date` for time calculations.

### Step 5 — Calculate statistics

For each analyst, compute from their filtered cases:

**Resolution time** (delta = `modification_date - initial_date`, in minutes, discard negatives):
- **Median** — middle value of sorted deltas
- **Mode** — most common 5-minute bucket (e.g. if most deltas are 7–11 min → mode = "10 min")
- **Mean** — arithmetic average

Format times: under 60 min → "X min"; 60+ min → "Xh Ymin".

**Hourly distribution** — list of 24 integers, using hour of `modification_date`.

**Days worked** — which days of the period had at least 1 closed case (by `initial_date`).

**By-day counts** — dict of day number → case count.

**Disposition** — count cases by `status` field:
- `true_positive_without_impact`
- `true_positive_with_impact`
- `false_positive`
- `legitimate`
- `unknown`

**Open cases** — cases where `state.state_id != 9` (not Closed): collect `case_id`, `name`, `initial_date`, `owner.user_login`.

**Total closed** — cases where `state.state_id == 9`.

### Step 6 — Build report data JSON

Assemble a JSON object with this exact structure and write it to a temp file (e.g. `/tmp/iris_report_data.json`):

```json
{
  "org_name": "<from config>",
  "period_label": "14-17 Jul 2026",
  "period_start": "2026-07-14",
  "period_end": "2026-07-17",
  "generated_at": "2026-07-17T10:00:00",
  "total_closed": 926,
  "total_open": 2,
  "by_day": {
    "14": 183,
    "15": 489,
    "16": 182,
    "17": 72
  },
  "disposition": {
    "true_positive_without_impact": 470,
    "true_positive_with_impact": 0,
    "false_positive": 164,
    "legitimate": 41,
    "unknown": 84
  },
  "analysts": [
    {
      "login": "analyst.login",
      "display_name": "Full Name",
      "initial": "F",
      "color": [60, 180, 100],
      "total": 524,
      "days_label": "Mon 14  |  Tue 15  |  Wed 16",
      "shift_label": "auto",
      "median": "23 min",
      "mode": "20 min",
      "mean": "27 min",
      "hourly": [0,0,0,0,0,0,14,24,44,28,48,21,1,0,0,0,0,0,5,8,8,63,249,11],
      "by_day": {"14": 45, "15": 387, "16": 61, "17": 31}
    }
  ],
  "open_cases": [
    {
      "case_id": 58509,
      "name": "#58509 - [client] Alert name",
      "initial_date": "2026-07-16T14:22:00-03:00",
      "owner": "analyst.login"
    }
  ],
  "output_path": "~/Desktop/SOC_Report_14-17Jul2026.pdf"
}
```

For `shift_label`: if the user didn't specify shifts, derive it from the hourly distribution — find the 3-hour window with the highest sum and label it (e.g. "peak 06h-12h BRT").

For `color`: if not in `config.json`, assign from a default palette cycling through:
`[60,180,100]`, `[60,120,200]`, `[230,150,40]`, `[160,90,210]`, `[200,80,80]`, `[40,160,160]`

### Step 7 — Generate PDF

Run:
```bash
python3 <skill_dir>/gen_report.py /tmp/iris_report_data.json
```

The script reads the JSON, generates the PDF, and saves it to `output_path`. Report success and the file path to the user.

### Step 8 — Report to user

```
Relatório gerado: ~/Desktop/SOC_Report_14-17Jul2026.pdf

  Período:   14-17 Jul 2026
  Analistas: analyst1 (524 casos), analyst2 (318 casos)
  Total:     926 fechados, 2 abertos
```
