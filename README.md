# Document AI Pipeline

A production-ready Python CLI that analyzes PDF and text documents using **OpenAI GPT-4o-mini** and produces structured JSON output plus a formatted PDF report.

## Features

- Accepts **PDF** and **plain text** files (`.pdf`, `.txt`, `.md`)
- Extracts four structured fields via GPT-4o-mini:
  - `summary` — concise document overview
  - `category` — document type (Legal, Technical, Financial, etc.)
  - `key_entities` — people, organizations, dates, concepts with descriptions
  - `suggested_next_steps` — concrete actionable recommendations
- Outputs clean **JSON** (to file and stdout)
- Optionally generates a formatted **PDF report** with tables and styling
- Clean logging, error handling, and type hints throughout

## Project Structure

```
document-ai-pipeline/
├── main.py          # CLI entry point (argparse)
├── processor.py     # OpenAI GPT analysis logic + document reading
├── report.py        # PDF report generation (reportlab)
├── config.py        # Settings and configuration
├── requirements.txt # Python dependencies
└── README.md        # This file
```

## Installation

```bash
# 1. Clone / enter the project directory
cd document-ai-pipeline

# 2. Create and activate a virtual environment (recommended)
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your OpenAI API key
# Windows (PowerShell)
$env:OPENAI_API_KEY = "sk-..."
# macOS / Linux
export OPENAI_API_KEY="sk-..."
```

## Usage

### Analyze a PDF and generate a PDF report

```bash
python main.py --input document.pdf --output report.pdf
```

### Analyze a text file and save JSON only

```bash
python main.py --input document.txt --output analysis.json
```

### Analyze a PDF but skip the PDF report (JSON only)

```bash
python main.py --input document.pdf --output result.json --no-pdf
```

### Use a different model

```bash
python main.py --input document.pdf --output report.pdf --model gpt-4o
```

### Enable verbose logging

```bash
python main.py --input document.pdf --output report.pdf --verbose
```

### Pipe JSON output to another tool

```bash
python main.py --input document.pdf --output report.pdf | jq '.category'
```

## Output Format

The JSON output (always written to file and printed to stdout) follows this schema:

```json
{
  "summary": "A 2-4 sentence overview of the document.",
  "category": "Legal",
  "key_entities": [
    {
      "name": "Acme Corporation",
      "type": "Organization",
      "relevance": "Contracting party and primary service provider."
    }
  ],
  "suggested_next_steps": [
    "Review all termination clauses with legal counsel.",
    "Schedule a kick-off meeting with the Acme project team.",
    "Set calendar reminders for milestone delivery dates."
  ]
}
```

When `--output` ends in `.pdf`, the pipeline also generates:
- `<output>.pdf` — formatted PDF report with styled tables
- `<output>.json` — the raw JSON alongside

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | ✅ | Your OpenAI API key |

## Dependencies

| Package | Purpose |
|---|---|
| `openai` | GPT-4o-mini API client |
| `pypdf` | PDF text extraction |
| `reportlab` | PDF report generation |

## Error Handling

The pipeline exits with code `1` on errors and prints a clear message to stderr:

- Missing or invalid `OPENAI_API_KEY`
- File not found or unsupported format
- File exceeds 50 MB size limit
- OpenAI API errors (network, rate limit, invalid response)
- PDF generation failures

All intermediate errors are logged with timestamps to stderr; the JSON result is printed to stdout only on success.

## License

MIT
