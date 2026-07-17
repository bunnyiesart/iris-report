# iris-report

A Claude Code skill that generates SOC shift report PDFs from [DFIR-IRIS](https://dfir-iris.org/) case data.

The skill collects case data via MCP, calculates resolution statistics, and produces a multi-page PDF covering volume, disposition, analyst performance, and open cases — for any IRIS instance.

## Dependencies

| Dependency | Purpose |
|---|---|
| [bunnyiesart/mcp-iris](https://github.com/bunnyiesart/mcp-iris) | Read-only MCP server for DFIR-IRIS — provides the `list_cases`, `get_reference_data`, and other tools the skill uses to collect data |
| [fpdf2](https://github.com/py-fpdf/fpdf2) | PDF generation (`pip install fpdf2`) |

**mcp-iris must be configured and running before using this skill.** See its README for setup instructions.

## Installation

```bash
# 1. Clone this repo
git clone https://github.com/bunnyiesart/iris-report
cd iris-report

# 2. Install Python dependency
pip install fpdf2

# 3. Copy and edit config
cp config.example.json config.json
# Edit config.json: set org_name, output_dir, colors

# 4. Register the skill in Claude Code
# Add to your .claude/settings.json or run from the iris-report directory
```

## Usage

In a Claude Code session with mcp-iris configured:

```
/report
```

Claude will ask:
1. **Period** — e.g. "14-17 Jul", "last week", "yesterday"
2. **Analysts** — comma-separated logins or names

Then it collects the data from IRIS, calculates stats, and generates the PDF.

## Configuration

Copy `config.example.json` to `config.json` and edit:

```json
{
  "org_name": "My SOC",
  "output_dir": "~/Desktop",
  "palette": {
    "primary":    [171, 0, 40],
    "background": [13, 13, 13]
  },
  "analyst_colors": {
    "analyst.login": [60, 180, 100]
  }
}
```

| Field | Description |
|---|---|
| `org_name` | Displayed in report header and footer |
| `output_dir` | Where the PDF is saved (default: `~/Desktop`) |
| `palette.primary` | Accent color (RGB) — used for bars, borders, highlights |
| `palette.background` | Header/cover background (RGB) |
| `analyst_colors` | Map login → RGB color for the analyst chip |

## Report structure

| Page | Content |
|---|---|
| Cover | Total cases, per-day breakdown, open case count |
| Overview | Volume bars, team workload, disposition chart, coverage table, open cases list |
| Per analyst | Stat cards (total / median / mode / mean resolution), hourly bar chart, per-day breakdown |

## How resolution time is calculated

`resolution = modification_date − initial_date`

> `open_date` in IRIS is always set to midnight UTC (artificial). The skill always uses `initial_date` for period filtering and resolution time — never `open_date`.

**Mode** is reported as the most common 5-minute bucket across all closed cases for that analyst.

## gen_report.py

The PDF generator is standalone and accepts a JSON file:

```bash
python3 gen_report.py /path/to/data.json
```

See `SKILL.md` for the expected JSON schema. You can use `gen_report.py` independently to re-render a report from saved data without re-querying IRIS.

## License

MIT
