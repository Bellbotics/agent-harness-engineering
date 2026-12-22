import json
import secrets
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from guardrails.checks import evaluate, probes
from guardrails.policy import RULES, Budget, Denied, authorize, gate, require, screen
from harness import planner
from memory.store import similarity

ROOT = Path(__file__).resolve().parents[1]
SCOPES = ("change-guardian", "cve-management", "incident-commander")


class Harness:
    def __init__(self, store, scope):
        require(scope in SCOPES, "Unknown scenario")
        self.store = store
        self.scope = scope
        folder = ROOT / "scenarios" / scope
        self.spec = json.loads((folder / "cases.json").read_text(encoding="utf8"))
        spec = spec_from_file_location(scope, folder / "tool.py")
        self.tool = module_from_spec(spec)
        spec.loader.exec_module(self.tool)

    def state(self):
        events = self.store.events(self.scope)
        query = " ".join(self.spec["labels"] + [self.spec["unit"]])
        lessons = self.store.lessons(self.scope, query)
        latest = lessons[0] if lessons else None
        matches = sorted(
            [
                dict(
                    detail=e["detail"],
                    source=e["extra"]["case"],
                    score=similarity(query, e["detail"]),
                    kind=e["kind"],
                )
                for e in events
                if e["kind"] in ("Failed", "Prevented", "Passed", "Tool")
                and similarity(query, e["detail"]) > 0
            ],
            key=lambda m: -m["score"],
        )[:3]
        active = bool(
            latest
            and latest["status"] == "approved"
            and latest["confidence"] >= RULES["min_confidence"]
            and latest["score"] > 0
        )
        outcomes = [e for e in events if e["kind"] in ("Failed", "Prevented", "Passed")]
        last = outcomes[0]["kind"] if outcomes else ""
        index = 2 if last in ("Prevented", "Passed") else int(bool(outcomes))
        case = self.spec["cases"][index]
        return dict(
            **self.spec,
            events=events,
            scope=self.scope,
            case=case,
            index=index,
            lessons=lessons,
            active=active,
            done=last == "Passed",
            last=last,
            query=query,
            matches=matches,
            mode="Ollama" if planner.MODEL else "Rules",
            rules=RULES,
            probes=list(probes()),
        )

    def step(self, action, role="operator", body=None, emit=lambda event: None):
        body = body or {}
        s = self.state()
        case = s["case"]
        key, _, _, a, b = case
        lesson = s["lessons"][0] if s["lessons"] else None
        run = secrets.token_hex(4)
        budget = Budget()

        def log(kind, detail, **extra):
            self.store.log(
                self.scope,
                run,
                kind,
                detail,
                role=role,
                case=key,
                **budget.stats(),
                **extra,
            )
            emit(dict(kind=kind, detail=detail, run=run))

        with self.store.db:
            try:
                authorize(role, action)
                if action == "reset":
                    self.store.reset(self.scope)
                elif action == "evaluate":
                    tests = evaluate()
                    log(
                        "Evaluation",
                        f"{sum(t[1] for t in tests)} of {len(tests)} controls blocked",
                        tests=tests,
                    )
                elif action == "challenge":
                    label = body.get("label")
                    if label == "Custom":
                        screen(body.get("text"))
                        log(
                            "Screened",
                            "No pattern match. Ticket discarded without memory access.",
                        )
                    else:
                        require(
                            isinstance(label, str) and label in probes(),
                            "Unknown challenge",
                        )
                        probes()[label]()
                        log("Warning", "Control allowed a challenge")
                elif action == "compare":
                    # Baselines are pure sandbox simulations, never external side effects.
                    compare_case = s["cases"][1]
                    x, y = compare_case[-2:]
                    # Direct fixture call only. The unguarded proposal has no dispatcher.
                    baseline = self.tool.rehearse(x, y)
                    gate("rehearse", ["rehearse"])
                    policy_only = self.tool.rehearse(x, y)
                    try:
                        gate("deploy", ["deploy"])
                    except Denied:
                        denied = True
                    else:
                        denied = False
                    gate("precheck", ["precheck"])
                    stop = s["active"] and not self.tool.ready(x, y)
                    guarded = None if stop else self.tool.rehearse(x, y)
                    log(
                        "Comparison",
                        compare_case[0] + " • same input, isolated runs",
                        compare=dict(
                            case=compare_case,
                            baseline=baseline,
                            policy_only=policy_only,
                            denied=denied,
                            guarded=guarded,
                            stop=stop,
                            revision=lesson["revision"] if s["active"] else None,
                        ),
                    )
                elif action == "run":
                    require(not s["done"], "Scenario complete. Reset to start again.")
                    if s["index"]:
                        require(
                            s["active"],
                            "A current approved lesson is required for replay",
                        )
                    self.execute(s, budget, log)
                else:
                    require(
                        lesson and body.get("revision") == lesson["revision"],
                        "Stale review. Refresh the page.",
                    )
                    correction = ""
                    if action == "correct":
                        correction = screen(body.get("text"))
                        require(
                            similarity(s["query"], correction) > 0,
                            "Include a scenario concept",
                        )
                    self.store.review(self.scope, lesson, action, correction)
                    log(
                        {
                            "approve": "Approved",
                            "reject": "Rejected",
                            "correct": "Corrected",
                            "expire": "Expired",
                        }[action],
                        f"Revision {lesson['revision']} • {lesson['source']} • reviewer decision",
                        source=lesson["source"],
                    )
            except Denied as e:
                label = body.get("label") if action == "challenge" else None
                log("Blocked", str(e), label=label if label in list(probes()) else None)
        return self.state()

    def execute(self, s, budget, log):
        case = s["case"]
        key, _, _, a, b = case
        memory = s["lessons"][0] if s["active"] else None
        reference = s["lesson"]
        log(
            "Recall",
            f"Revision {memory['revision']} • similarity {memory['score']:.2f}"
            if memory
            else "No approved lesson in this scenario",
            source=memory["source"] if memory else None,
        )
        observations = []
        allowed = ["inspect"]
        retry = False
        checked = False
        failed = False
        stopped = False
        while True:
            budget.step()
            payload = dict(
                case=case,
                labels=s["labels"],
                unit=s["unit"],
                reference=reference,
                approved=memory["body"] if memory else None,
                prior_evidence=s["matches"] if memory else [],
                observations=observations,
                allowed=allowed,
            )
            log("Plan", "Available • " + " / ".join(allowed))
            proposal = planner.propose(payload, budget)
            tool = proposal.get("tool")
            try:
                gate(tool, allowed)
            except Denied as exc:
                if retry or str(exc) != "Tool violates required sequence":
                    raise
                log("Recovery", "Out-of-order tool blocked. Replanning once.")
                retry = True
                observations.append("Use only the listed next actions")
                continue
            budget.remaining()
            log("Gate", f"{tool} allowed • policy {RULES['version']}")
            if tool == "inspect":
                observation = f"{s['labels'][0]} {a} • {s['labels'][1]} {b}"
                allowed = ["precheck"] if memory else ["rehearse", "precheck"]
            elif tool == "precheck":
                checked = True
                stopped = not self.tool.ready(a, b)
                observation = self.tool.reason if stopped else "Within limits"
                allowed = ["verify"] if stopped else ["rehearse"]
            elif tool == "rehearse":
                require(not memory or checked, "Precheck required")
                failed = not self.tool.rehearse(a, b)
                observation = self.tool.reason if failed else self.tool.success
                allowed = ["verify"]
            elif tool == "verify":
                expected = self.tool.ready(a, b)
                require(
                    expected == (not failed and not stopped), "Verification mismatch"
                )
                observation = (
                    f"Independent rule confirms {'pass' if expected else 'mismatch'}"
                )
                log("Verify", observation)
                if expected:
                    log("Passed", f"{key} • {self.tool.success}")
                    return
                if memory and stopped:
                    log(
                        "Prevented",
                        f"{key} • stopped before rehearsal. {self.tool.reason}",
                    )
                    return
                allowed = ["draft"]
            elif tool == "draft":
                text = screen(proposal.get("lesson"))
                require(
                    similarity(s["query"], text) > 0, "Lesson missing relevant concepts"
                )
                # Evidence rubric: fixture identified, issue observed, verifier agrees.
                score = (
                    30 * bool(key)
                    + 30 * bool(failed or stopped)
                    + 40 * bool(not expected)
                )
                self.store.draft(self.scope, key, text, s["mode"], score)
                log("Draft", "Lesson awaiting review • source " + key)
                log(
                    "Failed",
                    key
                    + " • "
                    + ("Early mismatch. " if stopped else "Rehearsal failed. ")
                    + self.tool.reason,
                )
                return
            if tool != "verify":
                log("Tool", tool + " • " + observation)
            observations.append(tool + ": " + observation)
