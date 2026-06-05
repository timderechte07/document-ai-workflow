#!/usr/bin/env python3
"""Document AI Pipeline — CLI entry point.

Analyzes PDF or text documents using OpenAI GPT-4o-mini and outputs
structured JSON plus an optional formatted PDF report.

Usage:
    python main.py --input document.pdf --output report.pdf
    python main.py --input notes.txt --output analysis.json
    python main.py --input report.pdf --output result.json --no-pdf
"""

import argparse
import json
import logging
import sys
from pathlib import Path

from config import config
from processor import DocumentProcessor
from report import generate_pdf_report


def setup_logging(verbose: bool) -> None:
    """Configure console logging at INFO or DEBUG level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        level=level,
        stream=sys.stderr,
    )
    # Quieten noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="document-ai-pipeline",
        description="Analyze PDF or text documents with GPT-4o-mini and produce structured output.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --input contract.pdf --output report.pdf
  python main.py --input notes.txt --output analysis.json
  python main.py --input doc.pdf --output result.json --no-pdf
  python main.py --input doc.pdf --output report.pdf --verbose
        """,
    )

    parser.add_argument(
        "--input", "-i",
        required=True,
        metavar="FILE",
        help="Path to the input document (PDF, .txt, .md)",
    )
    parser.add_argument(
        "--output", "-o",
        required=True,
        metavar="FILE",
        help="Output path. Use .pdf to generate a PDF report, or .json for JSON only.",
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        default=False,
        help="Save only JSON output, even if --output ends in .pdf",
    )
    parser.add_argument(
        "--model",
        default=config.model,
        help=f"OpenAI model to use (default: {config.model})",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Enable verbose debug logging",
    )

    return parser


def determine_json_output_path(output_path: Path, wants_pdf: bool) -> Path:
    """Return the JSON output path alongside the PDF (or the path itself)."""
    if wants_pdf:
        return output_path.with_suffix(".json")
    return output_path


def run(args: argparse.Namespace) -> int:
    """Execute the full pipeline. Returns exit code."""
    logger = logging.getLogger(__name__)

    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    wants_pdf = output_path.suffix.lower() == ".pdf" and not args.no_pdf

    # Apply CLI model override
    config.model = args.model

    # Validate API key
    try:
        config.validate()
    except ValueError as exc:
        logger.error("%s", exc)
        return 1

    # ── Step 1: Read document ────────────────────────────────────────────────
    processor = DocumentProcessor(config)

    logger.info("Reading document: %s", input_path.name)
    try:
        content = processor.read_document(input_path)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1
    except (ValueError, ImportError) as exc:
        logger.error("Document read failed: %s", exc)
        return 1

    # ── Step 2: Analyze with GPT ─────────────────────────────────────────────
    try:
        analysis = processor.analyze(content)
    except ValueError as exc:
        logger.error("Analysis failed: %s", exc)
        return 1
    except Exception as exc:  # openai errors, network errors, etc.
        logger.error("OpenAI API error: %s", exc)
        return 1

    # ── Step 3: Save JSON output ─────────────────────────────────────────────
    json_path = determine_json_output_path(output_path, wants_pdf)
    json_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(
        json.dumps(analysis, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info("JSON saved: %s", json_path)

    # Print clean JSON to stdout so callers can pipe it
    print(json.dumps(analysis, indent=2, ensure_ascii=False))

    # ── Step 4: Generate PDF report (optional) ───────────────────────────────
    if wants_pdf:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            generate_pdf_report(analysis, output_path, source_filename=input_path.name)
        except ImportError as exc:
            logger.error("PDF generation skipped — %s", exc)
        except Exception as exc:
            logger.error("PDF generation failed: %s", exc)
            return 1

    logger.info("Pipeline complete.")
    return 0


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    setup_logging(args.verbose)
    sys.exit(run(args))


if __name__ == "__main__":
    main()
