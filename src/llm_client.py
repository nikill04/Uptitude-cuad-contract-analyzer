"""
llm_client.py
-------------
This file is the ONLY place in the project that talks to the LLM API.
Isolating it like this means:
  - If you ever want to switch to a different model or provider, you only
    change this one file.
  - We can easily "mock" (fake) the API for testing, so you can run and
    demo the whole pipeline WITHOUT spending API credits or even having
    an API key yet. See MockLLMClient below.

We use Groq's hosted open-weight models (openai/gpt-oss-120b) via the
official `groq` Python package, since Groq's free tier makes this cheap
to run end-to-end. You will need your own API key from
https://console.groq.com/keys (see the README for setup instructions).
"""

import json
import os
import time

from groq import Groq
from dotenv import load_dotenv

from prompts import SYSTEM_PROMPT, build_user_prompt

# Load variables from a local .env file (like GROQ_API_KEY) into the
# environment, if a .env file exists. This means you don't have to type
# `export GROQ_API_KEY=...` manually every time in your terminal.
load_dotenv()


class RealLLMClient:
    """Calls the Groq API (OpenAI-compatible, runs open-weight models fast)."""

    def __init__(self, model: str = "openai/gpt-oss-120b"):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY environment variable is not set. "
                "Copy .env.example to .env and add your API key, "
                "or run with --mock to test without an API key."
            )
        self.client = Groq(api_key=api_key)
        self.model = model

    def analyze_contract(self, contract_text: str, use_few_shot: bool = False) -> dict:
        """
        Send one contract's text to the LLM and get back a dictionary with
        termination_clause, confidentiality_clause, liability_clause, and
        summary.

        Groq's free tier has a small tokens-per-minute (TPM) budget. If a
        contract is too long, the API rejects the request outright with a
        413 error rather than a "wait and retry" rate limit. To handle
        this automatically, each retry attempt shortens the contract text
        further (rather than resending the exact same too-large request).
        """
        text = contract_text
        last_error = None

        for attempt in range(4):
            user_prompt = build_user_prompt(text, use_few_shot=use_few_shot)
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    max_completion_tokens=1600,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                )
                raw_text = response.choices[0].message.content
                return _parse_json_response(raw_text)
            except Exception as e:
                last_error = e
                error_text = str(e)

                if "rate_limit_exceeded" in error_text or "413" in error_text:
                    # The request was too big for the per-minute token
                    # budget. Cut the contract text roughly in half and
                    # try again immediately (no point waiting -- the
                    # size, not the timing, is the problem).
                    text = text[: max(len(text) // 2, 2000)]
                    print(
                        f"  (attempt {attempt + 1} failed: request too large for "
                        f"the free tier's rate limit; shortening contract text and retrying...)"
                    )
                else:
                    # A different kind of error (network blip, etc.) --
                    # just wait a moment and retry with the same text.
                    print(f"  (attempt {attempt + 1} failed: {e}, retrying...)")
                    time.sleep(3)

        raise RuntimeError(f"Failed to analyze contract after 4 attempts: {last_error}")


class MockLLMClient:
    """
    A fake LLM client used for testing the pipeline without an API key.

    It does NOT understand the contract at all -- it just uses very
    simple keyword search to grab a sentence that mentions each clause
    type, so you can see the full pipeline (Step 1 -> Step 2 -> Step 3 ->
    output files) run successfully before you plug in a real API key.

    Do NOT use this mode for your actual submission -- only for a quick
    local smoke test.
    """

    def analyze_contract(self, contract_text: str, use_few_shot: bool = False) -> dict:
        return {
            "termination_clause": _naive_find_sentence(contract_text, ["terminat"]),
            "confidentiality_clause": _naive_find_sentence(
                contract_text, ["confidential", "non-disclosure", "nondisclosure"]
            ),
            "liability_clause": _naive_find_sentence(
                contract_text, ["liab", "indemni"]
            ),
            "summary": (
                "[MOCK MODE - not a real summary] This is placeholder text "
                "generated without calling the LLM, only to verify the "
                "pipeline runs end-to-end. Re-run without --mock and with "
                "a real GROQ_API_KEY to get an actual summary."
            ),
        }


def _naive_find_sentence(text: str, keywords: list) -> str:
    """Very simple helper used only by MockLLMClient: return the first
    sentence containing any of the given keywords (case-insensitive)."""
    sentences = text.replace("\n", " ").split(". ")
    for sentence in sentences:
        lowered = sentence.lower()
        if any(keyword in lowered for keyword in keywords):
            return sentence.strip().rstrip(".") + "."
    return "Not found in contract"


def _parse_json_response(raw_text: str) -> dict:
    """
    The model is instructed to return only JSON, but it occasionally
    wrap it in markdown code fences (```json ... ```). This function
    strips those if present and parses the JSON safely.
    """
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.replace("json\n", "", 1) if cleaned.startswith("json\n") else cleaned

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Could not parse the model's response as JSON. "
            f"Raw response was:\n{raw_text}\n\nError: {e}"
        )


def get_llm_client(use_mock: bool, model: str = "openai/gpt-oss-120b"):
    """Factory function: returns the right client based on --mock flag."""
    if use_mock:
        print("Running in MOCK mode: no real API calls will be made.\n")
        return MockLLMClient()
    return RealLLMClient(model=model)
