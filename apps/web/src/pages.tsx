import { ArrowUpRight, ArrowRight, Clock3 } from "lucide-react";
import { Link } from "react-router-dom";
import { useReports } from "./client";
import {
  Head,
  Pager,
  Filters,
  CaseLink,
  Status,
  State,
  Empty,
  useData,
  useFilters,
  utc,
} from "./ui";

function Activity() {
  const { activity, contest } = useData();
  const max = Math.max(
    4,
    Math.ceil(Math.max(...activity.map((b) => b.wrong + b.accepted)) / 4) * 4,
  );
  return (
    <section className="activity">
      <div className="sectionTitle">
        <h2>Submission activity</h2>
        <span className="legend">
          <i />
          AC <i />
          WA
        </span>
      </div>
      <div className="chart">
        {[0, 1, 2, 3, 4].map((i) => (
          <div className="line" key={i} style={{ bottom: i * 25 + "%" }}>
            <small>{(max * i) / 4}</small>
          </div>
        ))}
        {activity.map((b, i) => (
          <div
            className="bar"
            role="img"
            tabIndex={0}
            key={i}
            aria-label={
              b.minute +
              " min, " +
              b.accepted +
              " accepted, " +
              b.wrong +
              " wrong"
            }
          >
            <div style={{ height: (b.wrong / max) * 100 + "%" }} />
            <div style={{ height: (b.accepted / max) * 100 + "%" }} />
            <small>{b.minute}</small>
            <span>
              {b.minute} min
              <br />
              {b.accepted} AC · {b.wrong} WA
            </span>
          </div>
        ))}
      </div>
      <details className="axis">
        <summary>
          Elapsed minutes · {contest.minutes / 12} min intervals
        </summary>
        <table>
          <thead>
            <tr>
              <th>Minute</th>
              <th>AC</th>
              <th>WA</th>
            </tr>
          </thead>
          <tbody>
            {activity.map((b, i) => (
              <tr key={i}>
                <td>{b.minute}</td>
                <td>{b.accepted}</td>
                <td>{b.wrong}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
export function Overview() {
  const {
    contest,
    problems,
    incidents,
    submissions,
    accepted,
    wrong,
    complaints,
  } = useData();
  const root = "/" + contest.contest;
  const done =
    Date.parse(contest.observed) >=
    Date.parse(contest.starts) + contest.minutes * 60000;
  const share = submissions ? Math.round((100 * accepted) / submissions) : 0;
  return (
    <>
      <Head label="Contest overview" title={contest.title}>
        <div className="meta">
          <Clock3 /> {contest.minutes} min <span> / </span>
          {done
            ? "Finished"
            : submissions
              ? "In progress"
              : "Awaiting submissions"}
        </div>
      </Head>
      <div className="metrics">
        {(
          [
            ["Participants", contest.participants, "standings"],
            ["Submissions", submissions, "#problems"],
            ["Accepted", accepted, "standings"],
            ["Complaints", complaints, "complaints"],
            ["Open incidents", incidents.length, "incidents"],
          ] as const
        ).map(([name, value, path]) => (
          <Link key={name} to={path.startsWith("#") ? path : root + "/" + path}>
            <span>
              {name}
              <ArrowUpRight />
            </span>
            <b>{value.toLocaleString()}</b>
          </Link>
        ))}
      </div>
      <div className="split">
        <Activity />
        <section>
          <div className="sectionTitle">
            <h2>Verdict distribution</h2>
          </div>
          {submissions ? (
            <div className="distribution">
              <div
                className="ring"
                style={{
                  background:
                    "conic-gradient(var(--ink) " +
                    (100 * accepted) / submissions +
                    "%, var(--red) 0)",
                }}
              >
                <div>
                  <strong>{share}%</strong>
                  <small>Accepted</small>
                </div>
              </div>
              <div className="legend">
                <span>
                  <i /> Accepted <b>{accepted}</b>
                </span>
                <span>
                  <i /> Wrong answer <b>{wrong}</b>
                </span>
              </div>
            </div>
          ) : (
            <Empty>No verdicts yet</Empty>
          )}
        </section>
      </div>
      <div className="split lower">
        <section>
          <div className="sectionTitle">
            <h2>Recent incidents</h2>
            <Link to={root + "/incidents"}>
              View all <ArrowRight />
            </Link>
          </div>
          {incidents.slice(0, 3).map((i) => (
            <CaseLink key={i.incident} item={i} />
          ))}
          {!incidents.length && <Empty>No open incidents</Empty>}
        </section>
        <section id="problems">
          <div className="sectionTitle">
            <h2>Problems</h2>
            <small>AC / submissions</small>
          </div>
          {problems.map((p) => (
            <Link
              key={p.problem}
              className="problem"
              to={root + "/standings?problem=" + p.problem}
            >
              <b>{p.problem}</b>
              {p.title}
              <span>
                {p.accepted} / {p.attempts}
              </span>
            </Link>
          ))}
        </section>
      </div>
    </>
  );
}
export function Incidents() {
  const { contest, incidents } = useData();
  const { get, update } = useFilters();
  const shown = incidents.filter(
    (i) =>
      ["problem", "severity", "status"].every(
        (k) => !get(k) || get(k) === i[k as "problem" | "severity" | "status"],
      ) &&
      [i.incident, i.narrative, i.title]
        .join(" ")
        .toLowerCase()
        .includes(get("q").toLowerCase()),
  );
  return (
    <>
      <Head label={contest.title} title="Incident Center">
        <span>{shown.length} open</span>
      </Head>
      <Filters>
        {(["status", "severity"] as const).map((k) => (
          <select
            key={k}
            aria-label={k}
            value={get(k)}
            onChange={(e) => update(k, e.target.value)}
          >
            <option value="">
              {k === "status" ? "All statuses" : "All severities"}
            </option>
            {[...new Set(incidents.map((i) => i[k]))].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        ))}
      </Filters>
      <section className="flush">
        {shown.map((i) => (
          <Link
            className="listing"
            key={i.incident}
            to={"/" + contest.contest + "/incidents/" + i.incident}
          >
            <span className="letter">{i.problem}</span>
            <div>
              <small>
                {i.incident.toUpperCase()} · {i.status}
              </small>
              <h2>{i.title}</h2>
            </div>
            <Status item={i} />
            <span>
              {i.complaints} {i.complaints === 1 ? "report" : "reports"}
              <small>{i.affected} attempts</small>
            </span>
            <span>
              {i.trace ? "Trace attached" : "Trace missing"}
              <small>{utc(i.updated)} UTC</small>
            </span>
            <ArrowUpRight />
          </Link>
        ))}
        {!shown.length && <Empty>No matching incidents</Empty>}
      </section>
    </>
  );
}
export function Complaints() {
  const { contest, complaints } = useData();
  const { get, offset } = useFilters();
  const reports = useReports(contest.contest, get("q"), get("problem"), offset);
  const page = reports.data;
  return (
    <>
      <Head label={contest.title} title="Complaint Center">
        <span>{complaints} total reports</span>
      </Head>
      <Filters />
      {!page ? (
        <State query={reports} />
      ) : (
        <>
          <div className="summary">
            <span>
              {page.total} matching · {page.reporters} distinct reporters
            </span>
            <span>
              All reports{" "}
              {Object.entries(page.counts).map(([p, n]) => (
                <b key={p}>
                  {p} × {n}
                </b>
              ))}
            </span>
          </div>
          <section>
            {page.items.map((c) => (
              <article className="report" key={c.complaint}>
                <div>
                  <strong>{c.participant}</strong> · Problem {c.problem}{" "}
                  <time>{utc(c.reported)} UTC</time>
                </div>
                <p>{c.body}</p>
                {c.incidents.map((id) => (
                  <Link
                    key={id}
                    to={"/" + contest.contest + "/incidents/" + id}
                  >
                    Manually linked · {id.toUpperCase()} <ArrowUpRight />
                  </Link>
                ))}
              </article>
            ))}
            {!page.items.length && <Empty>No matching complaints</Empty>}
          </section>
          <Pager total={page.total} size={4} />
        </>
      )}
    </>
  );
}
