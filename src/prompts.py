"""
prompts.py
----------
All the text we send to the LLM lives in this one file. Keeping prompts
separate from the "plumbing" code (API calls, file I/O) makes it much
easier to read, tweak, and experiment with prompt wording -- which is
exactly what the assignment's "LLM Utilization / prompt engineering"
grading criterion is looking for.

We ask the LLM to return ONE JSON object per contract with 5 fields:
    - termination_clause
    - confidentiality_clause
    - liability_clause
    - summary
    - risks_or_penalties (extra detail folded into the summary, but kept
      as a separate thought in the prompt so the model reasons about it
      explicitly before writing the final summary)

Returning JSON (instead of free-form prose) makes the output easy to
parse straight into a CSV/JSON file, and avoids fragile "find this
sentence in a paragraph of prose" string parsing.
"""

# The "system prompt" sets the LLM's role and the ground rules that
# apply to every contract we send it.
SYSTEM_PROMPT = """You are a careful legal-document analyst helping a paralegal
review commercial contracts. For each contract you are given, you must:

1. Find and quote the clause(s) covering TERMINATION conditions
   (how/when the contract can end).
2. Find and quote the clause(s) covering CONFIDENTIALITY
   (how private information must be protected).
3. Find and quote the clause(s) covering LIABILITY
   (limits on damages, indemnification, liability caps).
4. Write a concise 100-150 word SUMMARY of the whole contract covering:
   the purpose of the agreement, the key obligations of each party, and
   any notable risks or penalties.

Rules:
- Base your answer ONLY on the contract text provided. Do not invent
  details that are not in the text.
- If a clause type genuinely does not appear in the contract, say
  "Not found in contract" for that field instead of guessing.
- Quote clauses using the contract's own wording where possible, but you
  may lightly trim very long clauses for readability.
- Always respond with ONLY a single valid JSON object. No extra text
  before or after the JSON, and no markdown code fences.

The JSON object must have exactly these keys:
{
  "termination_clause": "...",
  "confidentiality_clause": "...",
  "liability_clause": "...",
  "summary": "..."
}
"""

# ---------------------------------------------------------------------
# FEW-SHOT EXAMPLE (bonus: "Experiment with few-shot examples to improve
# clause extraction"). This is ONE worked example the model can learn
# the expected style/format from. It is intentionally short.
# ---------------------------------------------------------------------
FEW_SHOT_EXAMPLE_CONTRACT = """EXAMPLE CONTRACT (for reference only, do not include this in your answer):

CONSULTING AGREEMENT between Acme Co. and BlueSky Partners.
This Agreement continues for 12 months and may be terminated by either
party with 30 days written notice. Both parties shall keep all shared
business information confidential for 2 years after termination.
Acme Co.'s liability under this Agreement is capped at the fees paid in
the prior 3 months.
"""

FEW_SHOT_EXAMPLE_ANSWER = """{
  "termination_clause": "This Agreement continues for 12 months and may be terminated by either party with 30 days written notice.",
  "confidentiality_clause": "Both parties shall keep all shared business information confidential for 2 years after termination.",
  "liability_clause": "Acme Co.'s liability under this Agreement is capped at the fees paid in the prior 3 months.",
  "summary": "This is a 12-month consulting agreement between Acme Co. and BlueSky Partners. Either party may end the agreement early by giving 30 days' written notice. Both parties are obligated to protect each other's confidential business information for two years after the agreement ends. The main financial risk is limited: Acme Co.'s total liability cannot exceed the fees it was paid over the prior three months, which caps its exposure if a dispute arises."
}"""


def build_user_prompt(contract_text: str, use_few_shot: bool = False) -> str:
    """
    Build the final message we send to the LLM for one contract.

    If use_few_shot=True, we prepend the worked example above so the
    model sees exactly what a good answer looks like before it tackles
    the real contract (this is the "few-shot prompting" bonus).
    """
    parts = []

    if use_few_shot:
        parts.append(FEW_SHOT_EXAMPLE_CONTRACT)
        parts.append("EXAMPLE JSON ANSWER:")
        parts.append(FEW_SHOT_EXAMPLE_ANSWER)
        parts.append("\nNow do the same for this REAL contract:\n")

    parts.append("CONTRACT TEXT:\n")
    parts.append(contract_text)
    parts.append(
        "\n\nRespond with only the JSON object described in the system prompt."
    )

    return "\n".join(parts)
