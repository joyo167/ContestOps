import { useState } from "react";
import { ArrowLeft, ArrowRight, Plus } from "lucide-react";
import type { Models } from "./client";
import type { Panel, Send, Data } from "./operations";
import { Timing } from "./trace";
import { Impact } from "./impact";
import { Empty, minutes } from "./ui";

type Case = Models["Case"];
type File = Models["EvidenceFile"];
type Proposal = Models["ProposalView"];
const scope = (c: Case) => ({ case_id: c.id, version: c.version });
const matches = (text: string, q: string) =>
  text.toLowerCase().includes(q.toLowerCase().trim());
const severity: Models["Severity"][] = ["High", "Medium", "Low"];

export function Cases({ data, send }: Panel) {
  const [key, open] = useState("");
  const [q, search] = useState("");
  const [state, filter] = useState("");
  const [create, toggle] = useState(false);
  const selected = data.cases.find((c) => c.id === key);
  const rows = data.cases.filter(
    (c) =>
      (!state || c.state === state) &&
      matches([c.id, c.title, c.problem, c.severity, c.setter].join(" "), q),
  );
  if (selected)
    return (
      <div className="stack">
        <div>
          <button className="bare" onClick={() => open("")}>
            <ArrowLeft /> All incidents
          </button>
        </div>
        <CaseView key={selected.id} item={selected} data={data} send={send} />
      </div>
    );
  return (
    <div className="stack">
      <div className="tools">
        <input
          aria-label="Search incidents"
          type="search"
          placeholder="Search title, severity or setter"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Filter lifecycle"
          value={state}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">All states</option>
          {[...new Set(data.cases.map((c) => c.state))].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        {data.authority === "director" && (
          <button className="primary" onClick={() => toggle(!create)}>
            <Plus />
            {create ? "Cancel" : "New incident"}
          </button>
        )}
      </div>
      {create && (
        <section>
          <form
            className="opform"
            onSubmit={async (e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              const res = await send({
                action: "create",
                problem: String(f.get("problem")),
                title: String(f.get("title")),
                severity: f.get("severity") as Models["Severity"],
              });
              if (res) {
                toggle(false);
                open(res.id);
              }
            }}
          >
            <label>
              Incident title
              <input name="title" required minLength={3} maxLength={120} />
            </label>
            <label>
              Problem
              <select name="problem">
                {data.problems.map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
            </label>
            <label>
              Severity
              <select name="severity">
                {severity.map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
            </label>
            <button>Create incident</button>
          </form>
        </section>
      )}
      {!rows.length ? (
        <Empty>No matching incidents.</Empty>
      ) : (
        <section className="opList">
          {rows.map((c) => (
            <button key={c.id} onClick={() => open(c.id)}>
              <span className="letter">{c.problem}</span>
              <strong>
                {c.title}
                <small>
                  {c.setter || "Unassigned"} · v{c.version}
                </small>
              </strong>
              <span className={c.severity}>{c.severity}</span>
              <span>{c.state}</span>
              <ArrowRight />
            </button>
          ))}
        </section>
      )}
    </div>
  );
}
function CaseView({ item: c, data, send }: Panel & { item: Case }) {
  const director = data.authority === "director";
  const staff = director || data.authority === "setter";
  const file = data.files.find(
    (f) =>
      f.case_id === c.id &&
      f.version === c.version &&
      f.snapshot === data.snapshot,
  );
  const related = data.proposals.filter((p) => p.case_id === c.id);
  const reports = data.reports.filter((r) => r.problem === c.problem);
  const job = data.jobs.find((j) => j.case_id === c.id);
  const edit = (
    action: Models["Edit"]["action"],
    value: string,
    rationale?: string,
  ) => send({ ...scope(c), action, value, rationale });
  return (
    <>
      <section>
        <div className="sectionTitle">
          <h2>{c.title}</h2>
          <span className="mono">
            Problem {c.problem} · v{c.version} · {c.severity}
          </span>
        </div>
        <p>
          <strong>{c.state}</strong> · {c.setter || "Unassigned"} ·{" "}
          {c.source || "No source attached"}
        </p>
        {director && (
          <>
            <div className="tools">
              <select
                aria-label="Assign setter"
                value={c.setter || ""}
                onChange={(e) => edit("assign", e.target.value)}
              >
                <option value="" disabled>
                  Assign setter
                </option>
                {data.setters[c.problem]?.map((u) => (
                  <option key={u}>{u}</option>
                ))}
              </select>
              <select
                aria-label="Attach evidence"
                value={c.source || ""}
                onChange={(e) => edit("attach", e.target.value)}
              >
                <option value="" disabled>
                  Attach evidence
                </option>
                {data.sources
                  .filter((x) => x.problem === c.problem)
                  .map((x) => (
                    <option key={x.incident} value={x.incident}>
                      {x.title} · v{x.version}
                    </option>
                  ))}
              </select>
              <select
                aria-label="Severity"
                value={c.severity}
                onChange={(e) => edit("severity", e.target.value)}
              >
                {severity.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </div>
            <form
              key={c.state}
              className="tools"
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                void edit(
                  "transition",
                  String(f.get("state")),
                  String(f.get("why") || ""),
                );
              }}
            >
              <select aria-label="Next state" name="state">
                {data.transitions[c.state].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
              {data.transitions[c.state].includes("Reopened") && (
                <input
                  aria-label="Reopening rationale"
                  placeholder="Reason to reopen"
                  required
                  minLength={8}
                  maxLength={1200}
                  name="why"
                />
              )}
              <button>Change state</button>
            </form>
            <details>
              <summary>
                Complaint links ·{" "}
                {reports.filter((r) => r.links.includes(c.id)).length} linked
              </summary>
              {!reports.length && <p>No reports on this problem.</p>}
              {reports.map((r) => (
                <article key={r.id}>
                  <h3>{r.subject}</h3>
                  <p>{r.description}</p>
                  <small>
                    {r.id.slice(0, 8)} · {r.attempt || "General"}{" "}
                  </small>
                  <button
                    onClick={() =>
                      edit(r.links.includes(c.id) ? "unlink" : "link", r.id)
                    }
                  >
                    {r.links.includes(c.id) ? "Unlink" : "Link report"}
                  </button>
                </article>
              ))}
            </details>
          </>
        )}
      </section>
      <section>
        <div className="sectionTitle">
          <h2>Investigation</h2>
          <small>Snapshot {data.snapshot.slice(0, 12)}</small>
        </div>
        {staff && c.state === "Investigating" && c.source && !file && (
          <button
            className="primary"
            disabled={
              job?.kind === "investigation" &&
              ["Queued", "Running", "Retry scheduled"].includes(job.status)
            }
            onClick={() => send({ ...scope(c), action: "investigate" })}
          >
            Prepare investigation
          </button>
        )}
        {job && (
          <p role="status">
            {job.kind} · {job.status} {job.failure}
          </p>
        )}
        {!file && (
          <p>
            No current evidence file. A director must attach a source and move
            this incident to Investigating.
          </p>
        )}
        {file && <Evidence file={file} />}
        {file &&
          !file.blocked &&
          data.authority === "setter" &&
          c.state === "Investigating" && (
            <form
              className="opform"
              onSubmit={async (e) => {
                e.preventDefault();
                const form = e.currentTarget;
                if (
                  await send({
                    ...scope(c),
                    action: "propose",
                    evidence: file.id,
                    statement: file.statement,
                    snapshot: file.snapshot,
                    candidates: file.candidates,
                    rationale: String(new FormData(form).get("reason")),
                  })
                )
                  form.reset();
              }}
            >
              <label>
                Correction rationale
                <textarea
                  name="reason"
                  minLength={8}
                  maxLength={3000}
                  required
                />
              </label>
              <button>Propose complete fixture</button>
            </form>
          )}
        {staff && (
          <form
            className="tools"
            onSubmit={async (e) => {
              e.preventDefault();
              const form = e.currentTarget;
              if (await edit("note", String(new FormData(form).get("note"))))
                form.reset();
            }}
          >
            <input
              name="note"
              placeholder="Add an internal note"
              aria-label="Internal note"
              maxLength={1500}
              required
            />
            <button>Add note</button>
          </form>
        )}
      </section>
      {related.map((p) => (
        <section key={p.id}>
          <h2>Correction · {p.id.slice(0, 8)}</h2>
          <p>
            {p.author} · {p.rationale}
          </p>
          <p>
            {p.state || "Proposed"}
            {p.report && " · " + p.report.moves + " rank movements"}
          </p>
          {file?.id !== p.evidence ? (
            <span className="danger">Superseded evidence</span>
          ) : (
            p.author === data.login &&
            c.state === "Investigating" &&
            (!p.review || p.state === "Calculated") && (
              <button
                className="primary"
                onClick={() =>
                  send({
                    ...scope(c),
                    proposal: p.id,
                    action: p.review ? "submit" : "simulate",
                  })
                }
              >
                {p.review ? "Submit for review" : "Request simulation"}
              </button>
            )
          )}
        </section>
      ))}
      <Timeline events={data.history.filter((x) => x.case_id === c.id)} />
    </>
  );
}
function Evidence({ file: f }: { file: File }) {
  const candidates = new Map(f.candidates.map((o) => [o.attempt, o.verdict]));
  return (
    <>
      <h3>Statement v{f.statement}</h3>
      <p>{f.rule}</p>
      {f.trace && <Timing trace={f.trace} />}
      <p>
        Synthetic fixture · {f.candidates.length} / {f.attempts.length}{" "}
        candidates · Evidence {f.id.slice(0, 8)}
      </p>
      {f.blocked && <p className="warning">Blocked · {f.blocked}</p>}
      <div
        className="scroll"
        role="region"
        tabIndex={0}
        aria-label="Frozen evidence"
      >
        <table>
          <thead>
            <tr>
              {[
                "Attempt",
                "Participant",
                "Time",
                "Revision",
                "Event",
                "Original",
                "Candidate",
              ].map((l) => (
                <th key={l}>{l}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {f.attempts.map((a) => (
              <tr key={a.attempt}>
                <td>{a.attempt}</td>
                <td>{a.participant}</td>
                <td>{minutes(a.elapsed_us)} min</td>
                <td>{a.revision}</td>
                <td>{a.event}</td>
                <td>{a.verdict}</td>
                <td
                  className={
                    candidates.get(a.attempt) !== a.verdict ? "danger" : ""
                  }
                >
                  {candidates.get(a.attempt) || "Missing"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export function Reviews({ data, send }: Panel) {
  const [filter, set] = useState("Pending");
  const [id, open] = useState("");
  const selected = data.proposals.find((p) => p.id === id);
  const rows = data.proposals.filter(
    (p) => p.review && (!filter || p.state === filter),
  );
  if (selected) {
    const c = data.cases.find((x) => x.id === selected.case_id)!;
    const file = data.files.find((x) => x.id === selected.evidence)!;
    const stale =
      file.snapshot !== data.snapshot ||
      file.version !== c.version ||
      file.blocked;
    return (
      <div className="stack">
        <div>
          <button className="bare" onClick={() => open("")}>
            <ArrowLeft /> Review queue
          </button>
        </div>
        <section>
          <div className="sectionTitle">
            <h2>{c.title}</h2>
            <strong>{selected.state}</strong>
          </div>
          <small>
            Problem {c.problem} · {selected.author} · Snapshot{" "}
            {file.snapshot.slice(0, 12)} · {stale ? "Superseded" : "Current"}
          </small>
          <p>{selected.rationale}</p>
          <p>
            Active private version · {selected.active?.slice(0, 8) || "None"}
          </p>
          <Evidence file={file} />
        </section>
        {selected.result && <Impact result={selected.result} />}
        {selected.decision && (
          <section>
            <h2>Director rationale</h2>
            <p>{selected.decision}</p>
          </section>
        )}
        {selected.state === "Pending" &&
          (stale || c.state !== "Ready for review" ? (
            <div className="warning">
              Blocked · Evidence or incident version changed. Prepare fresh
              evidence.
            </div>
          ) : (
            data.authority === "director" && (
              <Decision
                key={selected.review}
                send={send}
                item={c}
                proposal={selected}
              />
            )
          ))}
        <Timeline events={data.history.filter((x) => x.case_id === c.id)} />
      </div>
    );
  }
  return (
    <div className="stack">
      <div>
        <select
          aria-label="Review status"
          value={filter}
          onChange={(e) => set(e.target.value)}
        >
          <option value="">All simulations</option>
          {["Pending", "Approved", "Rejected", "More evidence"].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </div>
      {!rows.length ? (
        <Empty>No matching reviews.</Empty>
      ) : (
        <section className="opList">
          {rows.map((p) => (
            <button key={p.id} onClick={() => open(p.id)}>
              <strong>
                {data.cases.find((c) => c.id === p.case_id)?.title}
                <small>
                  {p.author} · {p.id.slice(0, 8)}
                </small>
              </strong>
              <span>{p.state}</span>
              <ArrowRight />
            </button>
          ))}
        </section>
      )}
    </div>
  );
}

function Decision({
  send,
  item,
  proposal: p,
}: {
  send: Send;
  item: Case;
  proposal: Proposal;
}) {
  const [decision, set] = useState<"approve" | "reject" | "request_evidence">(
    "request_evidence",
  );
  const [expected] = useState(p.active);
  const [confirm, ask] = useState(false);
  const [why, write] = useState("");
  return (
    <section>
      <h2>Director decision</h2>
      <p>
        This changes only the private simulator. Official standings remain
        unchanged.
      </p>
      {expected !== p.active ? (
        <div role="alert">Active version changed. Reopen this review.</div>
      ) : (
        <form
          className="opform"
          onSubmit={(e) => {
            e.preventDefault();
            if (!confirm) {
              ask(true);
              return;
            }
            void send({
              ...scope(item),
              action: decision,
              proposal: p.id,
              review: p.review!,
              expected_active: expected,
              rationale: why,
            });
          }}
        >
          <label>
            Action
            <select
              value={decision}
              onChange={(e) => {
                ask(false);
                set(e.target.value as typeof decision);
              }}
            >
              <option value="request_evidence">
                Request additional evidence
              </option>
              <option value="approve">Approve private simulation</option>
              <option value="reject">Reject simulation</option>
            </select>
          </label>
          <label>
            Decision rationale
            <textarea
              value={why}
              onChange={(e) => {
                ask(false);
                write(e.target.value);
              }}
              minLength={8}
              required
              maxLength={3000}
            />
          </label>
          {confirm && (
            <div className="warning">
              Confirm this decision for review {p.review?.slice(0, 8)}. A
              terminal decision cannot be changed.
            </div>
          )}
          <button className="primary">
            {confirm ? "Confirm decision" : "Review decision"}
          </button>
          {confirm && (
            <button type="button" onClick={() => ask(false)}>
              Cancel
            </button>
          )}
        </form>
      )}
    </section>
  );
}

export function Timeline({ events }: { events: Data["history"] }) {
  const [q, search] = useState("");
  const [filter, choose] = useState("");
  const rows = events.filter(
    (e) => (!filter || filter === e.action) && matches(JSON.stringify(e), q),
  );
  return (
    <section>
      <div className="tools">
        <h2>Timeline</h2>
        <input
          type="search"
          aria-label="Search history"
          placeholder="Actor, case or event"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Filter history"
          value={filter}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All events</option>
          {[...new Set(events.map((e) => e.action))].map((a) => (
            <option key={a}>{a}</option>
          ))}
        </select>
      </div>
      {!rows.length && <p>No matching events.</p>}
      {rows.map((e) => (
        <details key={e.seq}>
          <summary>
            <small>
              #{e.seq} · {new Date(e.created).toLocaleString()}
            </small>{" "}
            <strong>{e.action}</strong> · {e.actor}
          </summary>
          <p>{e.rationale || String(e.after_state.value ?? "")}</p>
          <small>
            Resource {e.resource} · Request {e.correlation} · Snapshot{" "}
            {e.snapshot}
          </small>
          <pre>
            {JSON.stringify(
              { before: e.before_state, after: e.after_state },
              null,
              2,
            )}
          </pre>
        </details>
      ))}
    </section>
  );
}
