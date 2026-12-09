# /// script
# requires-python = ">=3.11"
# dependencies = ["python-docx==1.2.0"]
# ///
"""Export edited text or an assembled Word document as DOCX or binary DOC."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

DOC_SIGNATURE = bytes.fromhex("D0 CF 11 E0 A1 B1 1A E1")


def prepare_docx(source: Path, destination: Path, *, for_doc: bool) -> None:
    try:
        from docx import Document
        from docx.oxml.ns import qn
        from docx.shared import Mm, Pt
    except ModuleNotFoundError as error:
        raise RuntimeError("Нужен python-docx. Запустите скрипт через uv run --script.") from error

    if source.suffix.lower() == ".docx":
        document = Document(source)
        blocks = [element for element in document.element.body if element.tag != qn("w:sectPr")]
        if for_doc and blocks and blocks[-1].tag == qn("w:tbl"):
            # The Word 97 filter needs a paragraph after a trailing table.
            spacing = document.add_paragraph().paragraph_format
            spacing.space_before = Pt(0)
            spacing.space_after = Pt(0)
            spacing.line_spacing = Pt(1)
            document.save(destination)
        else:
            shutil.copyfile(source, destination)
        return

    text = source.read_text(encoding="utf-8-sig")
    if not text.strip():
        raise ValueError("В исходном файле нет текста.")
    document = Document()
    document.sections[0].page_width = Mm(210)
    document.sections[0].page_height = Mm(297)
    document.core_properties.comments = ""
    for line in text.removesuffix("\n").split("\n"):
        document.add_paragraph(line)
    document.save(destination)


def find_soffice(explicit: Path | None) -> Path:
    if explicit is not None:
        candidate = explicit.expanduser().resolve()
        if not candidate.is_file():
            raise FileNotFoundError(f"LibreOffice не найден по указанному пути {candidate}")
        return candidate

    if os.name == "nt":
        names = ("soffice.com", "soffice.exe")
        directories = [
            Path(os.environ[var]) / "LibreOffice" / "program"
            for var in ("ProgramFiles", "ProgramFiles(x86)")
            if os.environ.get(var)
        ]
    else:
        names = ("soffice", "libreoffice")
        directories = [Path("/Applications/LibreOffice.app/Contents/MacOS")]
    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found).resolve()
    for directory in directories:
        for name in names:
            candidate = directory / name
            if candidate.is_file():
                return candidate.resolve()
    raise FileNotFoundError("Для экспорта в .doc нужен LibreOffice. Укажите его путь через --soffice.")


def convert_to_doc(source: Path, soffice: Path) -> Path:
    work = source.parent
    try:
        # LibreOffice helpers can briefly keep writing to their profile after the CLI exits.
        with TemporaryDirectory(prefix="humanizer-office-", ignore_cleanup_errors=True) as profile:
            profile_uri = Path(profile).as_uri()
            result = subprocess.run(
                [
                    str(soffice), f"-env:UserInstallation={profile_uri}", "--headless",
                    "--convert-to", "doc:MS Word 97", "--outdir", str(work), str(source),
                ],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("LibreOffice не завершил экспорт за 180 секунд.") from error

    output = source.with_suffix(".doc")
    if result.returncode or not output.is_file():
        diagnostics = [line.strip() for line in (result.stderr or result.stdout).splitlines() if line.strip()]
        detail = " ".join(diagnostics[-2:])[-500:]
        raise RuntimeError(f"LibreOffice не создал .doc (код {result.returncode}). {detail}".rstrip())
    with output.open("rb") as file:
        if file.read(len(DOC_SIGNATURE)) != DOC_SIGNATURE:
            raise ValueError("LibreOffice вернул файл с неверной сигнатурой Word 97–2003.")
    return output


def publish(source: Path, destination: Path) -> Path:
    # Windows rename and POSIX hard links both reject an existing destination.
    candidate = destination
    sequence = 2
    while True:
        try:
            if os.name == "nt":
                source.rename(candidate)
            else:
                os.link(source, candidate)
            return candidate
        except FileExistsError:
            candidate = destination.with_stem(f"{destination.stem}-{sequence}")
            sequence += 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Сохраняет редакцию в .docx или Word 97–2003 (.doc).")
    parser.add_argument("source", type=Path, help="Текст UTF-8 (.txt) или готовый документ .docx")
    parser.add_argument("output", type=Path, help="Путь результата с расширением .docx или .doc")
    parser.add_argument("--soffice", type=Path, help="Путь к LibreOffice для экспорта в .doc")
    args = parser.parse_args()
    source = args.source
    output = args.output
    if source.suffix.lower() not in {".txt", ".docx"}:
        parser.error("исходник должен иметь расширение .txt или .docx")
    suffix = output.suffix.lower()
    if suffix not in {".docx", ".doc"}:
        parser.error("результат должен иметь расширение .docx или .doc")

    try:
        source = source.expanduser().resolve(strict=True)
        output = output.expanduser()
        soffice = find_soffice(args.soffice) if suffix == ".doc" else None
        output.parent.mkdir(parents=True, exist_ok=True)
        output = output.parent.resolve() / output.name
        with TemporaryDirectory(prefix=".word-export-", dir=output.parent) as temp:
            prepared = Path(temp) / "document.docx"
            prepare_docx(source, prepared, for_doc=soffice is not None)
            if soffice is not None:
                prepared = convert_to_doc(prepared, soffice)
            output = publish(prepared, output)
    except Exception as error:
        print(f"Ошибка экспорта {source.name}: {error}", file=sys.stderr)
        return 1

    print(json.dumps({"path": str(output), "format": suffix[1:]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
