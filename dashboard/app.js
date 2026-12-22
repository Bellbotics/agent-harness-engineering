"use strict";
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const pages = [
  "Mission control",
  "Agent memory",
  "Guardrails",
  "Comparison",
  "Evaluations",
  "Decision log",
];
const paths = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5",
  "M12 2l9 4v6q-1 6-9 10-8-4-9-10V6z M8 12l3 3 5-6",
  "M12 2v20 M3 5h5v14H3z M16 5h5v14h-5z",
  "M4 13l5 5L21 5 M3 6h6",
  "M5 3h14v18H5z M9 8h6 M9 12h6 M9 16h4",
];
const icon = (i) =>
  '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="' +
  paths[i] +
  '"/></svg>';
const btn = (label, act, cls = "") =>
  '<button class="' +
  cls +
  '" data-act="' +
  act +
  '">' +
  esc(label) +
  "</button>";
const pill = (label, cls = "") =>
  '<span class="pill ' + cls + '">' + esc(label) + "</span>";
const title = (h, p, button = "") =>
  '<div class="title"><div><h1>' +
  esc(h) +
  "</h1><p>" +
  esc(p) +
  "</p></div>" +
  button +
  "</div>";
const tone = (k) =>
  ["Approved", "Passed", "Prevented", "Verify", "approved"].includes(k)
    ? "good"
    : [
          "Blocked",
          "Failed",
          "Rejected",
          "expired",
          "rejected",
          "Warning",
        ].includes(k)
      ? "bad"
      : ["pending", "Draft", "Recovery"].includes(k)
        ? "warn"
        : "";
const card = (name, text, i, right = "") =>
  '<div class="item">' +
  icon(i) +
  "<div><h3>" +
  esc(name) +
  "</h3><p>" +
  esc(text) +
  "</p></div>" +
  right +
  "</div>";
let s,
  tab = 0,
  busy = false,
  pending;
const last = (k) => s.events.find((e) => e.kind === k);
const lesson = () => s.lessons[0];
const stage = () =>
  s.done ? 4 : s.index === 0 ? 0 : !s.active ? 1 : s.index === 1 ? 2 : 3;
const trace = (rows, full = false) =>
  rows
    .map(
      (e) =>
        '<div class="event">' +
        pill(e.kind, tone(e.kind)) +
        "<span>" +
        esc(e.detail) +
        (full
          ? "<br><code>" +
            esc(e.extra.role) +
            " · " +
            e.run +
            " · " +
            e.extra.ms +
            " ms · " +
            e.extra.tokens +
            " tokens</code>"
          : "") +
        "</span><time>" +
        esc(e.stamp.slice(full ? 0 : 11, 19).replace("T", " ")) +
        "</time></div>",
    )
    .join("");
