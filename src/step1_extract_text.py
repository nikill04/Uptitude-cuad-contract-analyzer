"""
step1_extract_text.py
----------------------
PURPOSE (Task 1 in the assignment: "Data Loading & Preprocessing")

This script:
1. Looks inside a folder of contract PDFs (data/contracts/ by default).
2. Opens each PDF and pulls out its raw text using the `pdfplumber` library.
3. Cleans/normalizes that text (see utils.clean_text).
4. Saves everything into ONE json file: data/processed/contract_texts.json

That json file is what Step 2 (LLM extraction & summarization) will read,
so Step 1 and Step 2 are cleanly separated -- you could re-run Step 2 many
times (e.g. to try different prompts) without re-reading every PDF again.

HOW TO RUN THIS FILE
---------------------
From the project's root folder, run:

    python src/step1_extract_text.py

Optional: point it at a different folder of PDFs, e.g. the sample ones:

    python src/step1_extract_text.py --input_dir data/sample_contracts
"""

import argparse
import os
import sys

import pdfplumber

# This lets us import utils.py even though this script lives in src/
sys.path.append(os.path.dirname(__file__))
from utils import clean_text, save_json, get_contract_id_from_filename


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Open a single PDF file and return all of its text as one string.

    pdfplumber reads a PDF page by page. We loop through every page,
    pull out that page's text, and join everything together.
    """
    page_texts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            # extract_text() can return None for a blank/scanned page,
            # so we fall back to an empty string in that case.
            text = page.extract_text() or ""
            page_texts.append(text)
    return "\n".join(page_texts)


def load_and_preprocess_contracts(input_dir: str) -> list:
    """
    Loop through every PDF in `input_dir`, extract + clean its text,
    and return a list of dictionaries, one per contract:

        {
          "contract_id": "Bright_Retail_MSA",
          "source_file": "Bright_Retail_MSA.pdf",
          "text": "MASTER SERVICES AGREEMENT ...",
          "num_characters": 4213
        }
    """
    if not os.path.isdir(input_dir):
        raise FileNotFoundError(
            f"Could not find the folder '{input_dir}'. "
            f"Did you download the CUAD contracts and put them there? "
            f"See the README for instructions."
        )

    pdf_filenames = sorted(
        f for f in os.listdir(input_dir) if f.lower().endswith(".pdf")
    )

    if not pdf_filenames:
        raise FileNotFoundError(
            f"No PDF files found inside '{input_dir}'. "
            f"See the README for how to get the CUAD dataset, "
            f"or run make_sample_pdfs.py to generate test contracts."
        )

    contracts = []
    for filename in pdf_filenames:
        pdf_path = os.path.join(input_dir, filename)
        print(f"Reading: {filename}")

        raw_text = extract_text_from_pdf(pdf_path)
        cleaned_text = clean_text(raw_text)

        if len(cleaned_text) < 50:
            # This usually means the PDF is a scanned image with no
            # selectable text (pdfplumber can't OCR scanned images).
            print(
                f"  WARNING: almost no text could be extracted from "
                f"{filename}. It might be a scanned/image-only PDF."
            )

        contracts.append(
            {
                "contract_id": get_contract_id_from_filename(filename),
                "source_file": filename,
                "text": cleaned_text,
                "num_characters": len(cleaned_text),
            }
        )

    return contracts


def main():
    parser = argparse.ArgumentParser(description="Step 1: Load and preprocess contract PDFs.")
    parser.add_argument(
        "--input_dir",
        default="data/contracts",
        help="Folder containing the contract PDF files (default: data/contracts)",
    )
    parser.add_argument(
        "--output_file",
        default="data/processed/contract_texts.json",
        help="Where to save the cleaned text (default: data/processed/contract_texts.json)",
    )
    args = parser.parse_args()

    contracts = load_and_preprocess_contracts(args.input_dir)
    save_json(contracts, args.output_file)

    print(f"\nDone. Processed {len(contracts)} contract(s).")
    print(f"Saved cleaned text to: {args.output_file}")


if __name__ == "__main__":
    main()
