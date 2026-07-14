"""
step2_analyze_contracts.py
----------------------------
PURPOSE (Task 2 in the assignment: "LLM-Powered Information Extraction
& Summarization" -- both Part A: clause extraction, and Part B: summary)

This script:
1. Loads the cleaned contract texts produced by Step 1
   (data/processed/contract_texts.json).
2. For each contract, sends the text to Groq (LLM API) and asks it to return:
     - termination_clause
     - confidentiality_clause
     - liability_clause
     - summary (100-150 words)
3. Saves ALL results into two output files:
     - output/results.json  (full detail, easy for other code to read)
     - output/results.csv   (exactly the columns the assignment asks for:
                              contract_id, summary, termination_clause,
                              confidentiality_clause, liability_clause)

HOW TO RUN THIS FILE
---------------------
Normal run (uses the real Groq API -- requires GROQ_API_KEY):

    python src/step2_analyze_contracts.py

Quick local test with NO API key and NO cost (see llm_client.py):

    python src/step2_analyze_contracts.py --mock

Try the few-shot prompting version (bonus: "experiment with few-shot
examples to improve clause extraction"):

    python src/step2_analyze_contracts.py --few_shot
"""

import argparse
import os
import sys
import time

import pandas as pd

sys.path.append(os.path.dirname(__file__))
from utils import load_json, save_json, truncate_for_llm
from llm_client import get_llm_client


def analyze_all_contracts(
    contracts: list, llm_client, use_few_shot: bool, delay_seconds: float, already_done: dict
) -> list:
    """
    Loop through every contract, call the LLM client on each one, and
    collect the results into a list of dictionaries.

    `already_done` is a dict of {contract_id: previous_result} from an
    earlier run (see --resume). Contracts that already succeeded are
    reused as-is instead of being sent to the API again -- this saves
    your rate-limit budget when resuming after a quota error.

    `delay_seconds` pauses between contracts. This matters for Groq's
    free tier, which limits total tokens processed per minute (not just
    per request) -- without a pause, back-to-back requests can exceed
    that budget even if each individual request is small enough.
    """
    results = []

    for i, contract in enumerate(contracts, start=1):
        contract_id = contract["contract_id"]

        previous = already_done.get(contract_id)
        if previous is not None and not previous["summary"].startswith("ERROR:"):
            print(f"[{i}/{len(contracts)}] Skipping (already done): {contract_id}")
            results.append(previous)
            continue

        print(f"[{i}/{len(contracts)}] Analyzing: {contract_id}")

        text = truncate_for_llm(contract["text"])

        try:
            analysis = llm_client.analyze_contract(text, use_few_shot=use_few_shot)
        except Exception as e:
            print(f"  ERROR analyzing {contract_id}: {e}")
            analysis = {
                "termination_clause": "ERROR: could not analyze",
                "confidentiality_clause": "ERROR: could not analyze",
                "liability_clause": "ERROR: could not analyze",
                "summary": f"ERROR: {e}",
            }

        results.append(
            {
                "contract_id": contract_id,
                "source_file": contract["source_file"],
                "summary": analysis.get("summary", ""),
                "termination_clause": analysis.get("termination_clause", ""),
                "confidentiality_clause": analysis.get("confidentiality_clause", ""),
                "liability_clause": analysis.get("liability_clause", ""),
            }
        )

        # Don't sleep after the very last contract -- no need to wait
        # once there's nothing left to send.
        if delay_seconds > 0 and i < len(contracts):
            time.sleep(delay_seconds)

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Step 2: Extract clauses and summarize contracts using an LLM."
    )
    parser.add_argument(
        "--input_file",
        default="data/processed/contract_texts.json",
        help="Output of Step 1 (default: data/processed/contract_texts.json)",
    )
    parser.add_argument(
        "--output_dir",
        default="output",
        help="Folder to save results.csv and results.json (default: output)",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run without calling the real API (for free, offline testing).",
    )
    parser.add_argument(
        "--few_shot",
        action="store_true",
        help="Include a worked example in the prompt (few-shot prompting).",
    )
    parser.add_argument(
        "--model",
        default="openai/gpt-oss-120b",
        help="Which Groq model to use (default: openai/gpt-oss-120b).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=15.0,
        help="Seconds to wait between contracts, to respect free-tier rate limits (default: 15).",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip contracts that already succeeded in a previous run's output/results.json.",
    )
    args = parser.parse_args()

    if not os.path.exists(args.input_file):
        raise FileNotFoundError(
            f"Could not find '{args.input_file}'. Did you run Step 1 first? "
            f"Try: python src/step1_extract_text.py"
        )

    contracts = load_json(args.input_file)
    print(f"Loaded {len(contracts)} contract(s) from {args.input_file}\n")

    already_done = {}
    if args.resume:
        prior_path = os.path.join(args.output_dir, "results.json")
        if os.path.exists(prior_path):
            prior_results = load_json(prior_path)
            already_done = {r["contract_id"]: r for r in prior_results}
            num_succeeded = sum(
                1 for r in already_done.values() if not r["summary"].startswith("ERROR:")
            )
            print(f"Resuming: found {num_succeeded} already-successful contract(s) to skip.\n")
        else:
            print("Resuming: no previous output/results.json found, starting fresh.\n")

    llm_client = get_llm_client(use_mock=args.mock, model=args.model)
    results = analyze_all_contracts(
        contracts,
        llm_client,
        use_few_shot=args.few_shot,
        delay_seconds=args.delay,
        already_done=already_done,
    )

    # Save the full results as JSON (nice for debugging / other scripts)
    json_path = os.path.join(args.output_dir, "results.json")
    save_json(results, json_path)

    # Save the exact CSV format the assignment asks for:
    # [contract_id, summary, termination_clause, confidentiality_clause, liability_clause]
    csv_path = os.path.join(args.output_dir, "results.csv")
    df = pd.DataFrame(results)
    column_order = [
        "contract_id",
        "summary",
        "termination_clause",
        "confidentiality_clause",
        "liability_clause",
    ]
    df[column_order].to_csv(csv_path, index=False)

    print(f"\nDone. Analyzed {len(results)} contract(s).")
    print(f"Saved: {json_path}")
    print(f"Saved: {csv_path}")


if __name__ == "__main__":
    main()
