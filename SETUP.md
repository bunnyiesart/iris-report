# SETUP — iris-report

This document teaches an AI assistant (Claude Code) how to install, configure, and verify the iris-report skill end-to-end.

---

## Prerequisites

Before starting, confirm the following are already in place. If any are missing, set them up first.

### 1. mcp-iris running

The skill reads all case data through the `mcp-iris` MCP server.

Check if it is configured:
```bash
cat ~/.config/mcp-iris/.env 2>/dev/null || cat ~/.mcp.json 2>/dev/null | grep iris
```

If not configured, follow the setup guide at [bunnyiesart/mcp-iris](https://github.com/bunnyiesart/mcp-iris) before continuing.

### 2. Python + fpdf2

```bash
python3 --version          # requires 3.9+
pip show fpdf2 2>/dev/null || pip install fpdf2
```

---

## Installation

### Step 1 — Clone the repo

Choose where to install the skill. A good location is `~/.claude/skills/`:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/bunnyiesart/iris-report ~/.claude/skills/iris-report
```

### Step 2 — Register the skill in Claude Code

Add an entry to the user skill settings. The skill file must be registered so Claude Code can find it when the user types `/report`.

Check the current skills config:
```bash
cat ~/.claude/settings.json 2>/dev/null | python3 -m json.tool | grep -A5 skills
```

If a `settings.json` exists, add the skill entry. If it doesn't, create it:
```bash
# Read existing settings first, then merge the new skill entry.
# The skill path must point to the SKILL.md file.
SKILL_PATH="$HOME/.claude/skills/iris-report/SKILL.md"
```

The skill entry in `settings.json` should look like:
```json
{
  "skills": [
    {
      "name": "report",
      "path": "~/.claude/skills/iris-report/SKILL.md"
    }
  ]
}
```

Use `jq` or Python to merge this into the existing settings without overwriting other entries.

### Step 3 — Create config.json

Copy the example and edit it for the organization:

```bash
cp ~/.claude/skills/iris-report/config.example.json \
   ~/.claude/skills/iris-report/config.json
```

Edit `config.json`:

```json
{
  "org_name": "Your SOC Name",
  "output_dir": "~/Desktop",
  "palette": {
    "primary":    [171, 0, 40],
    "background": [13, 13, 13]
  },
  "analyst_colors": {
    "alice.smith": [60, 180, 100],
    "bob.jones":   [60, 120, 200]
  }
}
```

| Field | Description |
|---|---|
| `org_name` | Shown in the report header on every page |
| `output_dir` | Where the PDF is saved (default `~/Desktop`) |
| `palette.primary` | Accent color — bars, borders, highlights |
| `palette.background` | Cover block background |
| `analyst_colors` | Map `login → [R,G,B]` for each analyst's color chip |

---

## Verification

### Test PDF generation with example data

Run this to confirm the generator works before the first real report:

```bash
python3 ~/.claude/skills/iris-report/gen_report.py \
        ~/.claude/skills/iris-report/example_data.json
```

Expected output:
```
Salvo: ~/Desktop/SOC_Report_14-17Jul2026.pdf
```

Open the PDF and confirm it has: a summary page + one page per analyst (Alice Smith, Bob Jones, Carol Tan).

### Test skill invocation

In a Claude Code session with mcp-iris active, type:

```
/report
```

Claude should respond by asking the period and the analysts. If the skill is not found, check that the `settings.json` entry is correct and restart Claude Code.

---

## How the skill generates reports automatically

When invoked, the skill follows this sequence without manual intervention:

```
1. Ask period   →  user replies: "ontem", "14-17 Jul", "semana passada"
2. Ask analysts →  user replies: "alice, bob" or "todos"
3. Resolve analyst logins → owner_ids via mcp-iris get_reference_data
4. Paginate mcp-iris list_cases for each analyst until has_more=False
5. Filter cases by initial_date (not open_date) to the exact period
6. Calculate stats: median/mode/mean (modification_date − initial_date)
7. Build SLA buckets: <15 min / 15-30 min / >30 min
8. Assemble JSON → /tmp/iris_report_<period>.json
9. Run gen_report.py → saves PDF to output_dir
10. Report file path + summary to user
```

The only inputs required from the user are the period and the analyst list (steps 1-2). Everything else is automatic.

---

## Troubleshooting

### "Skill not found" when typing /report
- Confirm `settings.json` has the skill entry with the correct path
- Confirm the path exists: `ls ~/.claude/skills/iris-report/SKILL.md`
- Restart Claude Code after editing `settings.json`

### 403 on IRIS API calls
- mcp-iris requires direct network access to the IRIS host
- If using a VPN, disconnect it and try again (VPN may block the IRIS endpoint)

### PDF not opening / corrupt file
- Confirm fpdf2 is installed: `pip show fpdf2`
- Check the output path in `config.json` has write permissions
- Run `gen_report.py example_data.json` manually and check for Python errors

### open_date vs initial_date confusion
- `open_date` in IRIS is always midnight UTC (artificial) — never use it for time math
- Always use `initial_date` for period filtering and `modification_date − initial_date` for resolution time
- The skill enforces this, but if extending the code keep this rule

---

## File reference

```
iris-report/
├── SKILL.md           ← skill instructions (Claude Code reads this)
├── SETUP.md           ← this file
├── gen_report.py      ← PDF generator (run directly or via skill)
├── example_data.json  ← sanitized example for testing
├── config.example.json← config template
├── config.json        ← your config (gitignored, create from example)
├── requirements.txt   ← fpdf2
└── .gitignore         ← blocks config.json, *.pdf, real data files
```
