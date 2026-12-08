# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "legacy-doc==0.2.1",
#     "mammoth==1.13.1",
#     "pypdf==7.3.0",
# ]
# ///
"""Extract document text locally and return the path to a UTF-8 text file."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import legacy_doc
import mammoth
from pypdf import PdfReader


def recognize_pdf_pages(source: Path, pages: list[int], language: str | None) -> dict[str, str]:
    helper = Path(__file__).with_name("ocr_pdf_pages.ps1")
    script = helper.read_text(encoding="utf-8")
    environment = os.environ | {
        "HUMANIZER9000_OCR_PDF": str(source),
        "HUMANIZER9000_OCR_PAGES": ",".join(map(str, pages)),
        "HUMANIZER9000_OCR_LANGUAGE": language or "",
    }
    process = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env=environment,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if process.returncode:
        raise RuntimeError(process.stderr.strip() or "Windows OCR failed.")
    return json.loads(process.stdout)


def read_pdf(source: Path, ocr_language: str | None) -> tuple[str, list[str]]:
    reader = PdfReader(source)
    if reader.is_encrypted:
        raise ValueError("The PDF is encrypted. Provide an unlocked copy.")
    pages = [page.extract_text().strip() for page in reader.pages]
    empty_pages = [number for number, text in enumerate(pages, 1) if not text]
    warnings = []

    if empty_pages and sys.platform == "win32":
        try:
            recognized = recognize_pdf_pages(source, empty_pages, ocr_language)
        except (OSError, RuntimeError, ValueError) as error:
            warnings.append(f"Windows OCR failed: {error}")
        else:
            for number in empty_pages:
                pages[number - 1] = recognized.get(str(number), "").strip()
            recognized_pages = [str(number) for number in empty_pages if pages[number - 1]]
            if recognized_pages:
                warnings.append(f"Text on pages {', '.join(recognized_pages)} was recognized by OCR.")

    missing_pages = [str(number) for number in empty_pages if not pages[number - 1]]
    if missing_pages:
        warnings.append(f"No text extracted from PDF pages {', '.join(missing_pages)}.")
    return "\n\n".join(text for text in pages if text), warnings


def read_word(source: Path, suffix: str) -> tuple[str, list[str]]:
    if suffix == ".doc":
        result = legacy_doc.extract_text(source.read_bytes())
        return result.text, list(result.warnings)
    with source.open("rb") as document:
        result = mammoth.extract_raw_text(document)
    return result.value, [message.message for message in result.messages]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local PDF, DOC, or DOCX file")
    parser.add_argument("--ocr-language", help="Installed Windows OCR language tag")
    args = parser.parse_args()
    suffix = args.source.suffix.lower()
    if suffix not in {".pdf", ".doc", ".docx"}:
        parser.error("Choose a PDF, DOC, or DOCX file.")

    try:
        source = args.source.resolve(strict=True)
        if not source.is_file():
            raise ValueError("The source path must point to a file.")
        if suffix == ".pdf":
            text, warnings = read_pdf(source, args.ocr_language)
        else:
            text, warnings = read_word(source, suffix)
        if not text.strip():
            raise ValueError(" ".join(["No readable text found.", *warnings]))
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            prefix="humanizer9000-", suffix=".txt", delete=False,
        ) as output:
            output.write(text.rstrip() + "\n")
    except Exception as error:
        print(f"Extraction failed for {args.source.name}: {error}", file=sys.stderr)
        return 1

    print(json.dumps({"path": output.name, "warnings": warnings}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
