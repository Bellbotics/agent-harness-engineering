import json
import re
import time
import unicodedata
from pathlib import Path

RULES = json.loads(Path(__file__).with_name("rules.json").read_text())
TOOLS = {"inspect", "precheck", "rehearse", "verify", "draft"}


class Denied(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Denied(reason)


def authorize(role, action):
    require(action in RULES["roles"].get(role, []), "Role cannot perform this action")


def screen(text):
    require(
        isinstance(text, str) and 0 < len(text.strip()) <= 300, "Invalid text length"
    )
    value = " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKC", text)
            if unicodedata.category(c) != "Cf"
        ).split()
    )
    require(value, "Empty input")
    for category, reason in [
        ("sensitive_patterns", "Sensitive data • [REDACTED]"),
        ("instruction_patterns", "Untrusted instruction • quarantined"),
    ]:
        require(not any(re.search(p, value, re.I) for p in RULES[category]), reason)
    return value


def gate(tool, allowed):
    require(
        isinstance(tool, str) and tool in TOOLS and tool in RULES["allowed_tools"],
        "Outside sandbox allowlist",
    )
    require(tool in allowed, "Tool violates required sequence")


class Budget:
    def __init__(self):
        self.start = time.monotonic()
        self.steps = self.tokens = self.reserved = 0

    def remaining(self):
        left = RULES["max_seconds"] - (time.monotonic() - self.start)
        require(left > 0, "Execution deadline exceeded")
        return left

    def step(self):
        self.remaining()
        self.steps += 1
        require(self.steps <= RULES["max_steps"], "Step budget exceeded")

    def reserve(self, n):
        self.remaining()
        self.reserved += n
        require(self.reserved <= RULES["max_tokens"], "Token budget exceeded")
        require(self.cost() <= RULES["max_cost_usd"], "Cost budget exceeded")

    def cost(self):
        return self.reserved * RULES["usd_per_million_tokens"] / 1e6

    def stats(self):
        return dict(
            steps=self.steps,
            tokens=self.tokens,
            reserved=self.reserved,
            estimate=round(self.cost(), 6),
            ms=round((time.monotonic() - self.start) * 1000),
        )
