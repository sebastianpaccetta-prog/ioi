"""
transcript_reader.py

This file reads transcript files.

Plain English:
The rest of the backend does not care whether the interview came from:
- a .txt file
- a .docx Word document

This file turns either one into plain text.

Then Claude receives that plain text and extracts the IOI metrics.
"""

from pathlib import Path

from docx import Document


class TranscriptReadError(Exception):
    """
    Raised when the transcript file cannot be read.
    """


def read_docx_text(path: Path) -> str:
    """
    Read text from a Microsoft Word .docx file.

    This reads:
    - normal paragraphs
    - text inside tables

    Important:
    This works well for normal Word docs. If the transcript is inside weird
    text boxes, comments, or images, Word may store that text differently.
    In that case, save the Word doc as a plain .txt file instead.
    """

    document = Document(path)

    chunks: list[str] = []

    # Read normal body paragraphs.
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            chunks.append(text)

    # Read tables too, in case the transcript is formatted as a table.
    for table in document.tables:
        for row in table.rows:
            row_text_parts: list[str] = []

            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_text_parts.append(cell_text)

            if row_text_parts:
                chunks.append(" | ".join(row_text_parts))

    transcript = "\n".join(chunks).strip()

    if not transcript:
        raise TranscriptReadError(
            f"No readable text found in Word doc: {path}. "
            "If the transcript is in a text box or image, export it as .txt first."
        )

    return transcript


def read_txt_text(path: Path) -> str:
    """
    Read a normal .txt transcript file.
    """

    return path.read_text(encoding="utf-8").strip()


def read_transcript_file(file_path: str | Path) -> tuple[str, str]:
    """
    Read a transcript file and return:

    1. transcript text
    2. source name

    Example:
        transcript, source_name = read_transcript_file("data/transcripts/interview1.docx")

    The source name is used for labeling the output.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Transcript file not found: {path}")

    suffix = path.suffix.lower()

    if suffix == ".txt":
        transcript = read_txt_text(path)

    elif suffix == ".docx":
        transcript = read_docx_text(path)

    else:
        raise TranscriptReadError(
            f"Unsupported transcript file type: {suffix}. "
            "Use .txt or .docx."
        )

    if not transcript.strip():
        raise TranscriptReadError(f"Transcript file is empty: {path}")

    return transcript, path.name