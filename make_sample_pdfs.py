"""
make_sample_pdfs.py
--------------------
This is a ONE-TIME helper script. It is NOT part of the main pipeline.

It creates a few small, fake "contract" PDF files inside data/sample_contracts/
so you can test that the whole pipeline (Step 1 -> Step 2 -> Step 3) works
correctly BEFORE you download the real 50-contract CUAD dataset.

Why this is useful:
- The real CUAD contracts are long, and downloading + picking 50 of them
  takes a few extra minutes.
- This script lets you run the entire project in under a minute, using
  short made-up contracts, just to prove everything works end-to-end.

You do NOT need to submit these fake PDFs. They are only for local testing.
"""

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import os

# Three short, made-up contracts. Each one has a termination clause,
# a confidentiality clause, and a liability clause, written in plain
# legal-sounding English -- similar in spirit to CUAD contracts, but tiny.
SAMPLE_CONTRACTS = {
    "sample_contract_01.pdf": """
MASTER SERVICES AGREEMENT

This Master Services Agreement ("Agreement") is entered into between
Northwind Consulting LLC ("Provider") and Bright Retail Inc. ("Client").

1. TERM AND TERMINATION
This Agreement shall commence on the Effective Date and continue for a
period of twelve (12) months. Either party may terminate this Agreement
for convenience upon thirty (30) days prior written notice to the other
party. Either party may terminate immediately upon a material breach
that is not cured within fifteen (15) days of written notice.

2. CONFIDENTIALITY
Each party agrees to keep confidential all non-public business, technical,
and financial information disclosed by the other party during the term of
this Agreement, and for a period of three (3) years thereafter. Neither
party shall disclose such information to any third party without the
prior written consent of the disclosing party.

3. LIMITATION OF LIABILITY
Neither party shall be liable to the other for any indirect, incidental,
special, or consequential damages arising out of this Agreement. Each
party's total aggregate liability shall not exceed the total fees paid
under this Agreement in the twelve (12) months preceding the claim.

4. GOVERNING LAW
This Agreement shall be governed by the laws of the State of Delaware.
""",
    "sample_contract_02.pdf": """
SOFTWARE LICENSE AND SUPPORT AGREEMENT

This Agreement is made between Helios Software Corp. ("Licensor") and
Meridian Manufacturing Co. ("Licensee").

1. TERMINATION
This Agreement may be terminated by Licensor immediately if Licensee
fails to pay any invoice within sixty (60) days of its due date. Licensee
may terminate this Agreement for any reason with ninety (90) days advance
written notice. Upon termination, Licensee shall immediately cease all
use of the licensed software.

2. CONFIDENTIAL INFORMATION
"Confidential Information" means any proprietary source code, business
plans, or customer data disclosed by either party. The receiving party
shall use the same degree of care to protect the disclosing party's
Confidential Information as it uses for its own information of similar
importance, but in no event less than reasonable care.

3. LIABILITY AND INDEMNIFICATION
Licensor's total liability arising out of this Agreement shall not
exceed the amount paid by Licensee in the preceding six (6) months.
Licensee agrees to indemnify Licensor against any claims arising from
Licensee's misuse of the software.
""",
    "sample_contract_03.pdf": """
NON-DISCLOSURE AND COLLABORATION AGREEMENT

This Agreement is entered into by Quantum Labs Inc. and Vertex Robotics
Ltd. for the purpose of exploring a potential joint research project.

1. TERM
This Agreement is effective for eighteen (18) months from the date of
signature and may be terminated by either party at any time by giving
sixty (60) days' written notice to the other party.

2. NON-DISCLOSURE
Both parties agree not to disclose, publish, or otherwise reveal any
proprietary research data, prototypes, or trade secrets shared under
this Agreement to any third party without prior written approval. This
obligation survives termination of the Agreement for a period of five
(5) years.

3. LIMITATION OF LIABILITY
In no event shall either party be liable for lost profits or punitive
damages. Total liability under this Agreement is capped at $50,000.
""",
}


def main():
    output_dir = os.path.join("data", "sample_contracts")
    os.makedirs(output_dir, exist_ok=True)

    for filename, text in SAMPLE_CONTRACTS.items():
        filepath = os.path.join(output_dir, filename)
        c = canvas.Canvas(filepath, pagesize=letter)
        width, height = letter

        # Very simple text-wrapping so the fake contract looks like a real
        # PDF with multiple lines, instead of one giant unreadable line.
        x_margin = 50
        y = height - 50
        line_height = 14

        for paragraph in text.strip().split("\n"):
            words = paragraph.split(" ")
            line = ""
            for word in words:
                test_line = (line + " " + word).strip()
                # Roughly wrap at ~90 characters per line
                if len(test_line) > 90:
                    c.drawString(x_margin, y, line)
                    y -= line_height
                    line = word
                    if y < 50:  # start a new page if we run out of room
                        c.showPage()
                        y = height - 50
                else:
                    line = test_line
            c.drawString(x_margin, y, line)
            y -= line_height
            if y < 50:
                c.showPage()
                y = height - 50

        c.save()
        print(f"Created {filepath}")


if __name__ == "__main__":
    main()
