"""OpenAI GPT-based document analysis logic."""

import json
import logging
from pathlib import Path

from openai import OpenAI

from config import Config

logger = logging.getLogger(__name__)

ANALYSIS_PROMPT = """You are an expert document analyst. Analyze the provided document content and extract structured information.

Return ONLY valid JSON with this exact schema:
{
  "summary": "A concise 2-4 sentence summary of the document's main content and purpose",
  "category": "The document category (e.g., Legal, Technical, Financial, Medical, Academic, Business, Personal, News, Other)",
  "key_entities": [
    {
      "name": "Entity name",
      "type": "Entity type (Person, Organization, Location, Date, Product, Technology, Concept, etc.)",
      "relevance": "Brief description of the entity's role or significance in the document"
    }
  ],
  "suggested_next_steps": [
    "Specific actionable next step 1",
    "Specific actionable next step 2",
    "Specific actionable next step 3"
  ]
}

Requirements:
- summary: Accurate, concise, covers the main topic
- category: Single most appropriate category
- key_entities: 3-8 most important entities; omit trivial ones
- suggested_next_steps: 3-5 concrete, actionable items relevant to this specific document

Document content:
"""


class DocumentProcessor:
    """Handles document reading and AI-powered analysis via OpenAI GPT."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.client = OpenAI(api_key=config.openai_api_key)

    def read_document(self, file_path: Path) -> str:
        """Read document content from a PDF or text file.

        Args:
            file_path: Path to the input document.

        Returns:
            Extracted text content.

        Raises:
            ValueError: If the file type is unsupported or file is too large.
            FileNotFoundError: If the file does not exist.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")

        suffix = file_path.suffix.lower()
        if suffix not in self.config.supported_extensions:
            raise ValueError(
                f"Unsupported file type '{suffix}'. "
                f"Supported types: {', '.join(self.config.supported_extensions)}"
            )

        size_mb = file_path.stat().st_size / (1024 * 1024)
        if size_mb > self.config.max_file_size_mb:
            raise ValueError(
                f"File size {size_mb:.1f} MB exceeds the {self.config.max_file_size_mb} MB limit."
            )

        if suffix == ".pdf":
            return self._read_pdf(file_path)
        return self._read_text(file_path)

    def _read_pdf(self, file_path: Path) -> str:
        """Extract text from a PDF file using pypdf."""
        try:
            import pypdf  # type: ignore
        except ImportError:
            raise ImportError(
                "pypdf is required for PDF processing. Install it with: pip install pypdf"
            )

        logger.info("Extracting text from PDF: %s", file_path.name)
        text_parts: list[str] = []

        with open(file_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            total_pages = len(reader.pages)
            logger.info("PDF has %d page(s)", total_pages)

            for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)
                logger.debug("Processed page %d/%d", page_num, total_pages)

        content = "\n\n".join(text_parts)
        if not content.strip():
            raise ValueError("No readable text could be extracted from the PDF.")

        logger.info("Extracted %d characters from PDF", len(content))
        return content

    def _read_text(self, file_path: Path) -> str:
        """Read a plain text file with automatic encoding detection."""
        logger.info("Reading text file: %s", file_path.name)
        for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
            try:
                content = file_path.read_text(encoding=encoding)
                logger.info("Read %d characters (encoding: %s)", len(content), encoding)
                return content
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Unable to decode '{file_path.name}' with any supported encoding.")

    def analyze(self, content: str) -> dict:
        """Send document content to GPT-4o-mini for structured analysis.

        Args:
            content: The document text to analyze.

        Returns:
            Parsed JSON dict with summary, category, key_entities, and suggested_next_steps.

        Raises:
            ValueError: If the API response cannot be parsed as valid JSON.
            openai.OpenAIError: On API communication failures.
        """
        # Truncate very long documents to stay within token limits
        max_chars = 12_000
        if len(content) > max_chars:
            logger.warning(
                "Document truncated from %d to %d characters to fit token limits.",
                len(content),
                max_chars,
            )
            content = content[:max_chars] + "\n\n[Document truncated for analysis]"

        logger.info("Sending document to %s for analysis...", self.config.model)

        response = self.client.chat.completions.create(
            model=self.config.model,
            messages=[
                {
                    "role": "user",
                    "content": ANALYSIS_PROMPT + content,
                }
            ],
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            response_format={"type": "json_object"},
        )

        raw_output = response.choices[0].message.content or ""
        logger.debug("Raw API response: %s", raw_output[:500])

        try:
            result = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"GPT returned invalid JSON. Raw response:\n{raw_output}"
            ) from exc

        # Validate required keys
        required_keys = {"summary", "category", "key_entities", "suggested_next_steps"}
        missing = required_keys - set(result.keys())
        if missing:
            raise ValueError(f"GPT response is missing required fields: {missing}")

        tokens_used = response.usage.total_tokens if response.usage else "unknown"
        logger.info("Analysis complete. Tokens used: %s", tokens_used)

        return result
