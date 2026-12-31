import { useState } from "react";
import {
  Play,
  RotateCcw,
  Search,
  Save,
  Trash2,
  LockKeyhole,
} from "lucide-react";
import { useMutation } from "@tanstack/react-query";
import { runScenario, type Models } from "./client";
import { Impact, Pages, type Feedback } from "./impact";
import { minutes } from "./ui";

type Attempt = Models["Submission"];
type Override = Models["Override"];
type Verdict = Override["verdict"];
type Saved = { name: string; overrides: Override[] };
type Edits = Map<string, Verdict>;
type Calculation = { result: Models["ScenarioResult"]; feedback: Feedback };

export function Editor({
  rows,
  edits,
  change,
}: {
  rows: Attempt[];
  edits: Edits;
  change: (next: Edits) => void;
}) {
  const [q, search] = useState("");
  const [filter, choose] = useState("");
  const [checked, select] = useState<string[]>([]);
  const [start, set] = useState(0);
  const filtered = rows.filter(
    (a) =>
      (!filter || filter === a.verdict) &&
      [a.attempt, a.participant].some((v) =>
        v.toLowerCase().includes(q.toLowerCase().trim()),
      ),
  );
  const size = 8;
  const visible = filtered.slice(start, start + size);
  function apply(attempts: Attempt[], v?: Verdict) {
    const next = new Map(edits);
    for (const a of attempts) {
      if (!v || v === a.verdict) next.delete(a.attempt);
      else next.set(a.attempt, v);
    }
    change(next);
  }
  function bulk(v?: Verdict) {
    apply(
      filtered.filter((a) => checked.includes(a.attempt)),
      v,
    );
    select([]);
  }
  function resetFilter() {
    set(0);
    select([]);
  }
  return (
    <>
      <div className="tools">
        <h3>Submissions</h3>
        <label className="search">
          <Search />
          <input
            aria-label="Find submissions"
            type="search"
            placeholder="Participant or submission ID"
            value={q}
            onChange={(e) => {
              search(e.target.value);
              resetFilter();
            }}
          />
        </label>
        <select
          aria-label="Original verdict"
          value={filter}
          onChange={(e) => {
            choose(e.target.value);
            resetFilter();
          }}
        >
          <option value="">All verdicts</option>
          <option value="AC">Original AC</option>
          <option value="WA">Original WA</option>
        </select>
      </div>
      {checked.length > 0 && (
        <div className="tools selection">
          <strong>{checked.length} selected</strong>
          <button onClick={() => bulk("AC")}>Set AC</button>
          <button onClick={() => bulk("WA")}>Set WA</button>
          <button onClick={() => bulk()}>Restore selected</button>
          <button className="bare" onClick={() => select([])}>
            Deselect all
          </button>
        </div>
      )}
      <div
        className="scroll"
        role="region"
        aria-label="Verdict editor"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              <th>
                <input
                  type="checkbox"
                  aria-label={
                    "Select all " + filtered.length + " matching submissions"
                  }
                  disabled={!filtered.length}
                  checked={
                    !!filtered.length && checked.length === filtered.length
                  }
                  onChange={(e) =>
                    select(
                      e.target.checked ? filtered.map((a) => a.attempt) : [],
                    )
                  }
                />
              </th>
              <th>ID</th>
              <th>Participant</th>
              <th>Problem</th>
              <th>Time</th>
              <th>Original</th>
              <th>
                <span className="wide">Hypothetical</span>
                <span className="narrow">Trial</span>
              </th>
              <th>Change</th>
              <th aria-label="Restore">
                <span className="wide">Restore</span>
                <span className="narrow">
                  <RotateCcw />
                </span>
              </th>
            </tr>
          </thead>
          <tbody>
            {visible.map((a) => {
              const id = a.attempt;
              const edited = edits.has(id);
              return (
                <tr key={id} className={edited ? "modified" : ""}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={"Select " + id}
                      checked={checked.includes(id)}
                      onChange={(e) =>
                        select(
                          e.target.checked
                            ? [...checked, id]
                            : checked.filter((x) => x !== id),
                        )
                      }
                    />
                  </td>
                  <td title={"Revision " + a.revision + " · " + a.event}>
                    {id}
                  </td>
                  <th scope="row">
                    {a.participant}
                    <small className="narrow">
                      {id} · {a.problem}
                      <br />
                      {minutes(a.elapsed_us)} min{edited && " · Edited"}
                    </small>
                  </th>
                  <td>{a.problem}</td>
                  <td>{minutes(a.elapsed_us)} min</td>
                  <td>{a.verdict}</td>
                  <td>
                    <select
                      aria-label={"Hypothetical verdict for " + id}
                      value={edits.get(id) ?? a.verdict}
                      onChange={(e) =>
                        apply([a], e.target.value === "AC" ? "AC" : "WA")
                      }
                    >
                      <option>AC</option>
                      <option>WA</option>
                    </select>
                  </td>
                  <td>{edited ? "Edited" : "—"}</td>
                  <td>
                    <button
                      className="icon"
                      disabled={!edited}
                      aria-label={"Restore " + id}
                      onClick={() => apply([a])}
                    >
                      <RotateCcw />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {!filtered.length && (
          <p>No matching submissions. Try a different ID or verdict.</p>
        )}
      </div>
      <Pages
        start={start}
        total={filtered.length}
        size={size}
        set={set}
        label="submissions"
      />
    </>
  );
}

function readSaved(key: string): Saved[] {
  try {
    const items = JSON.parse(sessionStorage.getItem(key) ?? "[]") as Saved[];
    return items.filter(
      (x) => typeof x.name === "string" && Array.isArray(x.overrides),
    );
  } catch {
    return [];
  }
}

export function Scenario({
  ev,
  contest,
}: {
  ev: Models["Evidence"];
  contest: string;
}) {
  const { attempts: rows, case: incident } = ev;
  const scope = {
    contest,
    snapshot: ev.snapshot.snapshot,
    incident: incident.incident,
    problem: incident.problem,
  };
  const key = "contestops.scenarios.v1." + JSON.stringify(scope);
  const [saved, store] = useState(() => readSaved(key));
  const [message, notify] = useState("");
  const [name, rename] = useState("");
  const [source, compare] = useState("");
  const [edits, set] = useState<Edits>(new Map());
  const [generation, resetEditor] = useState(0);
  const [last, remember] = useState<Calculation>();
  const [outdated, mark] = useState(false);
  const overrides = rows.flatMap((a) => {
    const verdict = edits.get(a.attempt);
    return verdict
      ? [{ attempt: a.attempt, revision: a.revision, event: a.event, verdict }]
      : [];
  });
  const ac = overrides.filter((o) => o.verdict === "AC").length;
  const reference = saved.find((s) => s.name === source);
  const existing = saved.find((s) => s.name === name.trim());
  const selected =
    existing && JSON.stringify(existing.overrides) === JSON.stringify(overrides)
      ? existing
      : undefined;
  const conflict =
    (existing && !selected) || name.trim().toLowerCase() === "original";
  const blocked =
    !rows.length ||
    incident.affected !== rows.length ||
    rows.some((a) => !["AC", "WA"].includes(a.verdict))
      ? "Incomplete baseline"
      : !ev.trace
        ? "Missing trace evidence"
        : incident.ambiguous
          ? "Ambiguous statement"
          : "";
  const run = useMutation({
    mutationFn: async () => {
      const result = await runScenario({
        ...scope,
        overrides,
        reference: reference
          ? { ...scope, overrides: reference.overrides }
          : null,
      });
      const previous = last?.result;
      const identical =
        previous?.scenario === result.scenario &&
        previous.reference === result.reference &&
        JSON.stringify(previous.changes) === JSON.stringify(result.changes);
      return {
        result,
        feedback: {
          ms: result.calculation_ms,
          identical,
          from: reference?.name || "Original",
          to: name.trim() || "Current scenario",
        },
      };
    },
    onSuccess: (data) => {
      remember(data);
      mark(false);
    },
    onError: () => mark(true),
  });
  function invalidate() {
    mark(!!last);
    run.reset();
    notify("");
  }
  function change(next: Edits) {
    if (selected) rename("");
    set(next);
    invalidate();
  }
  function load(item?: Saved) {
    set(new Map(item?.overrides.map((o) => [o.attempt, o.verdict])));
    rename(item?.name || "");
    resetEditor(generation + 1);
    invalidate();
  }
  function persist(next: Saved[], note: string) {
    try {
      sessionStorage.setItem(key, JSON.stringify(next));
      store(next);
      notify(note);
      return true;
    } catch {
      notify("Session storage unavailable. Your edits are still here.");
      return false;
    }
  }
  function remove() {
    if (!selected) return;
    if (
      persist(
        saved.filter((s) => s !== selected),
        "Deleted " + selected.name + " from this tab.",
      )
    ) {
      if (selected.name === source) {
        compare("");
        mark(!!last);
      }
      rename("");
    }
  }
  const total = rows.length;
  return (
    <div className="stack">
      <section className="builder">
        <div className="sectionTitle">
          <h2>Verdict workspace</h2>
          <span className="mono">
            <LockKeyhole /> Private · Hypothetical only
          </span>
        </div>
        <div className="baseline">
          <span title={scope.snapshot}>
            Frozen snapshot <b>{scope.snapshot.slice(0, 12)}</b> · Epoch{" "}
            {ev.snapshot.epoch}
          </span>
          <strong className={blocked ? "loss" : "gain"}>
            {blocked || "Valid scenario"}
          </strong>
        </div>
        <div className="scenarioSummary" aria-live="polite">
          {Object.entries({
            Affected: total,
            Edited: overrides.length,
            "AC → WA": overrides.length - ac,
            "WA → AC": ac,
            Unchanged: total - overrides.length,
            Coverage:
              (blocked === "Incomplete baseline" ? 0 : total) + " / " + total,
          }).map(([label, value]) => (
            <div key={label}>
              {label}
              <b>{value}</b>
            </div>
          ))}
        </div>
        <fieldset disabled={run.isPending || !!blocked}>
          <Editor key={generation} rows={rows} edits={edits} change={change} />
          <div className="tools session">
            <label className="search">
              <input
                maxLength={48}
                aria-label="Scenario name"
                value={name}
                placeholder="Name this scenario"
                onChange={(e) => {
                  rename(e.target.value);
                  notify("");
                }}
              />
            </label>
            <button
              disabled={!name.trim() || !!existing || conflict}
              onClick={() =>
                persist(
                  [...saved, { name: name.trim(), overrides }],
                  "Saved in this tab only.",
                )
              }
            >
              <Save />
              Save scenario
            </button>
            {saved.length > 0 && (
              <>
                <select
                  aria-label="Load scenario"
                  value={selected?.name || ""}
                  onChange={(e) =>
                    load(saved.find((s) => s.name === e.target.value))
                  }
                >
                  <option value="">Load scenario</option>
                  {saved.map((s) => (
                    <option key={s.name}>{s.name}</option>
                  ))}
                </select>
                <button
                  disabled={!selected}
                  aria-label="Delete scenario"
                  title="Delete loaded scenario"
                  onClick={remove}
                >
                  <Trash2 />
                </button>
              </>
            )}
          </div>
          <div className="hint" role="status">
            {conflict
              ? "Choose a different name for this scenario."
              : message ||
                "Named scenarios stay in this tab. Untouched submissions keep their original verdicts."}
          </div>
          <div className="tools execution">
            <button
              className="bare"
              onClick={() => change(new Map())}
              disabled={!edits.size}
            >
              Clear edits
            </button>
            <button
              className="bare"
              onClick={() => {
                load();
                compare("");
              }}
            >
              <RotateCcw />
              Reset to baseline
            </button>
            <label>
              Compare with{" "}
              <select
                aria-label="Compare with"
                value={source}
                onChange={(e) => {
                  compare(e.target.value);
                  invalidate();
                }}
              >
                <option value="">Original</option>
                {saved.map((s) => (
                  <option key={s.name}>{s.name}</option>
                ))}
              </select>
            </label>
            <button
              className="primary"
              disabled={conflict}
              onClick={() => run.mutate()}
            >
              <Play />
              {run.isPending ? "Calculating…" : "Run simulation"}
            </button>
          </div>
        </fieldset>
        {blocked && (
          <div className="warning" role="status">
            Blocked · {blocked}. Choose an investigation with complete evidence.
          </div>
        )}
        {outdated && last && (
          <p role="status">
            Previous results outdated. Run again to compare current inputs.
          </p>
        )}
        {run.error && (
          <p role="alert">
            {run.error.message} Edits retained. Retry the simulation.
          </p>
        )}
      </section>
      {last && !outdated && (
        <Impact result={last.result} feedback={last.feedback} />
      )}
    </div>
  );
}
