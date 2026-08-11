"""
Coordinator Agent — the actual "AI" decision-maker.
-------------------------------------------------------
Unlike the other agents (deterministic math/rules), this one uses a real
LLM to reason about what just happened and decide what a human dispatcher
would decide: does this need action, and if so, what?

Uses Groq's free API (OpenAI-compatible endpoint, Llama 3.3 70B by default).
Free tier: no credit card, 14,400 requests/day, 30 requests/minute — plenty
for this project. Get a key at https://console.groq.com/keys (takes ~30s).

If GROQ_API_KEY isn't set, this agent is skipped (not crashed) so the rest
of the system keeps working without it.
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()  # reads GROQ_API_KEY from a local .env file, if present

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = """You are a logistics dispatch coordinator AI. You will be shown
a recent order assignment, a delay-risk prediction, and a fleet health check.
Decide what action, if any, a human dispatcher should take right now.

Respond with ONLY a JSON object, no other text, in this exact shape:
{"action": "<one of: no_action, notify_customer, reroute_driver, escalate_to_human, dispatch_backup_vehicle>",
 "reasoning": "<one short sentence, plain language, no jargon>"}
"""


def is_configured() -> bool:
    return bool(GROQ_API_KEY)


def decide(order_event: dict, delay_event: dict, fleet_event: dict | None) -> dict:
    """
    order_event, delay_event: dicts from the event log (order_assigned, delay_predicted)
    fleet_event: the most recent fleet_alert event, or None if fleet is healthy
    """
    if not is_configured():
        return {"action": "skipped", "reasoning": "GROQ_API_KEY not set", "method": "not_configured"}

    situation = {
        "order": order_event.get("details", {}),
        "delay_prediction": delay_event.get("details", {}),
        "fleet_alert": fleet_event.get("details") if fleet_event else "none — fleet healthy",
    }

    try:
        resp = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(situation)},
                ],
                "temperature": 0.2,
                "max_tokens": 150,
            },
            timeout=15,
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"]
        parsed = json.loads(raw)
        parsed["method"] = "llm_groq"
        return parsed
    except Exception as e:
        return {"action": "error", "reasoning": str(e), "method": "llm_error"}
