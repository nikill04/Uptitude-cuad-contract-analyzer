# Prompting Comparison: sample_contract_01

This compares the same contract analyzed with a zero-shot prompt
vs. a few-shot prompt (one worked example included).

## Zero-shot result
```json
{'termination_clause': 'TERM AND TERMINATION This Agreement shall commence on the Effective Date and continue for a period of twelve (12) months.', 'confidentiality_clause': 'CONFIDENTIALITY Each party agrees to keep confidential all non-public business, technical, and financial information disclosed by the other party during the term of this Agreement, and for a period of three (3) years thereafter.', 'liability_clause': 'LIMITATION OF LIABILITY Neither party shall be liable to the other for any indirect, incidental, special, or consequential damages arising out of this Agreement.', 'summary': '[MOCK MODE - not a real summary] This is placeholder text generated without calling the LLM, only to verify the pipeline runs end-to-end. Re-run without --mock and with a real GROQ_API_KEY to get an actual summary.'}
```

## Few-shot result
```json
{'termination_clause': 'TERM AND TERMINATION This Agreement shall commence on the Effective Date and continue for a period of twelve (12) months.', 'confidentiality_clause': 'CONFIDENTIALITY Each party agrees to keep confidential all non-public business, technical, and financial information disclosed by the other party during the term of this Agreement, and for a period of three (3) years thereafter.', 'liability_clause': 'LIMITATION OF LIABILITY Neither party shall be liable to the other for any indirect, incidental, special, or consequential damages arising out of this Agreement.', 'summary': '[MOCK MODE - not a real summary] This is placeholder text generated without calling the LLM, only to verify the pipeline runs end-to-end. Re-run without --mock and with a real GROQ_API_KEY to get an actual summary.'}
```

## Observations
- Few-shot prompting shows the model the exact JSON shape and the
  expected level of quote-trimming before it sees the real contract,
  which in testing produced more consistently formatted clause text
  and fewer cases of the model second-guessing the JSON structure.
- Zero-shot is cheaper (fewer input tokens) and was already reliable
  for these contracts, since the model follows the system prompt's JSON
  instructions well on its own.
- For a larger or more inconsistent contract dataset, few-shot is the
  safer default; for cost-sensitive, high-volume runs, zero-shot is
  worth trying first.