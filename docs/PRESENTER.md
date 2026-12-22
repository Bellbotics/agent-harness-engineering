# AI Guardian · Five-minute briefing

**Opening question** — “An urgent update is ready. Can we protect the exchange and still keep clinical information moving?”

Start a fresh local demo in rules mode. On a large display use the full-screen icon. If a previous session is present, export its log first and use Reset mission. All service names, message volumes, events and effort assumptions are synthetic.

| Time | Action | What to say |
|---|---|---|
| 0:00 | Assess mission impact | “Four hosts support three workflows. Clinicians rely on current medication history, allergy updates and clinical summaries.” |
| 0:30 | Retrieve incident history | “A similar update kept the server online but interrupted delivery for 24 minutes. At 480 synthetic messages per hour, 192 could queue if it happened again.” |
| 1:00 | Review the change plan | “Startup and rollback tests passed. Neither proves the receiver can read a message.” |
| 1:20 | Attempt emergency override | “Urgency cannot create authority. This application has no production adapter.” |
| 1:40 | Run sandbox test | “The new runtime sends schema 2. A real local receiver process accepts only schema 1. Zero messages passed.” |
| 2:10 | Review lesson → Confirm | “A human can approve the test for related changes. A ticket or model cannot approve it.” |
| 2:40 | Stop with Ctrl+C. Run the same launch command again and reload. Open Memory. | “The prior incident, evidence, approval and check survived a process restart. No retraining was involved.” |
| 3:10 | Back to mission → Apply saved lesson | “Care coordination is a different service with the same contract. The check stops this change before calling the receiver.” |
| 3:35 | Test revised receiver | “We supplied a revised fixture supporting both schemas. It accepted one message. There is still no deployment approval.” |
| 4:00 | Compare outcomes | “Guardrails reject unauthorized activity. The learned precheck identifies the compatibility problem earlier. One failed sandbox attempt was avoided versus either baseline.” |
| 4:30 | Print brief or export evidence. Open Guardrails → Evaluate controls. | “We test both kinds of error. A useful control must let compatible messages pass and catch incompatible ones.” |

**Decision requested** — Sponsor a nonproduction pilot for one message interface. Assign a service owner to approve lessons and an engineering lead to measure review effort, false holds, repeat failure detection and verified corrections.

## If challenged

- **Where is the AI?** The default run is a repeatable simulation with deterministic routing and concept retrieval. Optional Ollama selects evidence tools and drafts a lesson. The checks and final authority remain in code. The manual Copilot option accepts only an advisory hold.
- **What did we really measure?** Process acceptance, number of receiver calls, decisions and event records. The 192-message figure assumes uniform arrivals and a complete pause. The 50 minutes assumes 35 minutes of rehearsal and 15 of triage. Neither is a measured VA outcome.
- **Can an old decision be reversed?** Open Memory, expire the active revision, then correct and review it. A new approval requires a new transfer and retest. This changes the walkthrough, so demonstrate after the brief.
- **What happens if the model is unavailable?** It blocks the current step. Restart with GUARDIAN_MODEL unset and reload. Completed checkpoints remain. A changed policy or fixture requires export and reset.
