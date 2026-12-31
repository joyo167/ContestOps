import { useState, Fragment } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  ChevronDown,
  Play,
  ScanLine,
} from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Timing } from "./trace";
import {
  useCase,
  useTrial,
  run,
  useBoard,
  useHistory,
  type Models,
} from "./client";
import {
  Head,
  Filters,
  Pager,
  State,
  Empty,
  Status,
  useData,
  useFilters,
  minutes,
  utc,
} from "./ui";

function Attempts({
  ev,
  batch,
}: {
  ev: Models["Evidence"];
  batch?: Models["Proposal"];
}) {
  const [sid, set] = useState("");
  const { contest } = useData();
  const history = useHistory(contest.contest, sid);
  const [all, show] = useState(false);
  const rows = ev.attempts;
  const byId = new Map<string, string[]>();
  for (const r of batch?.candidates || [])
    byId.set(r.attempt, [...(byId.get(r.attempt) || []), r.verdict]);
  return (
    <section>
      <div className="sectionTitle">
        <h2>Affected submissions</h2>
        <small>
          Problem {ev.case.problem} · {rows.length} attempts
        </small>
      </div>
      {batch && (
        <p>
          {rows.length - batch.missing.length} / {rows.length} covered ·{" "}
          {batch.label} · <span className="mono nowrap">{batch.proposal}</span>
        </p>
      )}
      <div
        className="scroll"
        role="region"
        aria-label="Affected submissions"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              <th>Attempt</th>
              <th>Participant</th>
              <th>Time</th>
              <th>Original</th>
              {batch && <th>Candidate</th>}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, all ? undefined : 8).map((a) => {
              const candidate = byId.get(a.attempt)?.join(", ") || "Missing";
              return (
                <Fragment key={a.attempt}>
                  <tr>
                    <td>
                      <button
                        className="bare"
                        aria-expanded={sid === a.attempt}
                        onClick={() => set(sid === a.attempt ? "" : a.attempt)}
                      >
                        {a.attempt}
                        <ChevronDown />
                      </button>
                    </td>
                    <td>{a.participant}</td>
                    <td>{minutes(a.elapsed_us)} min</td>
                    <td>{a.verdict}</td>
                    {batch && (
                      <td className={candidate !== a.verdict ? "danger" : ""}>
                        {candidate}
                      </td>
                    )}
                  </tr>
                  {sid === a.attempt && (
                    <tr>
                      <td colSpan={5}>
                        {history.data ? (
                          history.data.map((r) => (
                            <p key={r.revision}>
                              Revision {r.revision} · {r.event} · {r.verdict}
                            </p>
                          ))
                        ) : (
                          <State query={history} />
                        )}
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
      {rows.length > 8 && (
        <button onClick={() => show(!all)}>
          {all ? "Show less" : "Show all " + rows.length}
        </button>
      )}
    </section>
  );
}
const signed = (v: number) => (v > 0 ? "+" + v : String(v));
function Impact({ result }: { result: Models["Result"] }) {
  const { impact: i, changes } = result;
  const [all, show] = useState(false);
  return (
    <section>
      <div className="sectionTitle">
        <h2>Private trial impact</h2>
        <span className="danger mono">HYPOTHETICAL</span>
      </div>
      <p>
        {i.changed_verdicts.length} verdicts changed · {i.changed_scores} score
        changes · {i.changed_ranks} rank movements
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
      <div
        className="scroll"
        role="region"
        aria-label="Score changes"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              <th>Participant</th>
              <th>Original</th>
              <th>Trial</th>
              <th>Move</th>
              <th>Δ min</th>
              <th>Effect</th>
            </tr>
          </thead>
          <tbody>
            {changes.slice(0, all ? undefined : 10).map((d) => (
              <tr key={d.participant}>
                <td>{d.participant}</td>
                {[d.original, d.trial].map((r, k) => (
                  <td key={k}>
                    {r
                      ? "#" + r.rank + " · " + r.solved + " / " + r.penalty
                      : "Absent"}
                  </td>
                ))}
                <td>
                  {d.movement === null
                    ? d.original
                      ? "Left"
                      : "New"
                    : signed(d.movement)}
                </td>
                <td>{signed(d.penalty_change)}</td>
                <td>{d.kind}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <small>Rank · solved / penalty minutes</small>
      {changes.length > 10 && (
        <button onClick={() => show(!all)}>
          {all ? "Show less" : "Compare all " + changes.length}
        </button>
      )}
    </section>
  );
}
function Saved({ batch }: { batch: Models["Proposal"] }) {
  const { contest } = useData();
  const trial = useTrial(contest.contest, batch.proposal);
  return trial.data ? <Impact result={trial.data} /> : <State query={trial} />;
}
export function Detail() {
  const { incident = "" } = useParams();
  const { contest } = useData();
  const query = useCase(contest.contest, incident);
  const ev = query.data;
  if (!ev) return <State query={query} />;
  const { case: item, trace, proposals, complaints } = ev;
  const batch = proposals[0];
  const root = "/" + contest.contest;
  return (
    <>
      <Link className="back" to={root + "/incidents"}>
        <ArrowLeft /> Incident Center
      </Link>
      <Head
        label={
          item.incident.toUpperCase() +
          " / Problem " +
          item.problem +
          " / v" +
          item.version
        }
        title={item.title}
      >
        {batch && (
          <Link
            className="primary"
            to={root + "/simulator?incident=" + incident}
          >
            Open simulator <ArrowRight />
          </Link>
        )}
      </Head>
      <div className="caseMeta">
        <Status item={item} />
        <span>{item.status}</span>
        <span>{complaints.length} reports</span>
        <span>{ev.attempts.length} attempts</span>
      </div>
      <div className="dossier">
        <div className="stack primaryEvidence">
          {trace ? (
            <Timing trace={trace} />
          ) : (
            <Empty>Trace unavailable · simulation blocked</Empty>
          )}
          <Attempts ev={ev} batch={batch} />
          {batch?.available && !batch.blocked && <Saved batch={batch} />}
        </div>
        <div className="stack secondaryEvidence">
          <section className="finding">
            <span className="mono">
              <ScanLine /> {item.ambiguous ? "INTERPRETATION" : "OBSERVATION"}
            </span>
            <h2>
              {trace
                ? "First divergence · clock " + trace.first_divergence
                : "Missing evidence"}
            </h2>
            <p>{item.narrative}</p>
            <hr />
            <small>
              Statement v{item.version} / Problem {item.problem}
            </small>
            <blockquote>{item.rule}</blockquote>
            <span className="mono">
              SNAPSHOT {ev.snapshot.snapshot.slice(0, 10)} · E
              {ev.snapshot.epoch}
            </span>
          </section>
          <section>
            <h2>Case timeline</h2>
            {[...complaints].reverse().map((c) => (
              <div className="event" key={c.complaint}>
                <small>
                  {utc(c.reported)} UTC · {c.participant}
                </small>
                {c.body}
              </div>
            ))}
            <div className="event">
              <small>{utc(item.updated)} UTC</small>
              {item.status}
            </div>
            <Link to={root + "/complaints?problem=" + item.problem}>
              View complaints <ArrowRight />
            </Link>
          </section>
          <section>
            <h2>Simulation coverage</h2>
            {proposals.length ? (
              proposals.map((p) => (
                <Link
                  key={p.proposal}
                  className="problem"
                  to={
                    root +
                    "/simulator?incident=" +
                    incident +
                    "&proposal=" +
                    p.proposal
                  }
                >
                  {p.label}
                  <span>{p.blocked ? "Blocked" : "Ready"}</span>
                </Link>
              ))
            ) : (
              <p>No proposals available.</p>
            )}
            <Link to={root + "/standings"}>
              Original standings <ArrowRight />
            </Link>
          </section>
        </div>
      </div>
    </>
  );
}
function Runner({
  ev,
  batch,
}: {
  ev: Models["Evidence"];
  batch: Models["Proposal"];
}) {
  const { contest } = useData();
  const cache = useQueryClient();
  const result = useMutation({
    mutationFn: () =>
      run(
        contest.contest,
        ev.case.incident,
        batch.proposal,
        ev.snapshot.snapshot,
      ),
    onSuccess: (data) => {
      cache.setQueryData(
        ["trial", contest.contest, batch.proposal, ev.snapshot.snapshot],
        data,
      );
      void cache.invalidateQueries({ queryKey: ["case", contest.contest] });
    },
  });
  return (
    <>
      <section>
        <div className="sectionTitle">
          <h2>Problem {batch.problem} · All attempts</h2>
          <span className="mono">PRIVATE ONLY</span>
        </div>
        <p>
          Frozen snapshot {ev.snapshot.snapshot.slice(0, 12)} · Candidate
          snapshot {batch.snapshot.slice(0, 12)} · Statement v{ev.case.version}{" "}
          · Proposal {batch.proposal}
        </p>
        <progress
          value={ev.attempts.length - batch.missing.length}
          max={ev.attempts.length}
          aria-label="Coverage"
        />
        <p>
          {ev.attempts.length - batch.missing.length} of {ev.attempts.length}{" "}
          attempts covered
        </p>
        {batch.blocked && (
          <div className="warning" role="status">
            Blocked · {batch.blocked.replaceAll("_", " ")}{" "}
            {[...batch.missing, ...batch.duplicates].join(", ")}. No impact
            available.
          </div>
        )}
        <button
          className="primary"
          onClick={() => result.mutate()}
          disabled={result.isPending || !!batch.blocked}
        >
          <Play />
          {result.isPending ? "Calculating…" : "Run simulation"}
        </button>
        {result.error && (
          <p role="alert">
            {result.error.message} Retry or refresh the evidence.
          </p>
        )}
      </section>
      {result.data && <Impact result={result.data} />}
      <Attempts ev={ev} batch={batch} />
    </>
  );
}
export function Simulator() {
  const { contest, incidents } = useData();
  const { get, update } = useFilters();
  const id = get("incident") || incidents[0]?.incident || "";
  const query = useCase(contest.contest, id);
  const ev = query.data;
  const batch = get("proposal")
    ? ev?.proposals.find((p) => p.proposal === get("proposal"))
    : ev?.proposals[0];
  return (
    <>
      <Head label="Private workspace" title="Rejudge simulator" />
      {!id ? (
        <Empty>No incidents to simulate</Empty>
      ) : (
        <>
          <div className="filters">
            <select
              aria-label="Incident"
              value={id}
              onChange={(e) => update("incident", e.target.value)}
            >
              {incidents.map((i) => (
                <option key={i.incident} value={i.incident}>
                  {i.title}
                </option>
              ))}
            </select>
            {batch && (
              <select
                aria-label="Proposal"
                value={batch.proposal}
                onChange={(e) => update("proposal", e.target.value)}
              >
                {ev?.proposals.map((p) => (
                  <option key={p.proposal} value={p.proposal}>
                    {p.label}
                  </option>
                ))}
              </select>
            )}
          </div>
          {!ev ? (
            <State query={query} />
          ) : batch ? (
            <div className="stack">
              <Runner
                key={JSON.stringify([id, batch.proposal, ev.snapshot.snapshot])}
                ev={ev}
                batch={batch}
              />
            </div>
          ) : (
            <Empty>
              {get("proposal") ? (
                <>
                  Proposal unavailable for this incident.{" "}
                  <button onClick={() => update("proposal", "")}>
                    Show available proposals
                  </button>
                </>
              ) : (
                "Evidence missing. No proposal available."
              )}
            </Empty>
          )}
        </>
      )}
    </>
  );
}
export function Standings() {
  const { contest, problems, incidents } = useData();
  const { get, update, offset } = useFilters();
  const [player, set] = useState("");
  const proposal = get("proposal");
  const query = useBoard(contest.contest, proposal, get("q"), offset);
  const trials = useCase(contest.contest, incidents[0]?.incident || "");
  const result = useTrial(contest.contest, proposal);
  const page = query.data;
  const columns = problems.filter(
    (p) => !get("problem") || get("problem") === p.problem,
  );
  const changes = new Map(result.data?.changes.map((d) => [d.participant, d]));
  return (
    <>
      <Head label={contest.title} title="Standings" />
      <Filters>
        <select
          aria-label="Board"
          value={proposal}
          onChange={(e) => update("proposal", e.target.value)}
        >
          <option value="">Original snapshot</option>
          {trials.data?.proposals
            .filter((p) => p.available && !p.blocked)
            .map((p) => (
              <option key={p.proposal} value={p.proposal}>
                Trial · {p.label}
              </option>
            ))}
        </select>
      </Filters>
      {proposal && (
        <div className="warning">
          Hypothetical trial{" "}
          {result.data && (
            <>
              · Entrants {result.data.impact.entrants.join(", ") || "—"} ·
              Departures {result.data.impact.departures.join(", ") || "—"}
            </>
          )}
        </div>
      )}
      {proposal && result.error && <State query={result} />}
      {trials.error && <State query={trials} />}
      {!page ? (
        <State query={query} />
      ) : !page.items.length ? (
        <Empty>No ranked participants</Empty>
      ) : (
        <>
          <section className="board">
            <div
              className="scroll"
              role="region"
              aria-label="Standings"
              tabIndex={0}
            >
              <table>
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Participant</th>
                    {proposal && <th>Movement</th>}
                    <th>Solved</th>
                    <th>Penalty</th>
                    {columns.map((p) => (
                      <th title={p.title} key={p.problem}>
                        {p.problem}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {page.items.map((r) => {
                    const change = changes.get(r.participant);
                    return (
                      <Fragment key={r.participant}>
                        <tr>
                          <td>{r.rank}</td>
                          <td>
                            <button
                              className="bare"
                              aria-expanded={player === r.participant}
                              onClick={() =>
                                set(
                                  player === r.participant ? "" : r.participant,
                                )
                              }
                            >
                              {r.participant}
                              <ChevronDown />
                            </button>
                          </td>
                          {proposal && (
                            <td>
                              {change &&
                                (change.movement === null
                                  ? "New"
                                  : signed(change.movement) +
                                    " · " +
                                    change.kind)}
                            </td>
                          )}
                          <td>{r.solved}</td>
                          <td>{r.penalty}</td>
                          {columns.map((p) => {
                            const a = r.pairs.find(
                              (x) => x.problem === p.problem,
                            );
                            return (
                              <td key={p.problem}>
                                {!a
                                  ? "—"
                                  : a.accepted_us === null
                                    ? "WA"
                                    : minutes(a.accepted_us) +
                                      "m / " +
                                      a.charged.length}
                              </td>
                            );
                          })}
                        </tr>
                        {player === r.participant && (
                          <tr>
                            <td colSpan={columns.length + 5}>
                              {r.pairs.map((p) => (
                                <p key={p.problem}>
                                  {p.problem} · First AC {p.first_ac || "none"}{" "}
                                  · Earlier failures{" "}
                                  {p.charged.join(", ") || "none charged"} ·{" "}
                                  {p.penalty} min
                                </p>
                              ))}
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p>
              Per problem · accepted minute / earlier failures. Select a
              participant for scoring evidence.
            </p>
          </section>
        </>
      )}
      <Pager total={page?.total || 0} size={15} />
    </>
  );
}
