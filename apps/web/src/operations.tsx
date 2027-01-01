import { useEffect, useRef, useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Boxes,
  ClipboardCheck,
  Inbox,
  LockKeyhole,
  LogOut,
  MessageSquareText,
  RadioTower,
  UserRound,
} from "lucide-react";
import type { Models } from "./client";
import type { operations } from "./api";
import { Cases, Reviews, Timeline } from "./operationsCases";
import { Head, State, Empty } from "./ui";
import "./operations.css";
import { Live } from "./monitor";
import { RoutingDesk } from "./routing";

type Identity = Models["Identity"];
export type Data = Models["Workspace"];
export type Action =
  operations["command_api_ops__contest__commands_post"]["requestBody"]["content"]["application/json"];
export type Send = (body: Action) => Promise<Models["Receipt"] | undefined>;
export type Panel = { data: Data; send: Send };
const api =
  (import.meta.env.MODE === "e2e"
    ? "http://127.0.0.1:8174"
    : "http://127.0.0.1:8173") + "/api/ops";
class Failure extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
export async function call<T>(
  path: string,
  signal?: AbortSignal,
  body?: object,
  csrf?: string,
  key?: string,
): Promise<T> {
  const res = await fetch(api + path, {
    method: body ? "POST" : "GET",
    credentials: "include",
    cache: "no-store",
    signal: AbortSignal.any([
      AbortSignal.timeout(10000),
      ...(signal ? [signal] : []),
    ]),
    headers: body
      ? {
          "Content-Type": "application/json",
          "X-CSRF": csrf || "login",
          ...(key ? { "Idempotency-Key": key } : {}),
        }
      : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const value = await res.json();
  if (!res.ok)
    throw new Failure(res.status, value.message || "Request failed.");
  return value;
}
export function clearScenarios() {
  for (const key of Object.keys(sessionStorage))
    if (key.startsWith("contestops.scenarios.")) sessionStorage.removeItem(key);
}
function Login({
  ready,
  themes,
}: {
  ready: (u: Identity) => void;
  themes: ReactNode;
}) {
  const [busy, set] = useState(false);
  const [error, fail] = useState("");
  return (
    <main className="ops entrance">
      <div className="brand">
        <img width="32" alt="" src="/mark.svg" />
        <b>ContestOps</b>
      </div>
      <div className="gate">
        <div>
          <div className="kicker">Operations · v0.2</div>
          <h1>
            Contest
            <br />
            operations
          </h1>
          <p>
            Follow a report from its first receipt to a human decision. All
            evidence in this local workspace is synthetic.
          </p>
          <a href="/regional/overview">
            Explore the public demo <ArrowRight />
          </a>
        </div>
        <section>
          <h2>
            <LockKeyhole /> Private workspace
          </h2>
          <form
            className="opform"
            onSubmit={async (e) => {
              e.preventDefault();
              const values = Object.fromEntries(new FormData(e.currentTarget));
              set(true);
              fail("");
              try {
                ready(await call<Identity>("/login", undefined, values));
              } catch (ex) {
                fail(
                  ex instanceof Failure
                    ? ex.message
                    : "Connection unavailable. Try again.",
                );
              } finally {
                set(false);
              }
            }}
          >
            <label>
              Account
              <input
                name="login"
                autoComplete="username"
                required
                maxLength={64}
              />
            </label>
            <label>
              Password
              <input
                type="password"
                name="password"
                autoComplete="current-password"
                required
                maxLength={256}
              />
            </label>
            {error && (
              <div role="alert" className="danger">
                {error}
              </div>
            )}
            <button className="primary" disabled={busy}>
              {busy ? "Signing in…" : "Sign in"}
              <ArrowRight />
            </button>
          </form>
          <small>Use a local account generated during setup.</small>
        </section>
      </div>
      {themes}
    </main>
  );
}
const icons = {
  "Live Monitor": RadioTower,
  "My complaints": MessageSquareText,
  "Incident Center": Boxes,
  "Complaint Center": MessageSquareText,
  "Review Center": ClipboardCheck,
  "Audit History": BookOpen,
  "System Health": Activity,
  Inbox: Inbox,
};
type Page = keyof typeof icons;

export function Operations({ themes }: { themes: ReactNode }) {
  const cache = useQueryClient();
  const me = useQuery({
    queryKey: ["private", "me"],
    queryFn: async ({ signal }) => {
      try {
        return await call<Identity>("/me", signal);
      } catch (ex) {
        if (ex instanceof Failure && ex.status === 401) return null;
        throw ex;
      }
    },
    refetchInterval: (q) => (q.state.data ? 3000 : false),
    gcTime: 0,
  });
  const session = me.data;
  const scope = JSON.stringify([
    session?.login,
    session?.access,
    session?.expires,
  ]);
  useEffect(() => {
    clearScenarios();
  }, [scope]);
  useEffect(() => {
    const reset = () => {
      cache.removeQueries({ queryKey: ["board-private"] });
      void cache.invalidateQueries({ queryKey: ["private"] });
    };
    const channel = new BroadcastChannel("contestops-session");
    channel.onmessage = reset;
    window.addEventListener("pageshow", reset);
    return () => {
      channel.close();
      window.removeEventListener("pageshow", reset);
    };
  }, [cache]);
  function enter(u: Identity | null) {
    clearScenarios();
    cache.removeQueries({ queryKey: ["board-private"] });
    void cache.cancelQueries({ queryKey: ["private"] });
    cache.setQueryData(["private", "me"], u);
    const channel = new BroadcastChannel("contestops-session");
    channel.postMessage("changed");
    channel.close();
  }
  if (session === undefined)
    return (
      <main>
        <State query={me} />
      </main>
    );
  if (!session) return <Login ready={enter} themes={themes} />;
  return (
    <Private
      key={scope}
      themes={themes}
      session={session}
      exit={() => enter(null)}
    />
  );
}

function Private({
  session,
  exit,
  themes,
}: {
  session: Identity;
  exit: () => void;
  themes: ReactNode;
}) {
  const [contest, choose] = useState(session.access[0]?.contest || "");
  const [notice, fail] = useState("");
  const [waiting, set] = useState(false);
  async function logout(all = false) {
    set(true);
    try {
      await call(
        all ? "/sessions/revoke" : "/logout",
        undefined,
        {},
        session.csrf,
      );
      exit();
    } catch (ex) {
      if (ex instanceof Failure && ex.status === 401) exit();
      else fail("Sign out failed. Retry when connected.");
    } finally {
      set(false);
    }
  }
  const access = session.access.find((a) => a.contest === contest);
  return (
    <div className="ops">
      <header>
        <b className="opsBrand">
          <img src="/mark.svg" width="28" alt="" />
          ContestOps
        </b>
        {access && (
          <select
            aria-label="Contest"
            value={contest}
            onChange={(e) => choose(e.target.value)}
          >
            {session.access.map((a) => (
              <option key={a.contest} value={a.contest}>
                {a.title}
              </option>
            ))}
          </select>
        )}
        <details className="account">
          <summary>
            <UserRound /> {session.login} · {access?.authority || "No access"}
          </summary>
          <div>
            {themes}
            <button disabled={waiting} onClick={() => logout()}>
              <LogOut />
              Sign out
            </button>
            <button disabled={waiting} onClick={() => logout(true)}>
              End all sessions
            </button>
            <a href="/regional/overview">
              Public demo <ArrowRight />
            </a>
          </div>
        </details>
      </header>
      {notice && <div role="alert">{notice}</div>}
      {access ? (
        <Desk key={contest} access={access} session={session} exit={exit} />
      ) : (
        <Empty>No contest membership. Contact the local organizer.</Empty>
      )}
    </div>
  );
}

function Desk({
  session,
  access,
  exit,
}: {
  session: Identity;
  access: Models["Access"];
  exit: () => void;
}) {
  const { contest, authority } = access;
  const pages: Page[] =
    authority === "participant" ? ["My complaints"] : ["Incident Center"];
  if (authority === "director" || authority === "reviewer")
    pages.unshift("Live Monitor");
  if (authority === "director") pages.push("Complaint Center");
  if (authority !== "participant") pages.push("Review Center", "Audit History");
  if (authority === "director") pages.push("System Health");
  pages.push("Inbox");
  const view = new URLSearchParams(location.search).get("view");
  const requested: Page =
    view && ["routing", "try", "evaluation"].includes(view)
      ? "Complaint Center"
      : view === "health"
        ? "System Health"
        : view && ["monitor", "alerts", "analysis", "replay"].includes(view)
          ? "Live Monitor"
          : authority === "participant"
            ? "My complaints"
            : "Incident Center";
  const [page, go] = useState<Page>(
    pages.includes(requested) ? requested : pages[0],
  );
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const keys = useRef(new Map<string, string>());
  const guard = useRef(false);
  const cache = useQueryClient();
  const workspace = useQuery({
    queryKey: [
      "board-private",
      session.login,
      session.expires,
      contest,
      authority,
      access.problems,
    ],
    gcTime: 0,
    refetchInterval: 3000,
    queryFn: async ({ signal }) => {
      const data = await call<Data>("/" + contest + "/workspace", signal);
      if (data.login !== session.login || data.authority !== authority)
        throw new Failure(403, "Access changed. Refresh the session.");
      return data;
    },
  });
  const data = workspace.data;
  const denied =
    workspace.error instanceof Failure &&
    [401, 403].includes(workspace.error.status);
  useEffect(() => {
    if (denied) void cache.invalidateQueries({ queryKey: ["private"] });
  }, [denied, cache]);
  const send: Send = async (body) => {
    if (guard.current) return;
    guard.current = true;
    setBusy(true);
    fail("");
    setNote("");
    const payload = JSON.stringify(body);
    const key = keys.current.get(payload) || crypto.randomUUID();
    keys.current.set(payload, key);
    try {
      const receipt = await call<Models["Receipt"]>(
        "/" + contest + "/commands",
        undefined,
        body,
        session.csrf,
        key,
      );
      keys.current.delete(payload);
      setNote(
        body.action === "complaint"
          ? "Complaint received · " + receipt.id
          : receipt.job
            ? "Queued · " + receipt.job.slice(0, 8)
            : body.action === "approve"
              ? "Private simulation approved. Official standings are unchanged."
              : body.action === "reject"
                ? "Private simulation rejected."
                : body.action === "request_evidence"
                  ? "Additional evidence requested."
                  : "Saved · " + receipt.id.slice(0, 8),
      );
      await workspace.refetch();
      return receipt;
    } catch (e) {
      if (e instanceof Failure && e.status === 401) {
        exit();
        return;
      }
      fail(
        e instanceof Failure
          ? e.message
          : "Response unavailable. Your draft is intact. Retry the same request.",
      );
      if (e instanceof Failure && e.status === 403)
        void cache.invalidateQueries({ queryKey: ["private"] });
    } finally {
      setBusy(false);
      guard.current = false;
    }
  };
  return (
    <>
      <nav aria-label="Operations">
        {pages.map((p) => {
          const Icon = icons[p];
          return (
            <button
              key={p}
              aria-current={p === page ? "page" : undefined}
              onClick={() => {
                go(p);
                fail("");
                setNote("");
              }}
            >
              <Icon />
              {p}
            </button>
          );
        })}
      </nav>
      <main>
        <Head
          label={"Private workspace · " + authority}
          title={page === "Complaint Center" ? "Complaint Intelligence" : page}
        >
          <small>
            <RadioTower /> {workspace.error ? "Offline" : "Local · Synthetic"}
          </small>
        </Head>
        {!data || denied ? (
          <State query={workspace} />
        ) : (
          <>
            {workspace.error && (
              <div className="warning">
                Showing last confirmed data.{" "}
                <button onClick={() => workspace.refetch()}>Retry</button>
              </div>
            )}
            {(error || (page !== "Live Monitor" && (note || busy))) && (
              <div
                className={"opNotice " + (error ? "warning" : "")}
                role={error ? "alert" : "status"}
              >
                {error || (busy ? "Saving…" : note)}
              </div>
            )}
            <fieldset disabled={busy || !!workspace.error}>
              {page === "Live Monitor" && (
                <Live data={data} send={send} contest={contest} view={view} />
              )}
              {page === "My complaints" && (
                <Participant data={data} send={send} />
              )}
              {page === "Incident Center" && <Cases data={data} send={send} />}
              {page === "Complaint Center" && (
                <RoutingDesk
                  key={contest}
                  data={data}
                  send={send}
                  contest={contest}
                  csrf={session.csrf}
                  view={view}
                >
                  <Reports data={data} send={send} />
                </RoutingDesk>
              )}
              {page === "Review Center" && <Reviews data={data} send={send} />}
              {page === "Audit History" && <Timeline events={data.history} />}
              {page === "System Health" && data.health && (
                <Health metrics={data.health} send={send} />
              )}
              {page === "Inbox" && <Notes notes={data.inbox} />}
            </fieldset>
          </>
        )}
        <footer>
          CONTESTOPS / 0.2 <span>Private · Synthetic operations</span>
        </footer>
      </main>
    </>
  );
}

function Notes({ notes }: { notes: Models["Note"][] }) {
  return notes.length ? (
    <section>
      {notes.map((n, i) => (
        <article key={i}>
          <small>{new Date(n.created).toLocaleString()}</small>
          <p>{n.message}</p>
        </article>
      ))}
    </section>
  ) : (
    <Empty>No messages yet.</Empty>
  );
}
function Participant({ data, send }: Panel) {
  const [problem, choose] = useState(data.problems[0]);
  return (
    <div className="opGrid">
      <section>
        <h2>Report a verdict</h2>
        <p>
          Private report · Only authorized staff can investigate your complaint.
        </p>
        <form
          className="opform"
          onSubmit={async (e) => {
            e.preventDefault();
            const form = e.currentTarget;
            const f = new FormData(form);
            if (
              await send({
                action: "complaint",
                problem,
                subject: String(f.get("subject")),
                description: String(f.get("description")),
                attempt: String(f.get("attempt")) || null,
              })
            ) {
              form.reset();
              choose(data.problems[0]);
            }
          }}
        >
          <label>
            Problem
            <select value={problem} onChange={(e) => choose(e.target.value)}>
              {data.problems.map((p) => (
                <option key={p}>{p}</option>
              ))}
            </select>
          </label>
          <label>
            Submission
            <select key={problem} name="attempt">
              <option value="">No specific submission</option>
              {data.attempts
                .filter((a) => a.problem === problem)
                .map((a) => (
                  <option key={a.attempt} value={a.attempt}>
                    {a.attempt} · {a.verdict}
                  </option>
                ))}
            </select>
          </label>
          <label>
            Subject
            <input name="subject" required minLength={3} maxLength={120} />
          </label>
          <label>
            Description
            <textarea
              name="description"
              required
              minLength={8}
              maxLength={3000}
              rows={5}
            />
          </label>
          <button className="primary">
            Submit complaint <ArrowRight />
          </button>
        </form>
      </section>
      <div className="stack">
        <h2>Receipt history</h2>
        <ReportList items={data.reports} />
        <h2>Approved updates</h2>
        <Notes notes={data.updates} />
      </div>
    </div>
  );
}
function ReportList({ items }: { items: Models["Report"][] }) {
  return items.length ? (
    <section>
      {items.map((r) => (
        <article key={r.id}>
          <small>
            {r.problem} · {r.attempt || "General"} ·{" "}
            {new Date(r.created).toLocaleString()}
          </small>
          <h3>{r.subject}</h3>
          <p>{r.description}</p>
          <small>Receipt {r.id}</small>
          {r.processed !== null && (
            <p>
              {r.processed ? "Processed" : "Queued"} · {r.links.length} linked
              incidents
            </p>
          )}
        </article>
      ))}
    </section>
  ) : (
    <Empty>No reports yet.</Empty>
  );
}
function Reports({ data, send }: Panel) {
  const [q, set] = useState("");
  return (
    <div className="opGrid">
      <div className="stack">
        <input
          type="search"
          aria-label="Search complaints"
          placeholder="Search reports"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <ReportList
          items={data.reports.filter((r) =>
            (r.id + r.problem + r.subject + r.description)
              .toLowerCase()
              .includes(q.toLowerCase()),
          )}
        />
      </div>
      <section>
        <h2>Participant update</h2>
        <p>
          Share a reviewed synthetic update with contest members. Leave out
          private evidence.
        </p>
        <form
          className="opform"
          onSubmit={async (e) => {
            e.preventDefault();
            const f = e.currentTarget;
            if (
              await send({
                action: "update",
                message: String(new FormData(f).get("message")),
              })
            )
              f.reset();
          }}
        >
          <label>
            Approved message
            <textarea name="message" minLength={8} maxLength={3000} required />
          </label>
          <button>Post update</button>
        </form>
        <Notes notes={data.updates} />
      </section>
    </div>
  );
}

function Health({
  metrics: m,
  send,
}: {
  metrics: NonNullable<Data["health"]>;
  send: Send;
}) {
  const [filter, set] = useState("");
  const states = [
    "Ready",
    "Leased",
    "Retry waiting",
    "Failed",
    "Quarantined",
    "Completed",
    "Superseded",
  ];
  return (
    <div className="stack">
      <div className="sectionTitle">
        <h2>API & database connected</h2>
        <button onClick={() => send({ action: "import" })}>
          Replay synthetic import
        </button>
      </div>
      <div className="opMetrics">
        {[
          ...states.map((s) => [s, m.jobs.filter((j) => j.state === s).length]),
          ["Outbox", m.backlog],
          ["Workers", m.workers.length],
        ].map(([s, n]) => (
          <div key={s}>
            <small>{s}</small>
            <b>{n}</b>
          </div>
        ))}
      </div>
      <p>
        Last heartbeat ·{" "}
        {m.workers.length
          ? new Date(
              Math.max(...m.workers.map((t) => Date.parse(t))),
            ).toLocaleTimeString()
          : "No active worker"}{" "}
        · Oldest waiting ·{" "}
        {m.oldest === null ? "—" : Math.round(m.oldest) + " s"}
      </p>
      <section>
        <div className="sectionTitle">
          <h2>Job history</h2>
          <select
            aria-label="Filter jobs"
            value={filter}
            onChange={(e) => set(e.target.value)}
          >
            <option value="">All states</option>
            {states.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </div>
        {!m.jobs.length && <p>No jobs yet.</p>}
        {m.jobs
          .filter((j) => !filter || j.state === filter)
          .map((j) => (
            <details key={j.id}>
              <summary>
                {j.kind} · {j.status} · {j.id.slice(0, 8)} {j.failure}
              </summary>
              <p>
                {j.resource} · Attempt {j.attempts} / {j.budget} ·{" "}
                {j.duration === null ? "—" : Math.round(j.duration) + " ms"} ·{" "}
                {new Date(j.created).toLocaleString()}
              </p>
              {j.state === "Failed" && (
                <button onClick={() => send({ action: "retry", job: j.id })}>
                  Retry job
                </button>
              )}
            </details>
          ))}
      </section>
    </div>
  );
}
