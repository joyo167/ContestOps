import { useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Check,
  CornerDownRight,
} from "lucide-react";
import type { Models } from "./client";
import { call, type Panel } from "./operations";
import { State } from "./ui";
import "./routing.css";

type Health = Models["ModelHealth"];
type Prediction = Models["Prediction"];
type Report = Models["Report"];
type Stats = Models["Routing"];
type Route = Models["Route"];
type Topic = NonNullable<Route["category"]>;
type Item = {
  report: Report;
  history: Models["Entry"][];
  prediction?: Prediction | null;
  human?: Models["Entry"];
  status: string;
};
const models: Record<string, string> = {
  mixed: "Word + character LR",
  compact: "Compact hybrid LR",
  counts: "Count NB",
  tfidf_nb: "TF-IDF NB",
  handbook: "Handbook LR",
  unigram: "Unigram LR",
  rules: "Keyword rules",
  svm: "Linear SVC",
  majority: "Majority",
};
const pct = (n: number | null) =>
  n === null ? "—" : (100 * n).toFixed(1) + "%";
const stamp = (v: string) =>
  new Date(v).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
const score = (p: Prediction, value = p.score) =>
  p.kind === "probability" ? pct(value) : (value?.toFixed(2) ?? "—");
const tabs = [
  "Triage inbox",
  "Try a complaint",
  "Model evaluation",
  "Participant updates",
];

export function RoutingDesk({
  contest,
  csrf,
  view,
  children,
  ...panel
}: Panel & {
  contest: string;
  csrf: string;
  view: string | null;
  children: ReactNode;
}) {
  const [tab, go] = useState(
    view === "try" ? 1 : view === "evaluation" ? 2 : 0,
  );
  const path = "/" + contest + "/routing";
  const key = ["board-private", "routing", contest, panel.data.login];
  const stats = useQuery({
    queryKey: key,
    gcTime: 0,
    queryFn: ({ signal }) => call<Stats>(path, signal),
    refetchInterval: 3000,
  });
  const health = useQuery({
    queryKey: [...key, "model"],
    gcTime: 0,
    queryFn: ({ signal }) => call<Health>(path + "/model", signal),
    refetchInterval: 15000,
  });
  const h = health.error ? undefined : health.data;
  return (
    <div className="routing">
      <div className="routeTabs">
        {tabs.map((t, i) => (
          <button key={t} aria-pressed={i === tab} onClick={() => go(i)}>
            {t}
          </button>
        ))}
        <small>
          {h?.available
            ? "Local model · " + h.version.slice(0, 8)
            : health.isPending
              ? "Checking model"
              : "Model unavailable · Manual routing"}
        </small>
      </div>
      {tab === 3 ? (
        children
      ) : tab === 0 ? (
        !stats.data || stats.error ? (
          <State query={stats} />
        ) : (
          <Desk
            {...panel}
            stats={stats.data}
            active={h?.version}
            send={async (b) => {
              const r = await panel.send(b);
              await stats.refetch();
              return r;
            }}
          />
        )
      ) : !h ? (
        <State query={health} />
      ) : tab === 1 ? (
        <Playground health={h} path={path} csrf={csrf} />
      ) : (
        <Evaluation health={h} />
      )}
    </div>
  );
}

