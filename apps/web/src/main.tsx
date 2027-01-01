import { createRoot } from "react-dom/client";
import { useEffect, useState, useRef } from "react";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
  Outlet,
  useLocation,
  useNavigate,
  useParams,
} from "react-router-dom";
import {
  Activity,
  ArrowLeftToLine,
  ChevronRight,
  FlaskConical,
  LayoutGrid,
  LockKeyhole,
  Menu,
  MessageSquareText,
  Monitor,
  Moon,
  PanelLeft,
  RadioTower,
  Sun,
  Trophy,
  X,
} from "lucide-react";
import { catalog, useOverview } from "./client";
import { State, utc } from "./ui";
import { Overview, Incidents, Complaints } from "./pages";
import { Detail, Simulator, Standings } from "./investigation";
import "./style.css";
import { Operations } from "./operations";

const links = [
  ["overview", "Overview", LayoutGrid],
  ["incidents", "Incident Center", Activity],
  ["complaints", "Complaints", MessageSquareText],
  ["standings", "Standings", Trophy],
  ["simulator", "Simulator", FlaskConical],
] as const;
const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 10000, retry: false, refetchOnWindowFocus: true },
  },
});
function Themes() {
  const [theme, set] = useState(localStorage.getItem("theme") || "system");
  return (
    <div className="themes">
      {(
        [
          ["light", Sun],
          ["dark", Moon],
          ["system", Monitor],
        ] as const
      ).map(([name, Icon]) => (
        <button
          key={name}
          title={name + " theme"}
          aria-label={name + " theme"}
          aria-pressed={theme === name}
          onClick={() => {
            localStorage.setItem("theme", name);
            document.documentElement.dataset.theme = name;
            set(name);
          }}
        >
          <Icon />
        </button>
      ))}
    </div>
  );
}
function Workspace() {
  const { contest = "" } = useParams();
  const menu = useRef<HTMLButtonElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const snapshotTrigger = useRef<HTMLButtonElement>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  const nav = useNavigate();
  const { pathname, search } = useLocation();
  const section = pathname.split("/")[2];
  const [collapsed, setCollapsed] = useState(false);
  const [open, setOpen] = useState(false);
  const list = useQuery({ queryKey: ["catalog"], queryFn: catalog });
  const overview = useOverview(contest);
  useEffect(() => {
    window.scrollTo(0, 0);
    setOpen(false);
  }, [pathname]);
  useEffect(() => {
    if (open) menu.current?.focus();
  }, [open]);
  useEffect(() => {
    const desktop = window.matchMedia("(min-width:761px)");
    const reset = () => setOpen(false);
    desktop.addEventListener("change", reset);
    return () => desktop.removeEventListener("change", reset);
  }, []);
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (open && e.key === "Escape") {
        setOpen(false);
        requestAnimationFrame(() => toggle.current?.focus());
      }
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);
  const meta = overview.data?.contest;
  return (
    <div
      className={
        "app " + (collapsed ? "collapsed " : "") + (open ? "opened" : "")
      }
    >
      {open && (
        <button
          className="backdrop"
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
        />
      )}
      <aside>
        <div className="brand">
          <img width="32" height="32" src="/mark.svg" alt="" />
          <b>ContestOps</b>
          <button
            className="mobile icon"
            ref={menu}
            aria-label="Close menu"
            onClick={() => setOpen(false)}
          >
            <X />
          </button>
        </div>
        <nav>
          {links.map(([path, name, Icon]) => (
            <NavLink title={name} key={path} to={"/" + contest + "/" + path}>
              <Icon />
              <span>{name}</span>
            </NavLink>
          ))}
        </nav>
        <div className="bottom">
          <NavLink to="/operations">
            <LockKeyhole />
            <span>Private sign in</span>
          </NavLink>
          <Themes />
          <div className="identity">
            <RadioTower />
            <div>
              <strong>Local demo</strong>
              <small>Synthetic data only</small>
            </div>
          </div>
          <button
            className="icon collapse"
            title="Toggle sidebar"
            aria-expanded={!collapsed}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed ? <PanelLeft /> : <ArrowLeftToLine />}
            <span>Collapse sidebar</span>
          </button>
        </div>
      </aside>
      <div className="workspace" inert={open}>
        <header>
          <button
            className="mobile icon"
            ref={toggle}
            aria-label="Open menu"
            onClick={() => setOpen(true)}
          >
            <Menu />
          </button>
          <select
            aria-label="Contest"
            value={contest}
            onChange={(e) =>
              nav(
                "/" +
                  e.target.value +
                  (section === "simulator" &&
                  new URLSearchParams(search).get("mode") === "custom"
                    ? "/simulator?mode=custom"
                    : "/overview"),
              )
            }
          >
            {list.data?.map((c) => (
              <option key={c.contest} value={c.contest}>
                {c.title}
              </option>
            ))}
          </select>
          <div className="crumb">
            <ChevronRight />
            {links.find((l) => l[0] === section)?.[1]}
          </div>
          <button
            disabled={!meta}
            aria-haspopup="dialog"
            ref={snapshotTrigger}
            onClick={() => dialog.current?.showModal()}
            className={"fresh " + (overview.error ? "stale" : "")}
            title={meta?.observed}
          >
            <span className="sr-only">Snapshot details </span>
            <i />
            {overview.error ? "Stale" : "Frozen"}{" "}
            {meta && (
              <span>
                {meta.observed.slice(0, 10)} · {utc(meta.observed)} UTC
              </span>
            )}
          </button>
        </header>
        <dialog
          onClose={() => snapshotTrigger.current?.focus()}
          ref={dialog}
          aria-label="Snapshot details"
        >
          <div className="sectionTitle">
            <h2>Frozen observation</h2>
            <button
              className="icon"
              aria-label="Close details"
              onClick={() => dialog.current?.close()}
            >
              <X />
            </button>
          </div>
          <p>
            {meta?.title} · {meta?.observed}
          </p>
          <p>
            Source {meta?.source} · Epoch {meta?.epoch}
          </p>
          <p>{meta?.policy}</p>
          <small>{meta?.snapshot}</small>
          <p>
            This synthetic snapshot is fixed. Refreshes check local records
            only.
          </p>
        </dialog>
        <main key={contest}>
          {((overview.error && meta) || list.error) && (
            <div className="warning" role="alert">
              Connection lost. Showing last verified data.{" "}
              <button
                onClick={() => {
                  void overview.refetch();
                  void list.refetch();
                }}
              >
                Retry
              </button>
            </div>
          )}
          {overview.data ? (
            <Outlet
              key={overview.data.contest.snapshot}
              context={overview.data}
            />
          ) : (
            <State query={overview} />
          )}
          <footer>
            CONTESTOPS / 0.1 <span>Synthetic data · Private workspace</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={queryClient}>
    <BrowserRouter>
      <Routes>
        <Route
          path="/operations"
          element={<Operations themes={<Themes />} />}
        />
        <Route path="/:contest" element={<Workspace />}>
          <Route index element={<Navigate to="overview" replace />} />
          <Route path="overview" element={<Overview />} />
          <Route path="incidents" element={<Incidents />} />
          <Route path="incidents/:incident" element={<Detail />} />
          <Route path="complaints" element={<Complaints />} />
          <Route path="standings" element={<Standings />} />
          <Route path="simulator" element={<Simulator />} />
        </Route>
        <Route
          path="*"
          element={<Navigate replace to="/regional/overview" />}
        />
      </Routes>
    </BrowserRouter>
  </QueryClientProvider>,
);
