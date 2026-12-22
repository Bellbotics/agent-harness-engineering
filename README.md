# AI Guardian v3 · Mission protection

A portable, synthetic rehearsal for a clinical data exchange. Trace a critical operating system update to three dependent workflows, retrieve an earlier incident, deny a production override, test a message contract and transfer a reviewer-approved lesson to a second service.

![Mission overview](docs/mission.png)

## Run on a laptop

Extract the ZIP. From the repository root use Python 3.10 or newer with SQLite.

```bash
python3 guardian.py
```

Windows users can use `py guardian.py`. Open [Mission overview](http://127.0.0.1:8765). Press Ctrl+C to stop. The default requires no API key, pip packages, Docker, network service or AI tokens. The server listens on IPv4 loopback only. Reload after restart. Local history lives in guardian-v3.sqlite and stays out of Git.

**Start with [the five-minute briefing](docs/PRESENTER.md).** The guided story has nine checkpoints. A review is simulated unless a reviewer PIN is configured. Use the top navigation for memory, control tests and decision history. The final screen supports printing and a JSON evidence export.

![Controlled replay](docs/outcomes.png)

## What the demo proves

- A fixed Python receiver subprocess rejects incompatible input. An approved precheck stops the next related mismatch before invoking that receiver.
- The same replay runs against a direct fixture, a policy-only path and a governed memory path. No production adapter exists.
- Ten negative controls exercise common and mission-specific boundaries. Twenty-one message contracts compare predicted compatibility with isolated receiver outcomes. Results are available in the evidence export.
- Approvals expire and can be rejected or corrected. Stale requests cannot advance the case. Changing fixtures or policy requires export and reset.

The critical finding is fictional. The impact figures are scenario calculations. Do not put real health records, security reports, secrets, or identifiers into this lab.

## Three independent engineering labs

Open [Harness lab](http://127.0.0.1:8765/lab) for the previous change, remediation evidence and incident recovery demonstrations. Each retains separate memory. Reset affects only the selected lab or mission.

| Scenario | First rehearsal | Next case | Revised fixture |
|---|---|---|---|
| Change Guardian | 13 characters in a 12-character receiver | 14 against 12 | 14 against 16 |
| CVE Management | 3 of 5 affected assets verified | 6 of 7 | 7 of 7 |
| Incident Commander | 2 healthy minutes against 10 required | 7 of 10 | 12 of 10 |

The first case uses an actual SQLite constraint in a disposable database. The others use fictional asset sets and simulated sample intervals. No scanning, patching, production access, real notifications or VA data. These are illustrative thresholds.

## Run modes

- **Rules** is the default. The mission follows explicit checkpoints and uses a fixed tool order. Drafts are supplied by each fixture. Review activates a predefined check for the next case in that scenario.
- **Ollama** is optional. With a locally installed model on a local Ollama service, set `GUARDIAN_MODEL` to its installed name before starting the server. In the mission, the model chooses the order of inventory and dependency reads and drafts the lesson from verified evidence. In the three labs, it proposes tools through a multi-step loop and may check earlier. Use a local-only model. A model failure blocks the step. Clear the variable and restart to return to rules mode.
- **Reviewer** is simulated by default. Set `GUARDIAN_REVIEWER_PIN` in the process environment to require a local reviewer secret for review, correction, rejection, expiration and reset. This is a demo role check. It provides no enterprise identity, lockout or multi-user security. Never commit credentials.

Example for macOS or Linux with a local model already installed

```bash
GUARDIAN_MODEL="your-local-model-name" python3 guardian.py
```

- **Manual Copilot handoff** is available in Guardrails after reviewing the change plan. Copy the compact synthetic prompt to an authorized assistant and paste its JSON response. Only a hold recommendation and short screened reason are accepted. It cannot approve memory or alter the plan.

## Architecture and limits

See [engineering notes](docs/ENGINEERING.md) for memory, policy controls, budgets, tests and extension points. All screens, fonts and styling are local. Use fictional inputs only. The SQLite ledger and JSON exports are editable. The pattern screens are deliberately limited. Keep the service on loopback.

| Path | Purpose |
|---|---|
| guardian.py | Local HTTP server and reviewer check |
| harness/ | Tool orchestration, verification, recovery and model interface |
| guardrails/ | JSON policy, enforcement and evaluation probes |
| memory/ | SQLite events, versioned lessons and concept similarity |
| scenarios/ | Three fixture sets and executable tools |
| synthetic-data/ | Fixture generator |
| dashboard/ | Browser interface with streaming events |
| evaluations/ | Unit, integration and optional browser tests |
| .github/workflows/ | Python checks and deterministic fixture regeneration |

## Test and publish

```bash
python3 -m unittest -v
```

For a **new private repository**, extract the archive and run these commands inside the folder after reviewing the staged files. Requires Git and an authenticated GitHub CLI with permission to create repositories. If a destination exists, use a branch of its clone instead.

```bash
git init -b main
git add .
git status --short
git commit -m "Build AI Guardian v3 mission protection demo"
gh repo create bellbotics/agent-harness-engineering --private --source=. --remote=origin --push
```
