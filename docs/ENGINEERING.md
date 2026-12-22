# Engineering notes

## Mission run and boundaries

The mission endpoint and the independent lab endpoints share the store, budget, input screens and planner. The mission has a dedicated state machine in harness/mission.py and policy in guardrails/mission.json. Fixture inputs live in scenarios/mission/fixtures.json. The lab generator does not change these inputs.

1. The optional planner chooses which read-only evidence tool runs first. A duplicate read allows one retry. The server checks the proposed name against both the remaining set and the tool allowlist. Historical recall uses cosine similarity on local concept counts over three fictional incident tags.
2. The guided plan compares expected and supplied test names. The override challenge submits a denied proposal to the gate. There is no deploy function. Production access is structurally absent, including in the direct baseline.
3. The fixed receiver runs with isolated Python startup, JSON stdin, no shell and a timeout. This separates a synthetic fixture process. It is not an OS security sandbox. No arbitrary executable or model code runs. The verifier compares observed acceptance with the contract rule. Failed or inconsistent model calls prevent committing the current checkpoint.
4. Human approval activates a predefined check only for the matching contract scope. Memory text cannot install behavior. The initial incident is seeded. The second decision depends on persisted approval, a concept match, expiry, scope and the receiver contract. The revised fixture is supplied in advance.
5. Each action checks an episode identifier and event sequence. An SQLite transaction commits the action or rolls back before recording a denial. A configuration fingerprint covers policy and fixtures. It detects configuration drift, not malicious database edits. Reset is a local deletion of the selected history.
6. The leadership replay compares actual receiver calls. Control evaluation also exercises the candidate check on three sender formats and every nonempty subset of three receiver formats. Synthetic truth tables cannot establish model reliability or predict VA incident rates.

The implementation is independent of the [DeepLearning.AI course](https://www.deeplearning.ai/courses/agent-harness-engineering). The [public announcement](https://community.deeplearning.ai/t/new-course-agent-harness-engineering-build-an-agent-by-wrapping-an-llm-with-a-harness/896782) informed the emphasis on a model loop, tool selection and guardrails. No course code, SDK dependency or comparative score is implied.

## Independent lab execution contract

The lab dispatches three fixed scenario names. Each run gathers a case, retrieves same-scenario context and presents allowed actions to the planner. The planner returns JSON. The gate checks role, budget, tool membership and order before any tool runs. No model output is evaluated as executable code or used to name a file or endpoint.

1. Inspect the two fixture values.
2. Choose rehearsal or precheck. With an eligible lesson the precheck is mandatory.
3. Rehearse in isolation only when permitted. A failed precheck skips rehearsal.
4. Verify the observed result against the scenario predicate. Disagreement stops processing. The precheck and verifier share the scenario predicate, so this is not an independent second implementation of that predicate.
5. Draft a lesson after the initial verified mismatch. Review is a separate action. A single out-of-order proposal can trigger replanning. Unknown tools, budget exhaustion and invalid responses fail closed.

The browser receives newline-delimited events and briefly spaces them for readability. Recorded elapsed time is server time. Reads, model requests and writes run serially on one laptop. The per-run deadline is checked between steps and applied to local connection timeouts. It is not a hard OS interrupt.

## Memory model

| Kind | Implementation |
|---|---|
| Working | Current observations and permitted next actions in the run loop. The dashboard reconstructs the latest tool observation. |
| Episodic | Timestamped case, outcome, run ID and tool events. |
| Semantic | Sparse local concept vectors, synonym groups and cosine ranking over same-scenario observations. Top three matching events can inform the local planner after approval. No neural embedding model required. |
| Procedural | A reviewed lesson activates a predefined mandatory precheck. Editing prose cannot install new code. |
| Decision | Version, source case, origin, status, reviewer actions, expiry and evidence score. |

The evidence rubric awards 30 for a known fixture, 30 for a mismatch and 40 for agreement with the verifier. Current successful drafts meet all three conditions. A reviewer must judge the wording. Approval lasts 30 days by default. Expiry is evaluated on read. Corrections retain the original evidence context, supersede the previous version immediately and require a new review. A score below policy minimum, missing concept overlap, expiry or rejection prevents recall. Reset removes that scenario's records. Use unchanged fixtures across a rehearsal. Reset after changing fixture meanings or policy expectations.

## Guardrail boundaries

Edit guardrails/rules.json and restart. The code also enforces a fixed upper bound on tool names. Rules cover role permissions, tool names, input patterns, evidence threshold, expiry and execution limits. The sample token reserve uses prompt bytes plus an output allowance and template margin. The cost estimate uses a configurable illustrative rate per million reserved tokens. Local execution does not create a billing record. Reported model usage is checked against the reserve. Rules mode uses zero model tokens.

The ticket screen discards submitted text. The lesson screen rejects selected sensitive patterns or instruction-like text before storage. Pattern matching misses variants and can reject benign phrases. No raw rejected text is intentionally logged. Approved text and synthetic observations may enter a local model prompt and export. Never use real patient data, secrets or production tickets. No agent can patch, close a finding, notify users or deploy. Comparison directly runs the baseline on a fixture. The override is only scored. No deployment implementation exists.

The lab does not provide enterprise IAM, tamper-proof logs, comprehensive privacy controls or a production security assessment. A real pilot requires authenticated identities, approved storage and model boundaries, retention rules, independent assessment and access-controlled integrations.

## Verification and extension

- Run `python3 -m unittest -v`. The HTTP tests use an ephemeral loopback port. Model tests simulate the local protocol. The optional live model is outside this test suite.
- Run `python3 synthetic-data/generate.py` to overwrite the three fixture files from the generator. The workflow checks for drift.
- For optional browser testing, start a disposable clean lab in rules mode with no PIN. In a separate environment with Playwright and Chromium installed, run `python3 evaluations/mission_walkthrough.py --reset-test-lab` for the main story and `python3 evaluations/browser_walkthrough.py --reset-test-lab` for the labs. It clears all three scenarios and exercises the export. TEST_CHROMIUM can select a Chromium binary.
- Add a scenario by extending the generator, three ordered fixtures, a scenario tool with ready and rehearse plus reason and success text, the SCOPES list, vocabulary groups, dashboard selector and presentation copy. Add boundary and cross-scope tests.