function Bars({
  title,
  counts,
}: {
  title: string;
  counts: Record<string, number>;
}) {
  const max = Math.max(1, ...Object.values(counts));
  return (
    <table className="routeDistribution">
      <caption>{title}</caption>
      <tbody>
        {Object.entries(counts).map(([k, n]) => (
          <tr key={k}>
            <th scope="row">{k}</th>
            <td>
              <i style={{ width: (100 * n) / max + "%" }} />
            </td>
            <td>{n}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Summary({ stats: s }: { stats: Stats }) {
  const points = Object.entries(s.trend);
  return (
    <>
      <div className="routeMetrics">
        {Object.entries({
          Complaints: s.total,
          "Awaiting review": s.awaiting,
          "Low / ambiguous": s.low,
          Corrections: s.corrections,
          "In queue": s.pending,
          Failures: s.failures,
        }).map(([k, v]) => (
          <div key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      {points.length > 0 && (
        <div className="routingSummary">
          <div>
            <h2>Incoming complaints</h2>
            <small>Last {Math.min(12, points.length)} active hours · UTC</small>
            <div className="arrivalChart" aria-hidden="true">
              {points.slice(-12).map(([k, n]) => (
                <div key={k}>
                  <b>{n}</b>
                  <i
                    style={{
                      height:
                        Math.round(
                          (55 * n) / Math.max(...Object.values(s.trend)),
                        ) + 3,
                    }}
                  />
                  <small>{k.slice(-5, -3)}h</small>
                </div>
              ))}
            </div>
            <details>
              <summary>Hourly counts</summary>
              <table>
                <tbody>
                  {points.map(([k, n]) => (
                    <tr key={k}>
                      <th scope="row">{k}</th>
                      <td>{n}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          </div>
          <Bars title="Reviewed or suggested" counts={s.topics} />
          <Bars title="By problem" counts={s.problems} />
        </div>
      )}
    </>
  );
}

function Desk({
  stats: s,
  data,
  send,
  active,
}: Panel & { stats: Stats; active?: string }) {
  const [filters, filter] = useState(["", "", "", "", ""]);
  const [page, move] = useState(0);
  const [focus, select] = useState("");
  const items: Item[] = data.reports.map((report) => {
    const history = s.history.filter((x) => x.receipt === report.id);
    const reversed = [...history].reverse();
    const human = reversed.find((x) => x.actor);
    const prediction = reversed.find((x) => x.prediction)?.prediction;
    return {
      report,
      history,
      human,
      prediction,
      status: human?.category ? "Reviewed" : human ? "Deferred" : "Awaiting",
    };
  });
  function update(i: number, value: string) {
    filter(filters.map((f, j) => (i === j ? value : f)));
    move(0);
    select("");
  }
  const visible = items.filter(
    ({ report: r, prediction: p, human, status }) => {
      const values = [
        human?.category ?? p?.category,
        r.problem,
        status,
        !p?.category ? "No estimate" : p.manual ? "Manual review" : "Suggested",
      ];
      return (
        [r.subject, r.description, r.id, r.attempt]
          .join(" ")
          .toLowerCase()
          .includes(filters[0].trim().toLowerCase()) &&
        values.every((v, i) => !filters[i + 1] || filters[i + 1] === v)
      );
    },
  );
  const start =
    Math.min(page, Math.max(0, Math.ceil(visible.length / 6) - 1)) * 6;
  const chunk = visible.slice(start, start + 6);
  const item = chunk.find((x) => x.report.id === focus) ?? chunk[0];
  return (
    <>
      <Summary stats={s} />
      <div className="routeFilters">
        <input
          type="search"
          aria-label="Search complaints"
          placeholder="Search complaints or submissions"
          value={filters[0]}
          onChange={(e) => update(0, e.target.value)}
        />
        {Object.entries({
          Category: s.labels,
          Problem: data.problems,
          "Review status": ["Awaiting", "Reviewed", "Deferred"],
          Confidence: ["Suggested", "Manual review", "No estimate"],
        }).map(([k, options], i) => (
          <select
            key={k}
            aria-label={k}
            value={filters[i + 1]}
            onChange={(e) => update(i + 1, e.target.value)}
          >
            <option value="">{k}</option>
            {options.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        ))}
      </div>
      {!item ? (
        <section>No matching complaints.</section>
      ) : (
        <div className="routeGrid">
          <section className="routeQueue">
            <h2>
              Inbox <small>{visible.length}</small>
            </h2>
            {chunk.map(({ report: r, prediction: p, human, status }) => (
              <button
                aria-pressed={item.report.id === r.id}
                key={r.id}
                onClick={() => {
                  select(r.id);
                  if (window.matchMedia("(max-width: 850px)").matches)
                    requestAnimationFrame(() =>
                      document.getElementById("route-detail")?.focus(),
                    );
                }}
              >
                <small>
                  Problem {r.problem} · {stamp(r.created)}
                </small>
                <strong>{r.subject}</strong>
                <span>
                  {human?.category ?? p?.category ?? "No estimate"} ·{" "}
                  {human
                    ? status
                    : p?.manual
                      ? "Review required"
                      : p
                        ? score(p)
                        : "Queued"}
                  {r.links.length > 0 ? " · Linked" : ""}
                </span>
              </button>
            ))}
            <div className="routeActions">
              <button
                disabled={!start}
                aria-label="Previous complaints"
                onClick={() => move(page - 1)}
              >
                <ChevronLeft />
              </button>
              {start + 1}–{start + chunk.length} of {visible.length}
              <button
                disabled={start + 6 >= visible.length}
                aria-label="Next complaints"
                onClick={() => move(page + 1)}
              >
                <ChevronRight />
              </button>
            </div>
          </section>
          <Detail
            key={item.report.id}
            item={item}
            send={send}
            data={data}
            active={active}
            labels={s.labels}
          />
        </div>
      )}
    </>
  );
}

export function Estimate({ p }: { p: Prediction }) {
  return (
    <div className="estimate" aria-live="polite">
      <div className="kicker">
        {p.manual ? "Manual review required" : "Advisory suggestion"}
      </div>
      <h3>
        {p.category ??
          (p.status === "Unavailable"
            ? "Model unavailable"
            : "Insufficient input")}{" "}
        {p.category && <span>{score(p)}</span>}
      </h3>
      {p.category ? (
        <>
          <small>
            {p.kind === "probability"
              ? "Calibrated model score"
              : p.kind === "margin"
                ? "Raw SVC margin"
                : "Rule votes"}{" "}
            · {p.status} · {p.ms.toFixed(2)} ms
          </small>
          <div className="alternatives">
            {p.alternatives.map((x) => (
              <span key={x.category}>
                {x.category} {score(p, x.score)}
              </span>
            ))}
          </div>
          {p.features.length > 0 && (
            <>
              <small>Features favoring this topic over the runner-up</small>
              <div className="featureTerms">
                {p.features.map((x, i) => (
                  <code key={i}>
                    {x.term} +{x.contribution.toFixed(2)}
                  </code>
                ))}
              </div>
            </>
          )}
        </>
      ) : (
        <p>
          {p.status === "Unavailable"
            ? "Continue with manual assignment."
            : "Describe the symptom using more familiar contest terms."}
        </p>
      )}
      {p.model && (
        <small>
          {models[p.model]} · {p.version?.slice(0, 12)}
        </small>
      )}
    </div>
  );
}

function Detail({
  data,
  send,
  item,
  active,
  labels,
}: Panel & { item: Item; active?: string; labels: string[] }) {
  const { report: r, human, history, prediction: p } = item;
  const [choice, choose] = useState("");
  const [target, link] = useState("");
  const incident = data.cases.find((x) => x.id === target);
  const route = (action: Route["action"], category?: Topic) =>
    send({
      action,
      category,
      revision: history.at(-1)?.revision ?? 0,
      receipt: r.id,
    });
  return (
    <section id="route-detail" className="routeDetail" tabIndex={-1}>
      <small>
        Problem {r.problem} ·{" "}
        {r.attempt ? "Submission " + r.attempt : "General report"} ·{" "}
        {new Date(r.created).toLocaleString()}
      </small>
      <h2>{r.subject}</h2>
      <p className="original">{r.description}</p>
      {p ? (
        <Estimate p={p} />
      ) : (
        <p>Waiting for classification. Manual routing is available.</p>
      )}
      {p?.version && p.version !== active && (
        <p>
          Archived estimate. Reclassify with an available model or assign
          manually.
        </p>
      )}
      <p>Topic only. Check evidence before investigating a possible defect.</p>
      <h3>
        {human?.category
          ? "Reviewed · " + human.category
          : human
            ? "Deferred for manual review"
            : "Awaiting director review"}
      </h3>
      <div className="routeActions">
        {p?.category && !p.manual && p.version === active && (
          <button className="primary" onClick={() => route("accept_route")}>
            <Check />
            Accept suggestion
          </button>
        )}
        <button onClick={() => route("defer_route")}>
          Mark for manual review
        </button>
        <button onClick={() => route("reclassify")}>Reclassify</button>
      </div>
      <div className="routeActions">
        <select
          aria-label="Manual category"
          value={choice}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">Choose category</option>
          {labels.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <button
          disabled={!choice}
          onClick={() =>
            route(
              p?.category && choice !== p.category
                ? "correct_route"
                : "assign_route",
              choice as Topic,
            )
          }
        >
          {p?.category && choice && choice !== p.category
            ? "Correct category"
            : "Assign manually"}
        </button>
      </div>
      <details>
        <summary>Classification history · {history.length}</summary>
        {history.map((x) => (
          <article key={x.revision}>
            <small>
              #{x.revision} · {stamp(x.created)} · {x.actor ?? "Worker"}
            </small>
            {x.prediction ? (
              <Estimate p={x.prediction} />
            ) : (
              <p>
                {x.action.replaceAll("_", " ")} · {x.category ?? "Deferred"}
              </p>
            )}
          </article>
        ))}
      </details>
      <details>
        <summary>Incident links · {r.links.length}</summary>
        {data.cases
          .filter((c) => r.links.includes(c.id))
          .map((c) => (
            <p key={c.id}>{c.title}</p>
          ))}
        <div className="routeActions">
          <select
            aria-label="Incident"
            value={target}
            onChange={(e) => link(e.target.value)}
          >
            <option value="">Select incident</option>
            {data.cases
              .filter((c) => c.problem === r.problem)
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
          </select>
          <button
            disabled={!incident}
            onClick={() =>
              incident &&
              send({
                action: r.links.includes(target) ? "unlink" : "link",
                case_id: target,
                version: incident.version,
                value: r.id,
              })
            }
          >
            {r.links.includes(target) ? "Unlink" : "Link incident"}
          </button>
        </div>
      </details>
    </section>
  );
}
const samples = [
  "Does 10101 count as two overlapping occurrences?",
  "My submission has been pending for 15 minutes.",
  "I got AC but the leaderboard has not updated.",
  "The checker rejects my solution even though it matches the sample output.",
  "I registered yesterday but cannot open problem B.",
  "Can someone please give us a hint?",
  "Maybe wrong verdict or a worker timeout?",
  "zxcv qqqq 999",
];
function Playground({
  health: h,
  path,
  csrf,
}: {
  health: Health;
  path: string;
  csrf: string;
}) {
  const [text, edit] = useState(samples[0]);
  const [compare, pick] = useState("handbook");
  const [busy, wait] = useState(false);
  const [answers, show] = useState<Prediction[]>([]);
  const [error, fail] = useState(false);
  function change(t: string) {
    edit(t);
    show([]);
    fail(false);
  }
  async function run() {
    wait(true);
    fail(false);
    show([]);
    try {
      const choices = [...new Set([h.selected, compare].filter(Boolean))];
      show(
        await Promise.all(
          choices.map((model) =>
            call<Prediction>(path + "/try", undefined, { text, model }, csrf),
          ),
        ),
      );
    } catch {
      fail(true);
    } finally {
      wait(false);
    }
  }
  return (
    <div className="routeGrid playground">
      <section>
        <div className="kicker">Isolated sandbox</div>
        <h2>Try a complaint</h2>
        <p>
          Use invented examples only. This text creates no receipt, decision or
          training example.
        </p>
        <form
          className="opform"
          onSubmit={(e) => {
            e.preventDefault();
            void run();
          }}
        >
          <label>
            Synthetic complaint
            <textarea
              rows={5}
              disabled={busy}
              maxLength={3000}
              value={text}
              onChange={(e) => change(e.target.value)}
            />
          </label>
          <label>
            Compare with
            <select
              value={compare}
              disabled={busy}
              onChange={(e) => {
                pick(e.target.value);
                show([]);
              }}
            >
              <option value="">Active model only</option>
              {Object.keys(h.results.validation ?? {})
                .filter((k) => k !== h.selected && k !== "majority")
                .map((k) => (
                  <option key={k} value={k}>
                    {models[k]}
                  </option>
                ))}
            </select>
          </label>
          <button className="primary" disabled={busy || !h.available}>
            {busy ? "Classifying…" : "Predict route"}
            <ArrowRight />
          </button>
        </form>
        <h3>Example inputs</h3>
        {samples.map((t) => (
          <button
            key={t}
            className="example"
            disabled={busy}
            onClick={() => change(t)}
          >
            <CornerDownRight />
            {t}
          </button>
        ))}
      </section>
      <section>
        <h2>Prediction comparison</h2>
        <p>
          Inspect the reported symptom. A score cannot confirm a judge fault.
        </p>
        {!h.available || error ? (
          <p role="alert">Model unavailable. Manual review required.</p>
        ) : !answers.length ? (
          <p>Enter a report and choose Predict route.</p>
        ) : (
          answers.map((p, i) => <Estimate p={p} key={i} />)
        )}
      </section>
    </div>
  );
}

function Evaluation({ health: h }: { health: Health }) {
  const [split, select] = useState("test");
  const chosen = h.results[split] ?? h.results.validation;
  if (!h.available || !h.selected || !chosen)
    return (
      <section>
        Model evaluation unavailable. Manual routing remains available.
      </section>
    );
  const best = chosen[h.selected];
  const operating = best.operating;
  return (
    <section className="evaluation">
      <div className="kicker">Offline synthetic benchmark · {h.dataset}</div>
      <div className="sectionTitle">
        <h2>
          {models[h.selected]} · {h.version.slice(0, 12)}
        </h2>
        <select
          aria-label="Evaluation partition"
          value={split}
          onChange={(e) => select(e.target.value)}
        >
          {Object.keys(h.results).map((k) => (
            <option key={k} value={k}>
              {k === "validation"
                ? "Validation · selection"
                : k === "test"
                  ? "Final test"
                  : "Challenge"}
            </option>
          ))}
        </select>
      </div>
      <p>
        Grouped synthetic families only. Scores may degrade on new vocabulary or
        overlapping topics. Operational corrections never retrain the model.
      </p>
      <div className="routeMetrics">
        {Object.entries({
          "Macro F1": best.f1.toFixed(3),
          Threshold:
            h.threshold !== null && h.threshold <= 1
              ? pct(h.threshold)
              : "Manual",
          Coverage: pct(operating.coverage),
          "Manual review": pct(operating.manual),
          "Selective accuracy": pct(operating.accuracy),
        }).map(([k, v]) => (
          <div key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      <h3>All reports · before abstention</h3>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Model comparison"
      >
        <table>
          <thead>
            <tr>
              {[
                "Approach",
                "Accuracy",
                "Precision",
                "Recall",
                "Macro F1",
                "Weighted F1",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(chosen)
              .sort((a, b) => b[1].f1 - a[1].f1)
              .map(([k, r]) => (
                <tr key={k} className={k === h.selected ? "winner" : ""}>
                  <th scope="row">{models[k]}</th>
                  {[r.accuracy, r.precision, r.recall, r.f1, r.weighted].map(
                    (n, i) => (
                      <td key={i}>{n.toFixed(3)}</td>
                    ),
                  )}
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      <h3>Confusion matrix · reported topic by prediction</h3>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Confusion matrix"
      >
        <table>
          <thead>
            <tr>
              <th>Actual ↓</th>
              {h.labels.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {best.matrix.map((row, i) => (
              <tr key={i}>
                <th scope="row">{h.labels[i]}</th>
                {row.map((x, j) => (
                  <td
                    key={j}
                    className={i === j ? "winner" : x ? "mistake" : ""}
                  >
                    {x}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3>Performance by topic</h3>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Per class performance"
      >
        <table>
          <thead>
            <tr>
              {[
                "Topic",
                "Precision",
                "Recall",
                "F1",
                "Reports",
                "Abstention",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {h.labels.map((c) => {
              const r = best.classes[c];
              return (
                <tr key={c}>
                  <th scope="row">{c}</th>
                  <td>{pct(r.precision)}</td>
                  <td>{pct(r.recall)}</td>
                  <td>{pct(r["f1-score"])}</td>
                  <td>{r.support}</td>
                  <td>{pct(operating.abstention[c])}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
