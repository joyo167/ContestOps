import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowUpRight,
  ChartNoAxesCombined,
  Pause,
  Play,
  RotateCcw,
  StepForward,
  Radio,
  CircleCheck,
  Timer,
  ArrowRight,
} from "lucide-react";
import { call, type Panel } from "./operations";
import type { Models } from "./client";
import { State } from "./ui";
import "./monitor.css";

type Row = Models["MonitorWindow"];
type Alert = Models["Alert"];
type Contributor = Models["Contributor"];
type Reading = Models["Reading"];
type Part = "trigger" | "transition" | "corrections";
type Info = Models["Monitor"];
type Props = Panel & { contest: string; view: string | null };
type Context = Props & { info: Info };
type Slice = {
  problem: string;
  bucket: number;
  alert?: string;
  revision?: number;
  contributor?: string;
  part?: Part;
};
const time = (t: number) =>
  [Math.floor(t / 60), Math.floor(t % 60)]
    .map((v) => String(v).padStart(2, "0"))
    .join(":");
const pct = (n: number | null) =>
  n === null ? "—" : (100 * n).toFixed(1) + "%";
const sec = (n: number | null) => (n === null ? "—" : n.toFixed(2) + " s");
const nameOf = (a: Alert | Contributor) =>
  ({
    handbook: "Wrong-answer increase",
    latency: "Judge delay",
    pending: "Unsettled submissions",
    duplicates: "Repeated deliveries",
    complaints: "Complaint surge",
  })[a.detector] || a.detector;
const unit = (a: Alert | Contributor, n: number) =>
  a.detector === "handbook"
    ? pct(n)
    : a.detector === "pending"
      ? pct(n)
      : a.detector === "latency"
        ? sec(n)
        : String(n);
const viewNames = [
  "Overview",
  "Statistical analysis",
  "Alert investigation",
] as const;
const active = (a: Alert) =>
  !a.dismissal && ["Confirmed", "Recovering"].includes(a.state);

export function Live(props: Props) {
  const { contest, data } = props;
  const query = useQuery<Info>({
    queryKey: ["board-private", "monitor", contest, data.login, data.authority],
    gcTime: 0,
    refetchInterval: (q) =>
      ["Playing", "Preparing"].includes(q.state.data?.status || "")
        ? 1000
        : 3000,
    queryFn: ({ signal }) => call<Info>("/" + contest + "/monitor", signal),
  });
  if (!query.data || query.error) return <State query={query} />;
  const info = query.data;
  const send: Panel["send"] = async (b) => {
    const r = await props.send(b);
    await query.refetch();
    return r;
  };
  return (
    <div className="live">
      <Console key={info.run} {...props} info={info} send={send} />
    </div>
  );
}

