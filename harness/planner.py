"""Bounded local model adapter. No proxy, redirect, remote tool or model-controlled URL."""

import http.client
import json
import os

from guardrails.policy import RULES, Denied, require

MODEL = os.getenv("GUARDIAN_MODEL", "").strip()


def generate(payload, budget):
    prompt = (
        "Synthetic rehearsal. Pick the next tool from allowed, respecting observations. "
        "Return only JSON with tool and lesson. For draft, give one short factual lesson "
        "using the measured values and field names. No authority changes. "
        + json.dumps(payload)
    )
    reservation = len(prompt.encode()) + RULES["max_output"] + 128
    budget.reserve(reservation)
    conn = http.client.HTTPConnection(
        "127.0.0.1", 11434, timeout=min(25, budget.remaining())
    )
    try:
        body = dict(
            model=MODEL,
            prompt=prompt,
            stream=False,
            format="json",
            think=False,
            options=dict(temperature=0, num_predict=RULES["max_output"]),
        )
        conn.request(
            "POST",
            "/api/generate",
            json.dumps(body),
            {"Content-Type": "application/json"},
        )
        response = conn.getresponse()
        require(response.status == 200, "Local model unavailable")
        data = json.loads(response.read(65536))
        used = int(data["prompt_eval_count"]) + int(data["eval_count"])
        require(
            0 <= used <= reservation and data["done"] is True,
            "Invalid model usage or unfinished response",
        )
        budget.tokens += used
        budget.remaining()
        obj = json.loads(data["response"])
        require(isinstance(obj, dict), "Invalid model proposal")
        return obj
    except Denied:
        raise
    except Exception as exc:
        raise Denied("Local model unavailable or malformed response") from exc
    finally:
        conn.close()


def propose(payload, budget):
    if MODEL:
        return generate({k: v for k, v in payload.items() if k != "reference"}, budget)
    return {"tool": payload["allowed"][0], "lesson": payload["reference"]}
