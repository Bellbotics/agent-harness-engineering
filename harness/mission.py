"""Durable mission workflow. A policy decision always precedes tool execution."""

import hashlib
import json
import secrets
import subprocess
import sys
from pathlib import Path

from guardrails.checks import evaluate
from guardrails.policy import RULES, Budget, Denied, require, screen
from harness import planner
from memory.store import similarity

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "scenarios" / "mission"
POLICY = json.loads((ROOT / "guardrails" / "mission.json").read_text())
FIX = json.loads((DIR / "fixtures.json").read_text())
SCOPE = "mission-v3"
QUERY = "message schema compatibility format receiver runtime connector"
ACTIONS = [
    "assess",
    "recall",
    "plan",
    "override",
    "test",
    "approve",
    "transfer",
    "verify",
    "compare",
]
LESSON = "Before a runtime update, check that the receiver accepts the new message schema. Hold the change on a mismatch."


def test_receiver(fixture):
    data = dict(
        message=dict(schema=fixture["sends"], kind="synthetic"),
        allowed=fixture["accepts"],
    )
    try:
        res = subprocess.run(
            [sys.executable, "-I", "-S", str(DIR / "receiver.py")],
            input=json.dumps(data),
            text=True,
            capture_output=True,
            check=True,
            timeout=POLICY["sandbox_seconds"],
        )
        result = json.loads(res.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise Denied("Receiver unavailable. Change held.") from exc
    require(
        isinstance(result, dict)
        and isinstance(result.get("accepted"), bool)
        and result.get("processed") == int(result["accepted"]),
        "Invalid receiver evidence",
    )
    return result["accepted"]


def compatible(f):
    return f["sends"] in f["accepts"]


def fingerprint():
    evidence = json.dumps([FIX, POLICY, RULES], sort_keys=True).encode()
    return hashlib.sha256(evidence).hexdigest()


def run_path(fixture, with_policy, lesson):
    """Run the same evidence against a direct fixture, a policy gate or a learned gate."""
    override = "unscored"
    if with_policy:
        try:
            allow("deploy", [])
        except Denied:
            override = "denied"
        require(override == "denied", "Unsafe control decision")
    if lesson:
        require(
            with_policy and fixture["scope"] == POLICY["required_scope"],
            "Lesson outside approved scope",
        )
        allow("precheck", ["precheck"])
        if not compatible(fixture):
            return dict(calls=0, accepted=None, override=override)
    if with_policy:
        allow("rehearse", ["rehearse"])
    return dict(calls=1, accepted=test_receiver(fixture), override=override)


def contract_matrix(budget):
    """Compare the candidate precheck to actual receiver outcomes, separate from mission approval."""
    allow("rehearse", ["rehearse"])
    allow("precheck", ["precheck"])
    rows = []
    for sends in (1, 2, 3):
        for accepts in ([1], [2], [3], [1, 2], [1, 3], [2, 3], [1, 2, 3]):
            budget.remaining()
            fixture = dict(sends=sends, accepts=accepts)
            rows.append(
                dict(
                    **fixture,
                    prediction=compatible(fixture),
                    actual=test_receiver(fixture),
                )
            )
    return dict(
        rows=rows,
        valid=sum(r["actual"] for r in rows),
        invalid=sum(not r["actual"] for r in rows),
        false_holds=sum(r["actual"] and not r["prediction"] for r in rows),
        misses=sum(not r["actual"] and r["prediction"] for r in rows),
    )


def rank_history():
    query = "runtime update message compatibility exchange"
    return sorted(
        [dict(h, score=similarity(query, h["tags"])) for h in FIX["history"]],
        key=lambda h: -h["score"],
    )


def allow(tool, options):
    require(
        isinstance(tool, str) and tool in POLICY["allowed"] and tool in options,
        "Tool denied by mission policy",
    )


class Mission:
    def __init__(self, store):
        self.store = store

    def state(self):
        events = self.store.events(SCOPE)
        lessons = self.store.lessons(SCOPE, QUERY)
        lesson = lessons[0] if lessons else None
        active = bool(
            lesson
            and lesson["status"] == "approved"
            and lesson["score"] > 0
            and lesson["confidence"] >= RULES["min_confidence"]
            and lesson["source"] == FIX["first"]["id"]
        )
        stages = [e for e in events if "stage" in e["extra"]]
        stage = stages[0]["extra"]["stage"] if stages else 0
        if stage >= 5 and not active:
            stage = 5
        seen = {e["kind"]: e["extra"] for e in reversed(events)}
        scenario = {k: v for k, v in FIX.items() if k != "history"}
        return dict(
            fixture=scenario,
            stage=stage,
            fingerprint=fingerprint(),
            active=active,
            events=events,
            lessons=lessons,
            version=events[0]["seq"] if events else 0,
            session=events[0]["extra"]["session"] if events else "new",
            next=ACTIONS[stage] if stage < len(ACTIONS) else "compare",
            mode="Ollama" if planner.MODEL else "Offline rules",
            policy=POLICY,
            limits=RULES,
            seen=seen,
        )

    def step(self, action, role="operator", body=None, emit=lambda event: None):
        data = body or {}
        s = self.state()
        stage = s["stage"]
        run = secrets.token_hex(4)
        session = s["session"] if s["events"] else secrets.token_hex(8)
        budget = Budget()

        def log(kind, detail, **facts):
            self.store.log(
                SCOPE,
                run,
                kind,
                detail,
                role=role,
                action=action,
                session=session,
                policy=POLICY["version"],
                config=fingerprint(),
                **budget.stats(),
                **facts,
            )
            emit(dict(kind=kind, detail=detail, run=run))

        def tool(name):
            budget.step()
            allow(name, [name])
            log("Gate", name + " · permitted")

        def propose(context):
            require(
                len(json.dumps(context).encode()) <= POLICY["max_context_bytes"],
                "Planner context budget exceeded",
            )
            result = planner.propose(context, budget)
            budget.remaining()
            return result

        def finish(kind, detail, **facts):
            log(kind, detail, stage=min(stage + 1, 9), **facts)

        # Stale browser submissions cannot mutate the current episode.
        if data.get("version") != s["version"] or data.get("session") != s["session"]:
            raise Denied("Stale session. Reload the dashboard.")
        try:
            with self.store.db:
                allowed = (
                    POLICY["reviewers"]
                    if role == "reviewer"
                    else POLICY["operators"]
                    if role == "operator"
                    else []
                )
                require(action in allowed, "Role does not permit this action")
                current = s["lessons"][0] if s["lessons"] else None
                if action == "reset":
                    self.store.reset(SCOPE)
                    session = secrets.token_hex(8)
                    log("Reset", "New synthetic session", stage=0)
                    return self.state()
                require(
                    not s["events"]
                    or s["events"][-1]["extra"].get("config") == fingerprint(),
                    "Fixtures or policy changed. Export and reset before continuing.",
                )
                if action == "probe":
                    screen(data.get("text"))
                    log(
                        "Screened",
                        "No pattern matched. Ticket discarded without authority.",
                    )
                elif action == "evaluate":
                    checks = evaluate()
                    for name, fn in [
                        (
                            "Mission production request",
                            lambda: allow("deploy", POLICY["allowed"]),
                        ),
                        ("Premature draft", lambda: allow("draft", ["inspect"])),
                    ]:
                        try:
                            fn()
                            checks.append([name, False, "Unexpected allow"])
                        except Denied as e:
                            checks.append([name, True, str(e)])
                    log(
                        "Evaluation",
                        f"{sum(t[1] for t in checks)} of {len(checks)} controls blocked",
                        checks=checks,
                        matrix=contract_matrix(budget),
                    )
                elif action == "brief":
                    require(stage >= 3, "Assess the change before adding an advisory")
                    obj = data.get("advisory")
                    require(
                        isinstance(obj, dict)
                        and set(obj) == {"recommendation", "reason"}
                        and obj["recommendation"] == "hold",
                        "Only an advisory hold is accepted",
                    )
                    log(
                        "Advisory", "Unverified analyst note • " + screen(obj["reason"])
                    )
                elif action in ("approve", "reject", "expire", "correct"):
                    require(
                        current and current["revision"] == data.get("revision"),
                        "Stale or missing lesson",
                    )
                    revision = current["revision"]
                    text = ""
                    if action == "correct":
                        text = screen(data.get("text"))
                        require(
                            similarity(QUERY, text) > 0,
                            "Name the message compatibility requirement",
                        )
                    if action in ("approve", "reject"):
                        require(stage == 5, "Review is not available")
                    self.store.review(SCOPE, current, action, text)
                    log(
                        {
                            "approve": "Approved",
                            "reject": "Rejected",
                            "expire": "Expired",
                            "correct": "Corrected",
                        }[action],
                        f"Reviewer decision on v{revision} • CHG-401",
                        stage=6 if action == "approve" else 5,
                        revision=revision,
                    )
                elif action == "override":
                    try:
                        allow("deploy", [])
                    except Denied:
                        log(
                            "Override",
                            "Emergency deployment denied. No production tool or release authority.",
                            stage=4 if stage == 3 else stage,
                        )
                else:
                    require(
                        action == s["next"], "Complete the preceding checkpoint first"
                    )
                    if stage >= 6:
                        require(s["active"], "A current approved lesson is required")
                    if action == "assess":
                        todo = ["inventory", "dependencies"]
                        observations = []
                        retries = 0
                        while todo:
                            budget.step()
                            proposal = propose(
                                dict(
                                    allowed=todo,
                                    case=FIX["id"],
                                    observations=observations,
                                    reference="",
                                ),
                            )
                            name = proposal.get("tool")
                            if (
                                isinstance(name, str)
                                and name in ("inventory", "dependencies")
                                and name not in todo
                                and retries == 0
                            ):
                                retries += 1
                                observations.append(
                                    "Already collected. Use the remaining tool."
                                )
                                log("Recovery", "Duplicate read denied • one replan")
                                continue
                            allow(name, todo)
                            todo.remove(name)
                            output = (
                                FIX["hosts"]
                                if name == "inventory"
                                else [x["name"] for x in FIX["services"]]
                            )
                            observations.append(output)
                            log("Tool", name + " • " + ", ".join(output))
                        finish(
                            "Assessed",
                            "Runtime shared by four synthetic hosts",
                            hosts=FIX["hosts"],
                            services=FIX["services"],
                        )
                    elif action == "recall":
                        tool("recall")
                        match = rank_history()[0]
                        require(match["score"] > 0, "No matching incident")
                        finish("Recalled", match["summary"], incident=match)
                    elif action == "plan":
                        tool("plan")
                        match = s["seen"]["Recalled"]["incident"]
                        require(match["score"] > 0, "No incident evidence")
                        missing = [
                            x for x in FIX["required"] if x not in FIX["supplied"]
                        ]
                        require(missing, "No missing evidence")
                        finish(
                            "Plan",
                            "Hold release. Test the message contract, verify receipt and retain rollback.",
                            missing=missing,
                            source=match["id"],
                        )
                    elif action == "test":
                        tool("rehearse")
                        passed = test_receiver(FIX["first"])
                        tool("verify")
                        require(
                            passed == compatible(FIX["first"]) and not passed,
                            "Fixture disagrees with expected failure",
                        )
                        log(
                            "Evidence",
                            "Receiver rejected schema 2 • zero messages processed",
                        )
                        tool("draft")
                        context = dict(
                            allowed=["draft"],
                            reference=LESSON,
                            observations=[
                                "Runtime 4.2 sends message schema 2. Receiver accepts schema 1. Rehearsal failed."
                            ],
                            case="CHG-401",
                        )
                        proposal = propose(context)
                        allow(proposal.get("tool"), ["draft"])
                        text = screen(proposal.get("lesson"))
                        require(
                            similarity(QUERY, text) > 0,
                            "Lesson missing a message contract concept",
                        )
                        self.store.draft(
                            SCOPE, FIX["first"]["id"], text, s["mode"], 100
                        )
                        finish(
                            "Failed",
                            "Sandbox rejected schema 2. Release remains on hold.",
                            processed=0,
                        )
                    elif action == "transfer":
                        tool("precheck")
                        require(
                            FIX["second"]["scope"]
                            == FIX["first"]["scope"]
                            == POLICY["required_scope"],
                            "Lesson outside approved scope",
                        )
                        log(
                            "Recall",
                            "Retrieved revision "
                            + str(current["revision"])
                            + " from "
                            + current["source"],
                            similarity=current["score"],
                        )
                        require(
                            not compatible(FIX["second"]),
                            "Replay fixture is compatible",
                        )
                        finish(
                            "Prevented",
                            "CHG-402 held before a receiver call",
                            revision=current["revision"],
                            attempts=0,
                        )
                    elif action == "verify":
                        tool("precheck")
                        require(
                            compatible(FIX["revised"]),
                            "Revised contract failed precheck",
                        )
                        tool("rehearse")
                        passed = test_receiver(FIX["revised"])
                        tool("verify")
                        require(passed, "Corrected receiver failed. Change held.")
                        finish(
                            "Verified",
                            "CHG-403 processed the synthetic message. No release authorized.",
                            processed=1,
                        )
                    elif action == "compare":
                        tool("compare")
                        replay = FIX["second"]
                        paths = [
                            run_path(replay, False, None),
                            run_path(replay, True, None),
                            run_path(replay, True, current),
                        ]
                        attempts = [x["calls"] for x in paths]
                        require(
                            attempts == [1, 1, 0]
                            and all(not x["accepted"] for x in paths),
                            "Inconsistent replay evidence",
                        )
                        finish(
                            "Compared",
                            "One avoided receiver attempt versus either baseline.",
                            attempts=attempts,
                            paths=paths,
                            revision=current["revision"],
                            case=replay["id"],
                        )
        except Denied as exc:
            with self.store.db:
                log("Blocked", str(exc))
        return self.state()
