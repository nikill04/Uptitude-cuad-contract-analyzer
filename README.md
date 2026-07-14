# CUAD Contract Analyzer

An LLM-powered pipeline that reads legal contracts (PDFs) and automatically:

1. Extracts three key clauses: **termination**, **confidentiality**, and **liability**
2. Writes a **100-150 word summary** of each contract (purpose, obligations, risks)
3. Lets you **search across all clauses in plain English** (bonus: semantic search)

Built for the CUAD (Contract Understanding Atticus Dataset) take-home assignment.

---

## Who this README is for

This project is written so that **you don't need to already know Python**
to run it. Every command below is copy-pasteable. If something breaks,
the error messages in this project are written to tell you exactly what
to do next.

---

## How the pipeline works (flow diagram)

```mermaid
flowchart TD
    A[data/contracts/ *.pdf] --> B[Step 1: step1_extract_text.py]
    B -->|extracts + cleans text| C[data/processed/contract_texts.json]
    C --> D[Step 2: step2_analyze_contracts.py]
    D -->|sends each contract to Groq| E[Groq API]
    E -->|termination / confidentiality / liability / summary| D
    D --> F[output/results.csv]
    D --> G[output/results.json]
    G --> H[Step 3 - bonus: step3_semantic_search.py]
    H -->|TF-IDF + cosine similarity| I[Search results for your question]
```

**In plain English:**
- **Step 1** opens every PDF, pulls out the raw text, and cleans it up.
- **Step 2** sends each contract's text to Groq with instructions to
  find 3 clause types and write a summary, and saves everything to a
  CSV and a JSON file.
- **Step 3 (bonus)** builds a small search index over every extracted
  clause so you can ask questions like *"which contracts allow
  termination with short notice?"* and get the closest-matching clauses.

---

## Project structure

```
cuad-contract-analyzer/
├── README.md                    <- you are here
├── requirements.txt              <- Python packages needed
├── .env.example                  <- template for your API key
├── make_sample_pdfs.py           <- generates 3 fake contracts for a quick test run
├── pick_contract_subset.py       <- randomly picks 50 real contracts from CUAD
├── src/
│   ├── step1_extract_text.py     <- Task 1: load + clean PDFs
│   ├── step2_analyze_contracts.py<- Task 2: clause extraction + summary
│   ├── step3_semantic_search.py  <- Bonus: semantic search
│   ├── compare_prompting.py      <- Bonus: zero-shot vs few-shot comparison
│   ├── prompts.py                <- all LLM prompt text lives here
│   ├── llm_client.py             <- the only file that talks to the Groq API
│   └── utils.py                  <- shared helper functions
├── data/
│   ├── sample_contracts/         <- 3 tiny fake contracts (for instant testing)
│   ├── contracts/                <- put your 50 real CUAD PDFs here
│   └── processed/                <- Step 1's output goes here (auto-created)
├── output/                       <- Step 2's results go here (auto-created)
└── example_output/               <- a pre-generated example so you can see
                                      the expected format without running anything
```

---

## Setup (one-time)

### 1. Install Python packages

```bash
pip install -r requirements.txt
```

### 2. Get a Groq API key

Go to https://console.groq.com/keys, sign up/log in, and create an API
key.

Then, in the project folder:

```bash
cp .env.example .env
```

Open the new `.env` file in any text editor and replace
`your-api-key-here` with your real key. Save the file. (This file is
already excluded from Git via `.gitignore`, so your key won't
accidentally get uploaded to GitHub.)

---

## Do you need to download the dataset yourself? YES.

CUAD's license (CC BY 4.0) is fine to use, but the dataset is a few
hundred MB, and it's cleanest for this project's PDF-extraction code to
run against contracts you download fresh yourself, so you get the exact
official files. Here's exactly how:

### Step-by-step: downloading CUAD

1. Go to **https://www.atticusprojectai.org/cuad**
2. Find the **"Download CUAD v1"** button/link and click it. This
   downloads a ZIP file (roughly 190 MB).
3. Unzip it. Inside, you'll find a folder structure that includes:
   - `full_contract_pdf/` — the original PDF of every contract, organized into sub-folders by contract type
   - `full_contract_txt/` — plain text versions (not used by this project, since the assignment asks us to extract text from the PDFs ourselves)
   - `master_clauses.csv` — the official human-labeled answers (not needed to run this pipeline, but interesting to compare against)

   > If that link is ever down, the same dataset is also mirrored on
   > Hugging Face (`theatticusproject/cuad-qa`) and Kaggle — search
   > "Contract Understanding Atticus Dataset" and look for a dataset
   > with a `full_contract_pdf` folder.

4. Now pick a random 50-contract subset and copy it into this project,
   using the helper script included here:

   ```bash
   python pick_contract_subset.py --source "/path/to/CUAD_v1/full_contract_pdf" --count 50
   ```

   Replace `/path/to/CUAD_v1/full_contract_pdf` with wherever you
   unzipped it. This copies 50 randomly-chosen PDFs into
   `data/contracts/`, which is the folder the pipeline reads from.

