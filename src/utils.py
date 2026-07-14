"""
utils.py
--------
Small, reusable helper functions shared by the pipeline steps.

Keeping these in one file (instead of copy-pasting the same code into
every script) is a basic "code quality" practice: if we ever need to fix
how we clean text, we only fix it in ONE place.
"""

import os
import re
import json


def clean_text(raw_text: str) -> str:
    """
    Normalize raw text extracted from a PDF.

    PDF text extraction is messy: it often contains extra spaces,
    repeated blank lines, and stray page-number artifacts. This function
    does simple, safe cleanup so the text we send to the LLM (and store)
    is easier to read and cheaper to process.

    Steps:
    1. Replace multiple spaces/tabs with a single space.
    2. Collapse 3+ blank lines into a maximum of 2.
    3. Strip leading/trailing whitespace from each line.
    4. Remove a handful of common PDF junk characters.
    """
    if not raw_text:
        return ""

    text = raw_text.replace("\x0c", "\n")  # form-feed characters -> newline

    # Strip trailing whitespace from each line, but keep line breaks
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)

    # Collapse multiple spaces/tabs into one space
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse 3 or more consecutive newlines into exactly 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def truncate_for_llm(text: str, max_chars: int = 16000) -> str:
    """
    Some CUAD contracts are very long (tens of thousands of words).
    Sending an extremely long document to the LLM costs more money and
    can be slower. This function keeps the beginning and end of the
    contract (where termination/liability/confidentiality clauses most
    often live) if the document is too long, and drops the middle.

    This is a simple, transparent strategy -- not a "smart" one -- which
    keeps the code easy to explain in an interview.
    """
    if len(text) <= max_chars:
        return text

    head_chars = int(max_chars * 0.6)
    tail_chars = max_chars - head_chars
    head = text[:head_chars]
    tail = text[-tail_chars:]
    return (
        head
        + "\n\n[... middle of contract omitted to stay within length limits ...]\n\n"
        + tail
    )


def ensure_dir(path: str) -> None:
    """Create a directory if it does not already exist."""
    os.makedirs(path, exist_ok=True)


def save_json(data, filepath: str) -> None:
    """Save a Python object as a nicely formatted JSON file."""
    ensure_dir(os.path.dirname(filepath))
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_json(filepath: str):
    """Load a JSON file into a Python object."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def get_contract_id_from_filename(filename: str) -> str:
    """
    Turn a filename like 'Bright_Retail_MSA.pdf' into a clean contract ID
    like 'Bright_Retail_MSA' (just removes the file extension).
    """
    return os.path.splitext(os.path.basename(filename))[0]