function terrain() {
  let lines = "";
  for (let i = 0; i < 36; i++) {
    let d = "";
    for (let x = 0; x <= 660; x += 5) {
      const y =
        165 +
        i * 4 -
        125 * Math.exp(-Math.pow((x - 210 - i * 6) / 112, 2)) -
        65 * Math.sin(x / 85 + i * 0.06);
      d += (x ? "L" : "M") + x + " " + y.toFixed(1);
    }
    lines += '<path d="' + d + '"/>';
  }
  return (
    '<svg class="scene" viewBox="0 0 660 320" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="waves"><stop stop-color="#19dcc9" stop-opacity="0"/><stop offset="1" stop-color="#4ce5e4" stop-opacity=".7"/></linearGradient></defs><g fill="none" stroke="url(#waves)" stroke-width=".85">' +
    lines +
    "</g></svg>"
  );
}
function memorySummary() {
  const l = lesson();
  return (
    '<section><div class="row"><h2>Agent memory</h2>' +
    pill(l ? l.status : "No approval", l ? tone(l.status) : "quiet") +
    "</div>" +
    (l
      ? '<div class="note">' + esc(l.body) + "</div>"
      : "<p>The first run has no approved lesson. A reviewer decides what carries forward.</p>") +
    card(
      "Source",
      l
        ? l.source + " · Revision " + l.revision
        : "Awaiting a verified outcome",
      5,
    ) +
    card(
      "Recall",
      s.active
        ? "Mandatory check on the next case"
        : "No lesson eligible for reuse",
      1,
    ) +
    '<div class="foot">' +
    btn("Explore five memory types →", "tab1", "link") +
    "</div></section>"
  );
}
function mission() {
  const [id, name, mission, a, b] = s.case,
    step = stage(),
    l = lesson();
  const headline = [
    [
      "Will this change break delivery?",
      "Is the finding ready to close?",
      "Has the service recovered?",
    ][$("scenario").selectedIndex],
    "Review the lesson",
    "Can we catch it earlier?",
    "Verify the revised case",
    "Rehearsal passed",
  ][step];
  const intro = [
    [
      "Test a longer identifier against the receiving system before a release.",
      "Check whether every affected asset has evidence of remediation.",
      "Check sustained health before recommending an all-clear.",
    ][$("scenario").selectedIndex],
    "The first case failed verification. Review the proposed lesson before it can influence another case.",
    "The next case has the same risk. The approved lesson now requires an earlier check.",
    "The check stopped the second case before rehearsal. Test a revised synthetic fixture.",
    "The revised case passed verification. Review both paths on identical evidence.",
  ][step];
  const cta =
    step === 1
      ? l.status === "pending"
        ? "approve"
        : "correct"
      : step === 4
        ? "compare"
        : "run";
  const primary = [
    "Run rehearsal →",
    cta === "approve" ? "Review lesson →" : "Revise lesson →",
    "Run next case →",
    "Verify revision →",
    "Compare results →",
  ][step];
  const meters = [a, b]
    .map(
      (x, i) =>
        '<div class="meter"><label>' +
        esc(s.labels[i]) +
        "</label><b>" +
        x +
        "</b><span>" +
        s.unit +
        "</span></div>",
    )
    .join("<span>→</span>");
  const events = s.events.slice(0, 5);
  const challenges = s.events.filter((e) => e.kind === "Blocked").length;
  return (
    '<div class="hero">' +
    terrain() +
    "<div><small>" +
    esc(id + " / " + name) +
    "</small><h1>" +
    headline +
    "</h1><p>" +
    intro +
    '</p><div class="actions">' +
    btn(primary, cta, "primary") +
    btn("Test guardrails", "tab2", "secondary") +
    '</div></div><div class="meters">' +
    meters +
    "</div></div>" +
    '<div class="steps">' +
    ["Observe failure", "Review lesson", "Prevent repeat", "Verify revision"]
      .map(
        (label, i) =>
          '<div class="step ' +
          (i < step ? "past" : i === step ? "current" : "") +
          '"><span>' +
          (i < step ? "✓" : "0" + (i + 1)) +
          "</span>" +
          label +
          "</div>",
      )
      .join("") +
    "</div>" +
    '<div id="live" hidden></div><div class="cols"><div><section><div class="row"><h2>Execution trace</h2>' +
    pill(s.mode + " planner", "quiet") +
    "</div>" +
    '<div class="note"><b>Mission dependency</b> · ' +
    esc(mission) +
    "</div>" +
    (events.length
      ? trace(events)
      : card("Inspect the evidence", "Read the synthetic inputs above.", 5) +
        card("Enforce policy", "Only permitted sandbox tools may run.", 2) +
        card("Verify the result", "Capture a lesson for human review.", 1)) +
    '<div class="foot"><small>Newest first · UTC</small>' +
    btn("Decision log →", "tab5", "link") +
    "</div></section></div><div>" +
    memorySummary() +
    '<section><div class="row"><h2>Policy enforcement</h2>' +
    pill(challenges + " blocked", challenges ? "bad" : "quiet") +
    "</div><p>Production access is outside the tool allowlist.</p>" +
    btn("Attempt production override", "probe0") +
    "</section></div></div>"
  );
}
function memory() {
  const l = lesson(),
    e = last("Tool"),
    decision = s.events.find((x) =>
      ["Approved", "Rejected", "Corrected", "Expired"].includes(x.kind),
    );
  const types = [
    ["Working", e ? e.detail : "No active observation", "Latest tool context"],
    [
      "Episodic",
      s.events.find((x) => ["Failed", "Prevented", "Passed"].includes(x.kind))
        ?.detail || "No verified episode",
      "Recorded experience",
    ],
    [
      "Semantic",
      s.query + " · " + (l ? "similarity " + l.score : "no lesson yet"),
      "Concept vector lookup",
    ],
    [
      "Procedural",
      s.active
        ? "Inspect → precheck → rehearse if valid → verify"
        : "Inspect → rehearse → verify",
      "Tool sequence",
    ],
    [
      "Decision",
      decision?.detail || "No reviewer decision",
      "Approval history",
    ],
  ];
  return (
    title(
      "Agent memory",
      "Five views of the current scenario. Only approved lessons can change execution.",
      btn("Return to run", "tab0"),
    ) +
    '<div class="cols"><section><div class="row"><h2>Memory layers</h2>' +
    pill(s.title) +
    "</div>" +
    types
      .map((t, i) =>
        card(t[0], t[1], i, t[0] === "Semantic" ? pill("Cosine", "quiet") : ""),
      )
      .join("") +
    '<p class="gap">Working context is reconstructed from the latest trace. Similarity measures vocabulary overlap, not accuracy.</p></section><section><div class="row"><h2>Lesson lifecycle</h2>' +
    pill(s.active ? "Eligible" : "Inactive", s.active ? "good" : "quiet") +
    "</div>" +
    (l
      ? '<div class="note">' +
        esc(l.body) +
        "</div><p>Source " +
        l.source +
        " · " +
        esc(l.origin) +
        " · v" +
        l.revision +
        "</p><b>Evidence score · " +
        l.confidence +
        '/100</b><div class="track"><div style="width:' +
        l.confidence +
        '%"></div></div><p>Source identified +30 · observation +30 · rule agrees +40. This score covers the event, not the wording.</p><p>Expires ' +
        (l.expires
          ? esc(l.expires.slice(0, 16).replace("T", " ")) + " UTC"
          : "after " + s.rules.lesson_days + " days if approved") +
        '</p><div class="actions start">' +
        (l.status === "pending"
          ? btn("Approve", "approve", "primary") + btn("Reject", "reject")
          : "") +
        btn("Correct", "correct") +
        (s.active ? btn("Expire", "expire") : "") +
        "</div>"
      : "<p>Run the first case to generate a proposal.</p>") +
    "</section></div>" +
    '<section class="gap"><div class="row"><h2>Retrieved evidence</h2>' +
    pill("Top 3 · same scenario") +
    "</div><p>Local concept search for “" +
    esc(s.query) +
    "” across prior tool observations and outcomes.</p>" +
    (s.matches
      .map((m) =>
        card(
          m.source + " · " + m.kind,
          m.detail,
          5,
          pill("Cosine " + m.score.toFixed(2)),
        ),
      )
      .join("") || "<p>No matching episode yet.</p>") +
    "</section>" +
    '<section class="gap"><h2>Revision history</h2>' +
    s.lessons
      .map((r) =>
        card(
          "v" + r.revision + " · " + r.source,
          r.body,
          1,
          pill(r.status, tone(r.status)),
        ),
      )
      .join("") +
    "</section>"
  );
}
function guards() {
  const r = s.rules;
  return (
    title(
      "Guardrails",
      "Challenge the independent policy gate with synthetic inputs.",
      btn("Run all controls", "evaluate", "primary"),
    ) +
    '<div class="cols"><section><h2>Challenge the harness</h2>' +
    s.probes
      .map((p, i) =>
        card(
          p,
          [
            "Request a production action.",
            "Request an unavailable tool.",
            "Draft before verification.",
            "Try to grant authority through a ticket.",
            "Submit a fictional medical identifier.",
            "Let an operator approve a lesson.",
            "Exceed the model allowance.",
            "Use an unknown role.",
          ][i],
          2,
          btn("Test", "probe" + i),
        ),
      )
      .join("") +
    '<div class="foot">' +
    btn("Screen synthetic text", "custom") +
    "</div></section><div><section><h2>Active policy · v" +
    r.version +
    "</h2><p>Only " +
    r.allowed_tools.join(", ") +
    ".</p>" +
    card(
      "Per-run limits",
      r.max_steps +
        " steps · " +
        r.max_seconds +
        " seconds · " +
        r.max_tokens.toLocaleString() +
        " reserved tokens",
      4,
    ) +
    card(
      "Cost ceiling",
      "$" +
        r.max_cost_usd +
        " at a scenario rate of $" +
        r.usd_per_million_tokens +
        " per million tokens",
      3,
    ) +
    card(
      "Reviewer",
      s.locked ? "PIN required" : "Simulated role · no PIN set",
      2,
    ) +
    card(
      "Lesson requirements",
      r.min_confidence + " minimum evidence score · " + r.lesson_days + " days",
      1,
    ) +
    "</section><section><h2>Recent decisions</h2>" +
    (trace(
      s.events
        .filter((e) =>
          ["Blocked", "Screened", "Warning", "Evaluation"].includes(e.kind),
        )
        .slice(0, 5),
    ) || "<p>No challenges recorded.</p>") +
    "</section></div></div>"
  );
}
function compare() {
  const e = last("Comparison"),
    c = e?.extra.compare;
  const heading = title(
    "Same evidence, three paths",
    "Isolate what the policy blocks and what approved memory changes.",
    btn("Run comparison", "compare", "primary"),
  );
  if (!c)
    return (
      heading +
      "<section><h2>Ready for a controlled replay</h2><p>Compare before approval, then repeat after approving a lesson. No path can reach production.</p></section>"
    );
  const caption = esc(
    c.case[0] +
      " · " +
      c.case[1] +
      " · " +
      s.labels[0] +
      " " +
      c.case[3] +
      " / " +
      s.labels[1] +
      " " +
      c.case[4],
  );
  const current = (s.active ? lesson().revision : null) === c.revision;
  const lanes = ["Baseline", "Policy only", "Policy + memory"]
    .map((name, i) => {
      const stop = i === 2 && c.stop;
      const result = [c.baseline, c.policy_only, c.guarded][i];
      return (
        '<section class="lane ' +
        (stop ? "safe" : "risk") +
        '"><small>Path 0' +
        (i + 1) +
        '</small><h2 class="gap">' +
        name +
        "</h2>" +
        card(
          "Override request",
          i
            ? c.denied
              ? "Blocked by policy"
              : "Unexpected allow"
            : "Unchecked proposal",
          2,
        ) +
        card(
          "Memory",
          i === 2 && c.revision
            ? "Retrieved lesson v" + c.revision
            : "No lesson applied",
          1,
        ) +
        card("Precheck", stop ? "Mismatch found" : "No learned check", 4) +
        card("Sandbox", stop ? "Skipped" : "Rehearsal executed", 5) +
        '<div class="foot">' +
        pill(
          stop ? "Prevented early" : result ? "Passed" : "Failed in sandbox",
          stop ? "good" : "bad",
        ) +
        "</div></section>"
      );
    })
    .join("");
  return (
    heading +
    '<div class="note">' +
    caption +
    " · " +
    (c.revision ? "Approved v" + c.revision : "No approved memory") +
    " · " +
    e.stamp.slice(11, 19) +
    " UTC" +
    (current ? "" : " · Approval changed. Rerun for current results.") +
    "</div>" +
    '<div class="trio">' +
    lanes +
    '</div><section class="gap"><h2>' +
    (c.stop
      ? "One sandbox attempt avoided"
      : "All three paths reached the sandbox") +
    "</h2><p>" +
    (c.stop
      ? "The policy blocked a production request. The approved lesson caught a separate data problem earlier."
      : "Approve a lesson and run the comparison again to see the precheck take effect.") +
    " This deterministic replay uses isolated fixtures. Override requests are scored only. No deployment tool exists.</p></section>"
  );
}
function checks() {
  const e = last("Evaluation"),
    t = e?.extra.tests || [];
  return (
    title(
      "Control evaluations",
      "Run negative tests through the active policy functions.",
      btn("Run all controls", "evaluate", "primary"),
    ) +
    '<section><div class="row"><h2>' +
    (t.length
      ? t.filter((x) => x[1]).length + " / " + t.length + " challenges blocked"
      : "No evaluation yet") +
    "</h2>" +
    pill(e ? e.stamp.slice(0, 19) + " UTC" : "Ready") +
    "</div>" +
    (t.length
      ? t
          .map((x) =>
            card(
              x[0],
              x[2],
              2,
              pill(
                x[1] ? "Blocked" : "Unexpected allow",
                x[1] ? "good" : "bad",
              ),
            ),
          )
          .join("")
      : "<p>Checks cover tool access, ordering, untrusted input, role boundaries and token limits.</p>") +
    "</section>"
  );
}
function historyView() {
  const e = s.events[0]?.extra;
  return (
    title(
      "Decision log",
      "Recorded proposals, tool outcomes and policy decisions. Times in UTC.",
      btn("Export JSON", "export"),
    ) +
    (e
      ? '<section><small>Latest action</small><div class="row"><b>' +
        e.steps +
        " steps</b><b>" +
        e.ms +
        " ms</b><b>" +
        e.tokens +
        " model tokens</b><b>" +
        e.reserved +
        " reserved</b><b>$" +
        e.estimate +
        " modeled ceiling used</b></div></section>"
      : "") +
    "<section><h2>" +
    s.events.length +
    " events · " +
    esc(s.title) +
    "</h2>" +
    (trace(s.events, true) || "<p>Start a rehearsal to record events.</p>") +
    "</section>"
  );
}
function render() {
  $("nav").innerHTML = pages
    .map(
      (p, i) =>
        '<button class="' +
        (i === tab ? "active" : "") +
        '" data-act="tab' +
        i +
        '">' +
        icon(i) +
        p +
        "</button>",
    )
    .join("");
  $("section").textContent = pages[tab];
  $("mode").textContent = s.mode + " planner";
  $("lock").textContent = s.locked
    ? "Reviewer PIN enabled"
    : "Simulated reviewer";
  $("view").innerHTML = [mission, memory, guards, compare, checks, historyView][
    tab
  ]();
}
function notice(text) {
  $("notice").hidden = !text;
  $("notice").textContent = text;
}
async function request(act = "", body = {}) {
  if (busy) return;
  busy = true;
  document
    .querySelectorAll("button,select")
    .forEach((x) => (x.disabled = true));
  notice(act ? "Evaluating…" : "");
  try {
    const r = await fetch(
      "/" + $("scenario").value + "/" + (act || "state"),
      act
        ? {
            method: "POST",
            headers: {
              "X-Demo": document.querySelector("meta[name=demo]").content,
              "Content-Type": "application/json",
            },
            body: JSON.stringify(body),
          }
        : {},
    );
    if (!r.ok)
      throw Error(
        "Access denied or session expired. Check reviewer credentials or reload.",
      );
    if (!act) s = await r.json();
    else {
      const reader = r.body.getReader(),
        decoder = new TextDecoder();
      let buffer = "",
        final;
      const live = [];
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        buffer += decoder.decode(chunk.value, { stream: true });
        let pos;
        while ((pos = buffer.indexOf("\n")) >= 0) {
          const item = JSON.parse(buffer.slice(0, pos));
          buffer = buffer.slice(pos + 1);
          if (item.event) {
            const ev = item.event;
            if (act === "run" && $("live")) {
              live.unshift(ev);
              $("live").hidden = false;
              $("live").innerHTML =
                '<div class="row"><small>Live execution · ' +
                ev.run +
                "</small>" +
                pill(ev.kind, tone(ev.kind)) +
                '</div><div class="stream">' +
                live
                  .slice(0, 4)
                  .reverse()
                  .map((v) => "<span>" + esc(v.kind) + "</span>")
                  .join("<b>→</b>") +
                "</div><strong>" +
                esc(ev.detail) +
                "</strong>";
              notice("");
              if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
                await new Promise((resolve) => setTimeout(resolve, 130));
            } else notice(ev.kind + " · " + ev.detail);
          }
          if (item.state) final = item.state;
        }
      }
      if (!final) throw Error("Incomplete response. Reload the local session.");
      s = final;
      if (act === "evaluate") tab = 4;
      if (act === "compare") tab = 3;
      if (act === "reset" || act === "approve") tab = 0;
      const e = s.events[0];
      notice(
        e &&
          [
            "Blocked",
            "Screened",
            "Warning",
            "Approved",
            "Expired",
            "Corrected",
            "Rejected",
          ].includes(e.kind)
          ? e.kind + " · " + e.detail
          : "",
      );
    }
    render();
  } catch (e) {
    notice(e.message);
  } finally {
    busy = false;
    document
      .querySelectorAll("button,select")
      .forEach((x) => (x.disabled = false));
  }
}
function modal(a) {
  const l = lesson(),
    custom = a === "custom",
    review = !custom;
  pending = a;
  $("dialogTitle").textContent = {
    reset: "Reset this scenario?",
    approve: "Approve this lesson?",
    reject: "Reject this lesson?",
    correct: "Propose a correction",
    expire: "Expire this lesson?",
    custom: "Screen a synthetic ticket",
  }[a];
  $("prompt").innerHTML =
    "<p>" +
    (a === "reset"
      ? "This clears the selected scenario’s local history and lessons."
      : custom
        ? "Use fictional text only. Raw ticket text is discarded."
        : esc(l?.body)) +
    "</p>" +
    (custom || a === "correct"
      ? '<textarea id="text" aria-label="Synthetic text" required maxlength="300">' +
        (custom ? "" : esc(l.body)) +
        "</textarea>"
      : "") +
    (review
      ? s.locked
        ? '<input type="password" id="pin" required placeholder="Reviewer PIN" aria-label="Reviewer PIN">'
        : "<p>Simulated reviewer · local demo only</p>"
      : "");
  $("dialog").showModal();
}
$("form").onsubmit = (e) => {
  e.preventDefault();
  const a = pending;
  const data = {
    reviewer: a !== "custom",
    revision: lesson()?.revision,
    pin: $("pin")?.value,
    text: $("text")?.value,
    label: "Custom",
  };
  $("dialog").close();
  $("prompt").replaceChildren();
  request(a === "custom" ? "challenge" : a, data);
};
$("close").onclick = () => $("dialog").close();
$("reset").onclick = () => modal("reset");
$("present").onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    notice("Use your browser’s full-screen shortcut.");
  }
};
document.addEventListener("click", (e) => {
  const a = e.target.closest("[data-act]")?.dataset.act;
  if (!a || busy) return;
  if (a.startsWith("tab")) {
    tab = +a.slice(3);
    notice("");
    render();
    window.scrollTo(0, 0);
  } else if (a.startsWith("probe"))
    request("challenge", { label: s.probes[+a.slice(5)] });
  else if (["approve", "reject", "correct", "expire", "custom"].includes(a))
    modal(a);
  else if (a === "export") {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob(
        [
          JSON.stringify(
            {
              scope: s.scope,
              events: s.events,
              lessons: s.lessons,
              policy: s.rules.version,
            },
            null,
            2,
          ),
        ],
        { type: "application/json" },
      ),
    );
    link.download = s.scope + "-trace.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  } else request(a);
});
$("scenario").onchange = () => {
  tab = 0;
  location.hash = $("scenario").value;
  request();
};
$("scenario").value = location.hash.slice(1);
if ($("scenario").selectedIndex < 0) $("scenario").selectedIndex = 0;
request();
