import { useLayoutEffect, useRef, useState } from "react";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import type { Models } from "./client";

type Change = Models["Change"];
type Board = Pick<Models["Result"], "changes" | "impact">;
export type Feedback = {
  ms: number;
  roundTrip?: boolean;
  identical: boolean;
  from: string;
  to: string;
};
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export function Pages({
  start,
  total,
  size,
  set,
  label,
}: {
  start: number;
  total: number;
  size: number;
  set: (value: number) => void;
  label: string;
}) {
  if (total <= size) return null;
  return (
    <div className="pager">
      <button
        aria-label={"Previous " + label}
        disabled={!start}
        onClick={() => set(start - size)}
      >
        Previous
      </button>
      {start + 1}–{Math.min(start + size, total)} of {total}
      <button
        aria-label={"Next " + label}
        disabled={start + size >= total}
        onClick={() => set(start + size)}
      >
        Next
      </button>
    </div>
  );
}

function Movement({ row }: { row: Change }) {
  const v = row.movement;
  if (v === null) return row.original ? "Departure" : "Entrant";
  if (!v) return "—";
  return (
    <span className={v > 0 ? "gain" : "loss"}>
      {v > 0 ? "↑ +" : "↓ "}
      {v}
    </span>
  );
}

function Pair({ before, after }: { before?: number; after?: number }) {
  return (
    <td>
      <span className="pair">
        <span>{before ?? "—"}</span>
        <ArrowRight aria-label="to" />
        <b>{after ?? "—"}</b>
      </span>
    </td>
  );
}

function Rankings({ result }: { result: Board }) {
  const [filter, choose] = useState("All participants");
  const [start, set] = useState(0);
  const [order, sort] = useState<"original" | "trial">("trial");
  const body = useRef<HTMLTableSectionElement>(null);
  const i = result.impact;
  const filters: Record<string, (d: Change) => boolean> = {
    "All participants": () => true,
    "Changed participants": (d) => d.kind !== "Unchanged",
    "Directly affected": (d) => d.kind === "Direct",
    "Indirectly affected": (d) => d.kind === "Indirect",
    "Rank improvements": (d) => (d.movement ?? 0) > 0,
    "Rank decreases": (d) => (d.movement ?? 0) < 0,
    "Top-100 changes": (d) =>
      i.top_entered.includes(d.participant) ||
      i.top_left.includes(d.participant),
    Entrants: (d) => !d.original,
    Departures: (d) => !d.trial,
  };
  const rows = result.changes
    .filter(filters[filter])
    .sort(
      (a, b) => (a[order]?.rank ?? Infinity) - (b[order]?.rank ?? Infinity),
    );
  const size = 12;
  // Move only retained participants whose two positions fit on this page.
  useLayoutEffect(() => {
    if (!body.current || filter !== "All participants" || reduced()) return;
    const animations: Animation[] = [];
    for (const row of Array.from(body.current.rows)) {
      const other = Number(row.dataset.other);
      if (!other || other <= start || other > start + size) continue;
      const delta = other - start - 1 - row.sectionRowIndex;
      if (delta)
        animations.push(
          row.animate(
            [
              {
                transform: "translateY(" + delta * row.offsetHeight + "px)",
                opacity: 0.45,
              },
              { transform: "none", opacity: 1 },
            ],
            { duration: 360, easing: "ease-out" },
          ),
        );
    }
    return () => animations.forEach((a) => a.cancel());
  }, [result, filter, start, order]);
  return (
    <>
      <div className="tools">
        <h3>Standings</h3>
        <select
          aria-label="Impact filter"
          value={filter}
          onChange={(e) => {
            choose(e.target.value);
            set(0);
          }}
        >
          {Object.keys(filters).map((f) => (
            <option key={f}>{f}</option>
          ))}
        </select>
        <select
          aria-label="Rank order"
          value={order}
          onChange={(e) => {
            sort(e.target.value === "original" ? "original" : "trial");
            set(0);
          }}
        >
          <option value="trial">After rank</option>
          <option value="original">Before rank</option>
        </select>
      </div>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Score changes"
      >
        <table>
          <thead>
            <tr>
              <th>Participant</th>
              <th>Rank</th>
              <th>Movement</th>
              <th>Solved</th>
              <th>Penalty · min</th>
              <th>Impact</th>
            </tr>
          </thead>
          <tbody ref={body}>
            {rows.slice(start, start + size).map((d) => (
              <tr
                key={d.participant}
                data-other={d[order === "trial" ? "original" : "trial"]?.rank}
              >
                <th scope="row">{d.participant}</th>
                <Pair before={d.original?.rank} after={d.trial?.rank} />
                <td>
                  <Movement row={d} />
                </td>
                <Pair before={d.original?.solved} after={d.trial?.solved} />
                <Pair before={d.original?.penalty} after={d.trial?.penalty} />
                <td>{d.kind}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && <p>No participants match this filter.</p>}
      </div>
      <Pages
        start={start}
        total={rows.length}
        size={size}
        set={set}
        label="standings"
      />
    </>
  );
}

export function Impact({
  result,
  feedback,
}: {
  result: Board;
  feedback?: Feedback;
}) {
  const i = result.impact;
  const panel = useRef<HTMLElement>(null);
  useLayoutEffect(() => {
    if (feedback && panel.current) {
      panel.current.focus({ preventScroll: true });
      panel.current.scrollIntoView({
        block: "start",
        behavior: reduced() ? "instant" : "smooth",
      });
    }
  }, [feedback]);
  return (
    <section
      className="impact"
      tabIndex={-1}
      ref={panel}
      aria-label="Simulation results"
    >
      <div className="sectionTitle">
        <h2>Private trial impact</h2>
        <span className="mono">HYPOTHETICAL</span>
      </div>
      {feedback && (
        <>
          <div className="completion" role="status">
            <CheckCircle2 /> Calculation complete in {feedback.ms.toFixed(2)} ms
            {feedback.roundTrip ? " round trip" : ""}.{" "}
            {feedback.identical &&
              "Identical inputs produced identical results."}
          </div>
          <div className="versus">
            {feedback.from} <ArrowRight aria-label="to" /> {feedback.to}
          </div>
        </>
      )}
      <p>
        {i.changed_verdicts.length}{" "}
        {i.changed_verdicts.length === 1 ? "verdict" : "verdicts"} changed ·{" "}
        {i.changed_scores} score {i.changed_scores === 1 ? "change" : "changes"}{" "}
        · {i.changed_ranks} rank{" "}
        {i.changed_ranks === 1 ? "movement" : "movements"}
      </p>
      <p>
        {i.direct.length} direct · {i.indirect.length} indirect · Entrants{" "}
        {i.entrants.join(", ") || "—"} · Departures{" "}
        {i.departures.join(", ") || "—"}
      </p>
      <p>
        Top 100 in {i.top_entered.join(", ") || "—"} / out{" "}
        {i.top_left.join(", ") || "—"}
      </p>
      <Rankings
        key={JSON.stringify(result.impact.changed_verdicts)}
        result={result}
      />
    </section>
  );
}