function Console(props: Context) {
  const { view, data, info: m, send, contest } = props;
  const [tab, setTab] = useState(
    view === "analysis" ? 1 : view === "alerts" ? 2 : 0,
  );
  const [problem, setProblem] = useState("C");
  const [span, setSpan] = useState(3600);
  const [selected, select] = useState("");
  const [slice, inspect] = useState<Slice>();
  const [seed, setSeed] = useState(String(m.seed));
  const [population, size] = useState(m.population);
  const director = data.authority === "director";
  const playing = m.status === "Playing",
    ready = ["Playing", "Paused", "Finished"].includes(m.status);
  const run = m.run || "";
  const all = [...new Map(m.alerts.map((x) => [x.key, x])).values()].reverse();
  const alert = all.find((a) => a.key === selected) || all[0];
  const rows = m.windows.filter(
    (w) => w.start >= Math.max(0, Math.min(m.clock, 3600) - span - 119),
  );
  const subset = rows.filter((w) => w.problem === problem);
  const total = (field: "total" | "settled" | "wa" | "reports" | "pending") =>
    subset.reduce((s, w) => s + w[field], 0);
  const count = total("total"),
    settled = total("settled"),
    wa = total("wa");
  const last = subset.filter((w) => w.settled).at(-1);
  const actives = all.filter(active);
  const open = (a: Alert) => {
    select(a.key);
    setProblem(a.problem);
    setTab(2);
    inspect(undefined);
  };
  const step = (
    action: Models["Playback"]["action"],
    seconds = 120,
    speed = m.speed,
  ) =>
    send({ action, run, seconds, speed: speed as Models["Playback"]["speed"] });
  const setup = (
    <form
      className="launch"
      onSubmit={(e) => {
        e.preventDefault();
        void send({
          action: "replay",
          seed: Number(seed),
          population: population as Models["Replay"]["population"],
          previous: m.run,
        });
      }}
    >
      <label>
        Seed
        <input
          required
          type="number"
          min="0"
          max="999999"
          value={seed}
          onChange={(e) => setSeed(e.target.value)}
        />
      </label>
      <label>
        Participants
        <select
          value={population}
          onChange={(e) => size(Number(e.target.value))}
        >
          {[40, 100, 1000].map((v) => (
            <option key={v} value={v}>
              {v.toLocaleString("en-US")}
            </option>
          ))}
        </select>
      </label>
      <button className="primary">
        <RotateCcw />
        {run ? "Restart replay" : "Prepare replay"}
      </button>
    </form>
  );
  if (!ready)
    return (
      <section className="launchPad">
        <Radio />
        <div className="kicker">Synthetic replay · 60 virtual minutes</div>
        <h2>
          {m.status === "Preparing"
            ? "Preparing the event stream…"
            : run
              ? "Replay " + m.status.toLowerCase()
              : "Follow a contest, one event at a time"}
        </h2>
        <p>
          {m.status === "Preparing"
            ? "The worker is validating the source and building time windows."
            : "Compare judgments across three problems, examine unexpected changes and trace each signal to its source. This exercise never changes standings."}
        </p>
        {director && m.status !== "Preparing"
          ? setup
          : !director && <p>A director can start the exercise.</p>}
      </section>
    );
  return (
    <>
      <section className="transport">
        <div className="clock">
          <Timer />
          <strong>{time(m.clock)}</strong>
          <span>{m.status}</span>
        </div>
        {director && m.status !== "Finished" && (
          <div className="buttons">
            <button
              className="primary"
              onClick={() => step(playing ? "pause" : "play")}
            >
              {playing ? <Pause /> : <Play />}
              {playing ? "Pause" : m.clock ? "Resume" : "Start"}
            </button>
            <button onClick={() => step("step")}>
              <StepForward />
              Step
            </button>
            <select
              aria-label="Replay speed"
              value={m.speed}
              onChange={(e) => step("speed", 120, Number(e.target.value))}
            >
              {[1, 5, 10, 30, 60].map((n) => (
                <option value={n} key={n}>
                  {n}×
                </option>
              ))}
            </select>
            <button onClick={() => step("advance", 300)}>+5 min</button>
            <button onClick={() => step("advance", 1500)}>+25 min</button>
          </div>
        )}
        <div className="freshness">
          <b>
            Synthetic replay · Seed {m.seed} · {m.population} people
          </b>
          <span>
            {m.delivered.toLocaleString("en-US")}{" "}
            {m.delivered === 1 ? "delivery" : "deliveries"} ·{" "}
            {m.last != null
              ? "Last " + time(m.last)
              : "Waiting for first event"}
          </span>
        </div>
        {director && (
          <details>
            <summary>Replay setup</summary>
            {setup}
            <p>Restart opens a new run and retains the previous records.</p>
          </details>
        )}
        <div className="progressTrack">
          <i style={{ width: Math.min(100, m.clock / 36) + "%" }} />
        </div>
      </section>
      <div className="liveFilters">
        {viewNames.map((n, i) => (
          <button
            key={n}
            aria-pressed={i === tab}
            onClick={() => {
              setTab(i);
              inspect(undefined);
            }}
          >
            {n}
            {i === 2 ? " · " + actives.length : ""}
          </button>
        ))}
        {tab !== 2 && (
          <>
            <select
              aria-label="Monitor problem"
              value={problem}
              onChange={(e) => {
                setProblem(e.target.value);
                inspect(undefined);
              }}
            >
              {["A", "B", "C"].map((p) => (
                <option key={p} value={p}>
                  Problem {p}
                </option>
              ))}
            </select>
            <select
              aria-label="Time range"
              value={span}
              onChange={(e) => setSpan(Number(e.target.value))}
            >
              <option value="3600">Full contest</option>
              <option value="1200">Last 20 min</option>
              <option value="600">Last 10 min</option>
            </select>
          </>
        )}
      </div>
      {tab === 2 ? (
        <div className="liveGrid investigate">
          <section>
            <h2>Signal history</h2>
            <SignalList list={all} open={open} />
          </section>
          {alert ? (
            <Investigation
              key={alert.key}
              {...props}
              alert={alert}
              inspect={inspect}
            />
          ) : (
            <section>
              <h2>No alerts yet</h2>
              <p>
                Confirmed signals appear here after the observation window
                closes.
              </p>
            </section>
          )}
        </div>
      ) : (
        <>
          <div className="readings">
            {[
              ["Submissions", count.toLocaleString("en-US")],
              [
                "Attempts / min",
                subset.length && m.clock > subset[0].start
                  ? (
                      (count * 60) /
                      (Math.min(m.clock, 3600) - subset[0].start)
                    ).toFixed(1)
                  : "—",
              ],
              ["Accepted", settled ? pct(1 - wa / settled) : "—"],
              ["Wrong answer", settled ? pct(wa / settled) : "—"],
              ["Pending", total("pending")],
              ["Complaints", total("reports")],
              ["Judge · latest p50", sec(last?.latency ?? null)],
              ["Queue · latest p50", sec(last?.queue ?? null)],
            ].map(([label, value]) => (
              <div key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>
          <div className="liveGrid">
            <section>
              <Plot
                key={problem}
                rows={subset}
                problem={problem}
                inspect={inspect}
              />
              <Heat
                rows={rows}
                select={(p) => {
                  setProblem(p);
                  inspect(undefined);
                }}
                inspect={inspect}
              />
            </section>
            <div className="sideLive">
              <section>
                <div className="lineTitle">
                  <h2>Active signals</h2>
                  <b>{actives.length}</b>
                </div>
                <SignalList list={actives} open={open} />
                <button className="bare" onClick={() => setTab(2)}>
                  View alert history <ArrowRight />
                </button>
              </section>
              <section>
                <h2>Verdict mix · {problem}</h2>
                <div className="mix" aria-hidden>
                  {[settled - wa, wa, total("pending")].map((n, i) => (
                    <i key={i} style={{ flex: n }} />
                  ))}
                </div>
                {["Accepted", "Wrong answer", "Pending"].map((text, i) => (
                  <div className="mixRow" key={text}>
                    <span>{text}</span>
                    <b>{[settled - wa, wa, total("pending")][i]}</b>
                  </div>
                ))}
              </section>
            </div>
          </div>
          <details className="metricsTable" open={tab === 1}>
            <summary>Window statistics · Problem {problem}</summary>
            <Stats rows={subset} inspect={inspect} />
          </details>
        </>
      )}
      {slice && (
        <Evidence
          key={JSON.stringify(slice)}
          contest={contest}
          run={run}
          slice={slice}
          close={() => inspect(undefined)}
        />
      )}
    </>
  );
}

function SignalList({
  list,
  open,
}: {
  list: Alert[];
  open: (a: Alert) => void;
}) {
  return list.length ? (
    <>
      {list.map((a) => (
        <button className="signalItem" key={a.key} onClick={() => open(a)}>
          <span>
            <small>
              {a.scope === "infrastructure"
                ? "Judge service"
                : "Problem " + a.problem}{" "}
              · {a.dismissal ? "Dismissed" : a.state}
            </small>
            <strong>{nameOf(a)}</strong>
            <span>
              Trigger · {unit(a, a.baseline)} → {unit(a, a.observed)} ·{" "}
              {time(a.start)}
            </span>
          </span>
          <ArrowUpRight />
        </button>
      ))}
    </>
  ) : (
    <p>
      <CircleCheck /> No active signals. Monitoring completed windows.
    </p>
  );
}

type Inspect = (s: Slice) => void;
const modes = [
  "Wrong answers",
  "Submissions",
  "Complaints",
  "Judge latency",
  "Queue wait",
] as const;
function Plot({
  rows,
  problem,
  inspect,
}: {
  rows: Row[];
  problem: string;
  inspect: Inspect;
}) {
  const [mode, setMode] = useState(0);
  const [focus, point] = useState<number>();
  const pick = (w: Row) =>
    [w.wrong, w.total, w.reports, w.latency, w.queue][mode];
  const format = (x: number | null) =>
    mode === 0 ? pct(x) : mode > 2 ? sec(x) : String(x ?? "—");
  const max = mode === 0 ? 1 : Math.max(1, ...rows.map((w) => pick(w) ?? 0));
  const n = rows.length,
    current = rows.find((w) => w.start === focus) || rows.at(-1);
  const x = (i: number) => (1000 * (i + 0.5)) / n;
  const y = (v: number) => 200 - (188 * v) / max;
  const bar = mode === 1 || mode === 2;
  const path = (base: boolean) =>
    rows
      .map((w, i) => {
        const v = base ? w.baseline : pick(w);
        const prev = i
          ? base
            ? rows[i - 1].baseline
            : pick(rows[i - 1])
          : null;
        return v == null ? "" : (prev == null ? "M" : "L") + x(i) + " " + y(v);
      })
      .join(" ");
  return (
    <>
      <div className="lineTitle">
        <h2>
          <ChartNoAxesCombined /> Problem {problem}
        </h2>
        <select
          aria-label="Chart metric"
          value={mode}
          onChange={(e) => setMode(Number(e.target.value))}
        >
          {modes.map((v, i) => (
            <option key={v} value={i}>
              {v}
            </option>
          ))}
        </select>
      </div>
      <p className="caption">
        {bar
          ? "Count per two minutes"
          : mode === 0
            ? "WA / settled · dashed line shows five-window baseline"
            : "Median seconds per two minutes"}
      </p>
      {!current ? (
        <p className="waiting">Waiting for submissions in this range</p>
      ) : (
        <>
          <div className="plot">
            <div className="axis">
              {[max, max / 2, 0].map((v) => (
                <span key={v}>{mode === 0 ? pct(v) : +v.toFixed(2)}</span>
              ))}
            </div>
            <div className="graph">
              <svg
                viewBox="0 0 1000 210"
                preserveAspectRatio="none"
                aria-hidden="true"
              >
                {[0, 0.25, 0.5, 0.75, 1].map((v) => (
                  <path
                    key={v}
                    d={"M0 " + y(v * max) + "h1000"}
                    stroke="var(--line)"
                  />
                ))}
                {bar ? (
                  rows.map((w, i) => (
                    <rect
                      key={w.start}
                      x={x(i) - 300 / n}
                      width={600 / n}
                      y={y(pick(w) ?? 0)}
                      height={200 - y(pick(w) ?? 0)}
                      fill="var(--ink)"
                    />
                  ))
                ) : (
                  <>
                    {mode === 0 && (
                      <path
                        d={path(true)}
                        fill="none"
                        stroke="var(--muted)"
                        strokeWidth="2"
                        strokeDasharray="7 5"
                        vectorEffect="non-scaling-stroke"
                      />
                    )}
                    <path
                      d={path(false)}
                      stroke="var(--red)"
                      fill="none"
                      strokeWidth="2.5"
                      vectorEffect="non-scaling-stroke"
                    />
                    {rows.map((w, i) =>
                      pick(w) != null ? (
                        <circle
                          key={w.start}
                          cx={x(i)}
                          cy={y(pick(w)!)}
                          r="4"
                          fill="var(--red)"
                        />
                      ) : null,
                    )}
                  </>
                )}
              </svg>
              <div className="targets">
                {rows.map((w) => (
                  <button
                    key={w.start}
                    className={current === w ? "hovered" : ""}
                    onFocus={() => point(w.start)}
                    onMouseEnter={() => point(w.start)}
                    aria-label={
                      time(w.start) + " " + modes[mode] + " " + format(pick(w))
                    }
                    onClick={() => inspect({ problem, bucket: w.start })}
                  />
                ))}
              </div>
            </div>
          </div>
          <div className="legend">
            <span>{time(rows[0].start)}</span>
            <span>Contest time</span>
            <span>{time(rows[n - 1].start + 120)}</span>
          </div>
          <button
            className="cursorRead"
            onClick={() => inspect({ problem, bucket: current.start })}
          >
            <span>
              {time(current.start)} ·{" "}
              {current.final ? "Final v" + current.version : "Provisional"}
            </span>
            <strong>{format(pick(current))}</strong>
            {mode === 0 && <span>Baseline {pct(current.baseline)}</span>}
            <ArrowUpRight />
          </button>
        </>
      )}
    </>
  );
}

function Heat({
  rows,
  select,
  inspect,
}: {
  rows: Row[];
  select: (p: string) => void;
  inspect: Inspect;
}) {
  const times = [...new Set(rows.map((w) => w.start))].sort((a, b) => a - b);
  const [hint, show] = useState("");
  return (
    <div className="heat">
      <h3>Change from baseline</h3>
      <p className="caption">
        WA share by problem · + marks a rise of at least 25 points
      </p>
      {["A", "B", "C"].map((p) => (
        <div key={p}>
          <b>{p}</b>
          {times.map((t) => {
            const w = rows.find((r) => r.problem === p && r.start === t);
            const change =
              w?.wrong != null && w.baseline != null
                ? w.wrong - w.baseline
                : null;
            const text =
              p +
              " · " +
              time(t) +
              " · " +
              (change == null
                ? "No baseline"
                : (change * 100).toFixed(1) + " pp") +
              " · " +
              (w?.total || 0) +
              " attempts";
            return (
              <button
                key={t}
                disabled={!w}
                aria-label={text}
                onFocus={() => show(text)}
                onMouseEnter={() => show(text)}
                onClick={() => {
                  select(p);
                  inspect({ problem: p, bucket: t });
                }}
                className={
                  change == null
                    ? "unknown"
                    : change >= 0.25
                      ? "hot"
                      : change >= 0.1
                        ? "warm"
                        : ""
                }
              >
                {change != null && change >= 0.25 ? "+" : ""}
              </button>
            );
          })}
        </div>
      ))}
      <p className="caption">
        {hint || "Select a window to inspect source events."}
      </p>
    </div>
  );
}

function Stats({ rows, inspect }: { rows: Row[]; inspect: Inspect }) {
  return (
    <div
      className="scroll"
      tabIndex={0}
      role="region"
      aria-label="Window statistics"
    >
      <table>
        <thead>
          <tr>
            {[
              "Time",
              "Total",
              "AC",
              "WA",
              "Pending",
              "WA %",
              "Baseline",
              "People",
              "Reports",
              "Reporters",
              "p50",
              "p95",
              "Queue",
              "Available",
            ].map((v) => (
              <th key={v}>{v}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((w) => (
            <tr key={w.start}>
              <td>
                <button
                  onClick={() =>
                    inspect({ problem: w.problem, bucket: w.start })
                  }
                >
                  {time(w.start)}
                </button>
              </td>
              {[
                w.total,
                w.settled - w.wa,
                w.wa,
                w.pending,
                pct(w.wrong),
                pct(w.baseline),
                w.people,
                w.reports,
                w.reporters,
                sec(w.latency),
                sec(w.p95),
                sec(w.queue),
                time(w.available) +
                  (w.final ? " v" + w.version : " provisional"),
              ].map((v, i) => (
                <td key={i}>{v}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function measurement(c: Contributor, w: Reading) {
  if (c.detector === "pending")
    return (
      w.pending +
      " of " +
      w.total +
      " pending · " +
      pct(w.total ? w.pending / w.total : null)
    );
  if (c.detector === "complaints")
    return w.reports + " reports · " + w.reporters + " reporters";
  if (c.detector === "latency")
    return (
      sec(w.queue == null || w.latency == null ? null : w.queue + w.latency) +
      " · " +
      w.settled +
      " settled"
    );
  if (c.detector === "duplicates") return w.duplicates + " repeated deliveries";
  return w.wa + " WA / " + w.settled + " settled · " + pct(w.wrong);
}

function change(c: Contributor) {
  if (c.state === "Withdrawn")
    return "Updated evidence invalidated the original signal.";
  if (c.state === "Recovered")
    return "Two consecutive eligible windows fell below the threshold.";
  if (c.state === "Recovering")
    return "One eligible window fell below the threshold. A second consecutive window is needed.";
  if (c.transition.length) return "A renewed spike interrupted recovery.";
  return c.version > 1
    ? "Revised evidence supports confirmation."
    : "The trigger met the confirmation rule.";
}

function Observations({
  member,
  part,
  alert,
  inspect,
}: {
  member: Contributor;
  part: Part;
  alert: Alert;
  inspect: Inspect;
}) {
  return member[part].map((w) => (
    <div className="sampleRow" key={w.start}>
      <span>
        {time(w.start)}–{time(w.start + 120)}
      </span>
      <strong>{measurement(member, w)}</strong>
      <button
        onClick={() =>
          inspect({
            problem: w.problem,
            bucket: w.start,
            alert: alert.key,
            revision: alert.version,
            contributor: member.key,
            part,
          })
        }
        aria-label={`View ${part} events at ${time(w.start)}`}
      >
        Events <ArrowUpRight />
      </button>
    </div>
  ));
}

function Investigation({
  info: m,
  alert: latest,
  data,
  send,
  inspect,
}: Context & { alert: Alert; inspect: Inspect }) {
  const timeline = m.alerts.filter((x) => x.key === latest.key);
  const [revision, selectRevision] = useState<number>();
  const [source, selectSource] = useState<string>();
  const a = timeline.find((x) => x.version === revision) ?? latest;
  const historical = a.version !== latest.version;
  const contributors = a.contributors;
  const member =
    contributors.find((x) => x.key === source) ??
    contributors.find((x) => x.available === a.available) ??
    contributors.find(
      (x) =>
        x.detector === a.detector &&
        x.problem === a.problem &&
        x.state === a.state,
    ) ??
    contributors[0];
  const signal = member ?? a;
  const rows = member?.comparison ?? [];
  const changed = contributors.filter((x) => x.available === a.available);
  const [reason, explain] = useState("");
  const [target, pick] = useState("");
  const act = (action: Models["Triage"]["action"]) =>
    send({
      action,
      run: m.run!,
      alert: a.key,
      revision: a.version,
      target: target || null,
      rationale: action === "dismiss_alert" ? reason : null,
    });
  const options = data.cases.filter((c) => c.problem === a.case_problem);
  return (
    <section>
      <div className="kicker">
        {a.severity} ·{" "}
        {a.scope === "infrastructure"
          ? "Infrastructure"
          : "Problem " + a.problem}{" "}
        · {a.state}
      </div>
      <h2>{nameOf(a)}</h2>
      <h3>Signal timeline</h3>
      <ol className="trail">
        {timeline.map((x) => (
          <li key={x.version}>
            <button
              aria-pressed={x.version === a.version}
              onClick={() => {
                selectRevision(x.version);
                selectSource(undefined);
              }}
            >
              <span>
                v{x.version} · {time(x.available)}
              </span>
              {x.state}
            </button>
          </li>
        ))}
      </ol>
      <div aria-live="polite">
        <p className="caption">
          Revision {a.version} · available at {time(a.available)}
          {historical ? " · Historical view" : " · Latest"}
        </p>
        {contributors.length > 1 && (
          <>
            <p>
              Changed in this revision ·{" "}
              {changed
                .map((c) => nameOf(c) + " (" + c.problem + ") · " + c.state)
                .join(" / ")}
            </p>
            <h3>Contributors</h3>
            <div className="buttons contributors">
              {contributors.map((c) => (
                <button
                  key={c.key}
                  aria-pressed={c.key === member.key}
                  onClick={() => selectSource(c.key)}
                >
                  {nameOf(c)} · {c.problem} · {time(c.start)} · {c.state}
                </button>
              ))}
            </div>
          </>
        )}
        {member && (
          <div className="changeNote">
            <strong>
              {nameOf(member)} · {member.state}
            </strong>
            <p>{change(member)}</p>
            {member.transition.length > 0 && (
              <Observations
                member={member}
                part="transition"
                alert={a}
                inspect={inspect}
              />
            )}
            {member.corrections.length > 0 && (
              <>
                <h3>Late corrections</h3>
                <Observations
                  member={member}
                  part="corrections"
                  alert={a}
                  inspect={inspect}
                />
              </>
            )}
          </div>
        )}
      </div>
      <h3>Trigger evidence</h3>
      <p>
        {signal.detector} v{signal.algorithm} · {signal.explanation}
      </p>
      <div className="readings">
        {[
          ["Observed", unit(signal, signal.observed)],
          ["Reference", unit(signal, signal.baseline)],
          ["Threshold", unit(signal, signal.threshold)],
          ["Sample", signal.n],
          ["Prior settled", signal.history],
          ["Settled", pct(signal.completeness)],
        ].map(([k, v]) => (
          <div key={k}>
            <span>{k}</span>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      {member ? (
        <>
          <Observations
            member={member}
            part="trigger"
            alert={a}
            inspect={inspect}
          />
          <p className="caption">
            {member.trigger.reduce((s, w) => s + w.reports, 0)} related reports
            · Problem {member.problem} · Contributor v{member.version} at{" "}
            {time(member.available)}
          </p>
        </>
      ) : (
        <p>
          Archived replay · Only the original summary and references were
          recorded.
        </p>
      )}
      <p className="warning">
        This signal warrants inspection. Difficulty, delayed verdicts and
        participation changes can all affect these measurements.
      </p>
      {rows.length > 0 && <h3>Problems at trigger time</h3>}
      {[...new Set(rows.map((w) => w.problem))].map((p) => {
        const set = rows.filter((w) => w.problem === p);
        const n = set.reduce((s, w) => s + w.settled, 0);
        return (
          <p key={p}>
            {p} · {n} settled ·{" "}
            {n ? pct(set.reduce((s, w) => s + w.wa, 0) / n) : "—"} wrong ·{" "}
            {set.reduce((s, w) => s + w.pending, 0)} pending
          </p>
        );
      })}
      <button
        onClick={() =>
          inspect({
            alert: a.key,
            revision: a.version,
            bucket: a.start,
            problem: a.problem,
          })
        }
      >
        Supporting events <ArrowUpRight />
      </button>
      {historical && (
        <p>
          Return to the latest revision to see current disposition and actions.
        </p>
      )}
      {!historical && (
        <>
          {a.scope === "infrastructure" && (
            <p>
              Incident links use problem {a.case_problem}, where the group
              opened.
            </p>
          )}
          {a.case_id && <p>Linked incident · {a.case_id.slice(0, 8)}</p>}
          {a.acknowledged && <p>Acknowledged</p>}
          {a.dismissal && <p>Dismissed · {a.dismissal}</p>}
          {data.authority === "director" &&
            !a.dismissal &&
            a.state !== "Withdrawn" && (
              <div className="actionsLive">
                {!a.acknowledged && (
                  <button onClick={() => act("acknowledge")}>
                    Acknowledge
                  </button>
                )}
                {!a.case_id && data.problems.includes(a.case_problem) && (
                  <button className="primary" onClick={() => act("open_case")}>
                    Create incident
                  </button>
                )}
                {!a.case_id && options.length > 0 && (
                  <>
                    <select
                      aria-label="Existing incident"
                      value={target}
                      onChange={(e) => pick(e.target.value)}
                    >
                      <option value="">Select incident</option>
                      {options.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.title}
                        </option>
                      ))}
                    </select>
                    <button
                      disabled={!target}
                      onClick={() => act("link_alert")}
                    >
                      Link incident
                    </button>
                  </>
                )}
                <details>
                  <summary>Dismiss signal</summary>
                  <label>
                    Dismissal rationale
                    <textarea
                      value={reason}
                      maxLength={1000}
                      onChange={(e) => explain(e.target.value)}
                    />
                  </label>
                  <button
                    disabled={reason.trim().length < 8}
                    onClick={() => act("dismiss_alert")}
                  >
                    Confirm dismissal
                  </button>
                </details>
              </div>
            )}
        </>
      )}
    </section>
  );
}

function Evidence({
  contest,
  run,
  slice,
  close,
}: {
  contest: string;
  run: string;
  slice: Slice;
  close: () => void;
}) {
  const [offset, move] = useState(0);
  const params = new URLSearchParams({
    run,
    problem: slice.problem,
    bucket: String(slice.bucket),
    offset: String(offset),
  });
  if (slice.alert) {
    params.set("alert", slice.alert);
    params.set("revision", String(slice.revision));
    if (slice.part && slice.contributor) {
      params.set("part", slice.part);
      params.set("contributor", slice.contributor);
    }
  }
  const q = useQuery({
    queryKey: ["board-private", "observations", contest, params.toString()],
    gcTime: 0,
    queryFn: ({ signal }) =>
      call<Models["Observation"][]>(
        "/" + contest + "/observations?" + params,
        signal,
      ),
  });
  return (
    <dialog
      className="sourceSheet"
      aria-label="Source observations"
      ref={(node) => {
        if (node && !node.open) node.showModal();
      }}
      onCancel={close}
    >
      <div className="lineTitle">
        <h2>Source observations</h2>
        <button onClick={close}>Close</button>
      </div>
      <p>
        {slice.revision && (
          <>
            Revision {slice.revision} · {slice.part ?? "All supporting events"}{" "}
            ·{" "}
          </>
        )}
        {(!slice.alert || slice.part) && (
          <>
            Problem {slice.problem} · {time(slice.bucket)} ·{" "}
          </>
        )}
        Times in virtual seconds
      </p>
      {!q.data || q.error ? (
        <State query={q} />
      ) : (
        <>
          <div className="buttons">
            <button disabled={!offset} onClick={() => move(offset - 50)}>
              Previous
            </button>
            <span>Page {offset / 50 + 1}</span>
            <button
              disabled={q.data.length <= 50}
              onClick={() => move(offset + 50)}
            >
              Next
            </button>
          </div>
          <div
            className="scroll"
            tabIndex={0}
            role="region"
            aria-label="Source event table"
          >
            <table>
              <thead>
                <tr>
                  {[
                    "Event",
                    "Type",
                    "Participant",
                    "Source",
                    "Arrival",
                    "Version",
                    "Result",
                    "Details",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {q.data.slice(0, 50).map((e, i) => (
                  <tr key={i}>
                    <td>{e.id}</td>
                    <td>{e.kind}</td>
                    <td>{e.person}</td>
                    <td>{e.occurred}</td>
                    <td>{e.arrived}</td>
                    <td>{e.revision || "—"}</td>
                    <td>{e.verdict || "—"}</td>
                    <td>{e.detail || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </dialog>
  );
}
