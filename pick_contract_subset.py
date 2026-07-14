"""
pick_contract_subset.py
-------------------------
This is a ONE-TIME helper script, run only once after you've downloaded
the full CUAD dataset. It is NOT part of the main 3-step pipeline.

The assignment asks you to use a SUBSET of 50 contracts (CUAD has 510
total). This script randomly picks 50 PDF files from the full CUAD
"full_contract_pdf" folder and copies them into data/contracts/, which
is the folder Step 1 reads from.

HOW TO RUN
-----------
    python pick_contract_subset.py --source "path/to/CUAD_v1/full_contract_pdf" --count 50

(See the README for exactly where to find "full_contract_pdf" after
downloading CUAD.)
"""

import argparse
import os
import random
import shutil


def find_all_pdfs(source_dir: str) -> list:
    """
    CUAD's full_contract_pdf folder has PDFs organized into
    sub-folders by contract category (e.g. "Part_I/License_Agreements/").
    This function walks through ALL sub-folders and collects every PDF
    file it finds, regardless of how deep it is nested.
    """
    pdf_paths = []
    for root, _dirs, files in os.walk(source_dir):
        for filename in files:
            if filename.lower().endswith(".pdf"):
                pdf_paths.append(os.path.join(root, filename))
    return pdf_paths


def main():
    parser = argparse.ArgumentParser(
        description="Randomly select a subset of CUAD contracts to work with."
    )
    parser.add_argument(
        "--source",
        required=True,
        help="Path to the CUAD 'full_contract_pdf' folder you downloaded.",
    )
    parser.add_argument(
        "--destination",
        default="data/contracts",
        help="Where to copy the selected PDFs (default: data/contracts)",
    )
    parser.add_argument(
        "--count", type=int, default=50, help="How many contracts to select (default: 50)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed, so the same 50 contracts are picked every time you run this (default: 42)",
    )
    args = parser.parse_args()

    all_pdfs = find_all_pdfs(args.source)
    if not all_pdfs:
        raise FileNotFoundError(
            f"No PDF files found under '{args.source}'. "
            f"Double check the path points to CUAD's full_contract_pdf folder."
        )

    print(f"Found {len(all_pdfs)} total contract PDFs in the source folder.")

    random.seed(args.seed)  # fixed seed = reproducible selection
    chosen = random.sample(all_pdfs, min(args.count, len(all_pdfs)))

    os.makedirs(args.destination, exist_ok=True)
    for pdf_path in chosen:
        shutil.copy(pdf_path, args.destination)

    print(f"Copied {len(chosen)} randomly-selected contracts to: {args.destination}")
    print("You're ready to run: python src/step1_extract_text.py")


if __name__ == "__main__":
    main()
