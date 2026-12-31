import type { ReactNode } from "react";
import {
  ArrowLeft,
  ArrowRight,
  RefreshCw,
  Search,
  TriangleAlert,
  ChevronRight,
} from "lucide-react";
import { Link, useOutletContext, useSearchParams } from "react-router-dom";
import type { Models } from "./client";
export const useData = () => useOutletContext<Models["Overview"]>();
export function utc(t: string) {
  return new Date(t).toISOString().slice(11, 16);
}
export const minutes = (us: number) => Math.floor(us / 60000000);
export function useFilters() {
  const [params, set] = useSearchParams();
  return {
    get: (k: string) => params.get(k) || "",
    update: (k: string, v: string) => {
      const next = new URLSearchParams(params);
      if (k === "incident") next.delete("proposal");
      if (k !== "offset") next.delete("offset");
      if (v) next.set(k, v);
      else next.delete(k);
      set(next, { replace: k === "q" });
    },
    offset: Math.max(0, Number.parseInt(params.get("offset") || "0") || 0),
  };
}
export function Head({
  label,
  title,
  children,
}: {
  label: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="head">
      <div>
        <div className="kicker">{label}</div>
        <h1>{title}</h1>
      </div>
      {children}
    </div>
  );
}
export function State({
  query,
}: {
  query: { error: Error | null; refetch: () => unknown };
}) {
  return query.error ? (
    <div className="state" role="alert">
      <TriangleAlert />
      <h2>Unable to load data</h2>
      <p>{query.error.message}</p>
      <button onClick={() => query.refetch()}>
        <RefreshCw /> Retry
      </button>
    </div>
  ) : (
    <div className="skeleton" role="status">
      Loading evidence…
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="state">{children}</div>;
}
export function Filters({ children }: { children?: ReactNode }) {
  const { get, update } = useFilters();
  const { problems } = useData();
  return (
    <div className="filters">
      <label className="search">
        <Search />
        <input
          type="search"
          maxLength={100}
          aria-label="Search"
          placeholder="Search…"
          value={get("q")}
          onChange={(e) => update("q", e.target.value)}
        />
      </label>
      <select
        aria-label="Problem"
        value={get("problem")}
        onChange={(e) => update("problem", e.target.value)}
      >
        <option value="">All problems</option>
        {problems.map((p) => (
          <option key={p.problem} value={p.problem}>
            Problem {p.problem}
          </option>
        ))}
      </select>
      {children}
    </div>
  );
}
export function Pager({ total, size }: { total: number; size: number }) {
  const { offset, update } = useFilters();
  if (total <= size && !offset) return null;
  if (offset >= total && offset > 0)
    return (
      <div className="pager">
        <button onClick={() => update("offset", "")}>
          Return to first page
        </button>
      </div>
    );
  return (
    <div className="pager">
      <button
        aria-label="Previous page"
        disabled={!offset}
        onClick={() => update("offset", String(Math.max(0, offset - size)))}
      >
        <ArrowLeft />
      </button>
      {offset + 1}–{Math.min(total, offset + size)} of {total}
      <button
        aria-label="Next page"
        disabled={offset + size >= total}
        onClick={() => update("offset", String(offset + size))}
      >
        <ArrowRight />
      </button>
    </div>
  );
}
export function Status({ item }: { item: Models["Incident"] }) {
  return (
    <span className={"status " + item.severity}>
      <span className="signal" aria-hidden="true">
        ▂▄▆
      </span>{" "}
      {item.severity}
    </span>
  );
}
export function CaseLink({ item }: { item: Models["Incident"] }) {
  const { contest } = useData();
  return (
    <Link
      className="caseLink"
      to={"/" + contest.contest + "/incidents/" + item.incident}
    >
      <span className="letter">{item.problem}</span>
      <span>
        <strong>{item.title}</strong>
        <small>
          {item.incident.toUpperCase()} · {item.status}
        </small>
      </span>
      <Status item={item} />
      <ChevronRight />
    </Link>
  );
}