That's it — you don't need to do anything else manually with the
dataset. Everything past this point is automated.

---

## Running the pipeline

### Quick test first (no API key needed, takes ~10 seconds)

Before touching the real dataset, you can prove the whole pipeline
works using 3 tiny made-up contracts:

```bash
python make_sample_pdfs.py
python src/step1_extract_text.py --input_dir data/sample_contracts
python src/step2_analyze_contracts.py --mock
python src/step3_semantic_search.py "party can end the contract with short notice"
```

`--mock` skips the real Groq API call and fills in placeholder text,
just so you can see the files being created correctly end-to-end. Look
inside `output/results.csv` afterward to see the shape of the result.

### Real run, on the actual CUAD subset

Once you've downloaded CUAD and run `pick_contract_subset.py` (see
above), and set up your `.env` file with a real API key:

```bash
# Step 1: read and clean all 50 PDFs
python src/step1_extract_text.py

# Step 2: extract clauses + summarize using Groq (uses your API key, costs a small amount)
python src/step2_analyze_contracts.py

# Step 3 (bonus): ask questions across all the extracted clauses
python src/step3_semantic_search.py "what happens if a party breaches the agreement"
```

Step 2 will print progress like `[12/50] Analyzing: some_contract_name`
as it goes, so you can see it's working. When it finishes, check:

- `output/results.csv` — the exact format the assignment asks for:
  `contract_id, summary, termination_clause, confidentiality_clause, liability_clause`
- `output/results.json` — the same data, easier for other code to read

### Bonus: comparing zero-shot vs few-shot prompting

```bash
python src/compare_prompting.py --contract_id <any_contract_id_from_your_data>
```

This runs one contract through Groq twice (with and without a worked
example in the prompt) and saves a short write-up to
`output/prompting_comparison.md`, which is included in this repo
(pre-generated, in `example_output/`) so you can see it without running
anything.

---

## Design decisions (for your interview prep / the "approach explanation")

- **Why split into 3 separate scripts instead of one big file?**
  Each step's output is saved to disk, so you can re-run just Step 2
  (e.g., to try a different prompt) without re-reading all the PDFs
  again. It also makes each file small enough to read start-to-finish
  in a couple of minutes.

- **Why JSON output from the LLM instead of free-form text?**
  Structured JSON parses directly into the CSV columns the assignment
  asks for, and avoids fragile string-searching through paragraphs of
  prose.

- **Why TF-IDF instead of a neural embedding model for the semantic
  search bonus?**
  TF-IDF + cosine similarity runs instantly, fully offline, with no
  extra downloads, and is easy to explain end-to-end: "each clause
  becomes a vector of word-importance scores, and we rank by how close
  two vectors are." It's a real, standard technique — not a shortcut —
  and keeps the project dependency-light. A natural upgrade path (noted
  in `step3_semantic_search.py`) is swapping in a neural embedding
  model like `sentence-transformers` or an embeddings API, which only
  requires changing the `build_vectors()` function.

- **Why a `--mock` mode?**
  It lets the entire pipeline be tested and demoed for free, without an
  API key, and is a normal software-engineering practice (mocking
  external services in tests) — not just a convenience for this
  assignment.

- **How long contracts are handled:**
  A few CUAD contracts are very long. `utils.truncate_for_llm()` keeps
  the beginning and end of a contract (where termination/liability/
  confidentiality clauses usually live) and drops the middle only if
  the contract exceeds a length limit, so cost and latency stay
  predictable.

---

## Evaluation criteria checklist

| Assignment requirement | Where it's handled |
|---|---|
| Load subset of CUAD contracts | `pick_contract_subset.py` + `step1_extract_text.py` |
| Extract text from PDFs | `step1_extract_text.py` (`pdfplumber`) |
| Normalize text | `utils.clean_text()` |
| Extract termination / confidentiality / liability clauses | `step2_analyze_contracts.py` + `prompts.py` |
| 100-150 word summary | `prompts.py` (`SYSTEM_PROMPT`) |
| Output CSV/JSON with required columns | `output/results.csv`, `output/results.json` |
| README with run instructions + flow diagram | this file |
| Bonus: semantic search over clauses | `step3_semantic_search.py` |
| Bonus: few-shot prompting experiment | `compare_prompting.py`, `prompts.py` |

---

## Troubleshooting

- **"No module named 'groq'" (or pdfplumber, pandas, etc.)** — run
  `pip install -r requirements.txt` again.
- **"GROQ_API_KEY environment variable is not set"** — make sure
  you created a `.env` file (not just `.env.example`) with your real key
  inside it, in the project's root folder.
- **A PDF produces almost no extracted text** — that PDF is probably a
  scanned image rather than real text, which `pdfplumber` can't read
  without OCR. The script will print a warning and continue with the
  other contracts.
- **The model returns text that isn't valid JSON** — `llm_client.py`
  automatically retries a few times; if it still fails, the error is
  saved into that contract's row instead of crashing the whole run, so
  one bad contract won't stop the other 49.
