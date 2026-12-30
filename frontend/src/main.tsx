import { createRoot } from "react-dom/client";
import { useState, lazy, Suspense } from "react";
import {
  HashRouter,
  Routes,
  Route,
  Link,
  NavLink,
  useNavigate,
  Outlet,
  Navigate,
} from "react-router-dom";
import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import {
  ChartColumn,
  ClipboardList,
  Settings,
  LogOut,
  ArrowRight,
  Search,
} from "lucide-react";
import {
  client,
  useStatus,
  dataOptions,
  Brand,
  Theme,
  api,
  pretty,
  Language,
  Loading,
} from "./core";
import { Landing, Login } from "./Landing";
const Inspection = lazy(() => import("./Inspection"));
import "@fontsource-variable/inter";
import "./style.css";
const Analytics = lazy(() => import("./Analytics"));
function Shell() {
  const { data, error } = useQuery(dataOptions("/system/status"));
  const navigate = useNavigate();
  if (error) return <p role="alert">Server unavailable. Reload to retry.</p>;
  if (!data) return <Loading />;
  if (!data.user) return <Navigate to="/login/worker" />;
  return (
    <div className="app">
      <header>
        <div className="row between">
          <Brand />
          <nav className="row">
            <NavLink to="/tasks">
              <ClipboardList />
              {data.user.role === "worker" ? "Work orders" : "Review queue"}
            </NavLink>
            <NavLink to="/analytics">
              <ChartColumn />
              Analytics
            </NavLink>
            <NavLink to="/settings">
              <Settings />
              Settings
            </NavLink>
          </nav>
          <div className="row">
            <span className="username">{data.user.name}</span>
            <Theme />
            <button
              aria-label="Sign out"
              className="icon ghost"
              onClick={async () => {
                await api("/logout", {});
                client.clear();
                navigate("/");
              }}
            >
              <LogOut />
            </button>
          </div>
        </div>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
type Task = {
  id: string;
  state: string;
  location: string;
  meter_id: string;
  name: string;
  last?: { time: string; action: string };
};
function Tasks() {
  const s = useStatus(),
    nav = useNavigate();
  const { data, error } = useQuery<Task[]>(dataOptions("/tasks"));
  const [q, set] = useState(""),
    [filter, choose] = useState(""),
    [message, show] = useState("");
  if (error) return <p role="alert">{error.message}</p>;
  if (!data) return <Loading />;
  const worker = s.user.role === "worker";
  const list = data.filter(
    (j) =>
      (!filter || j.state === filter) &&
      [j.id, j.location, j.meter_id, j.name]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  async function start(j: Task) {
    try {
      if (worker) await api("/tasks/" + j.id + "/start", {});
      nav("/case/" + j.id);
    } catch (e) {
      show((e as Error).message);
    }
  }
  return (
    <div className="stack">
      <div>
        <small>
          {s.demo ? "FICTIONAL DEMO · " : ""}
          {s.user.role.toUpperCase()}
        </small>
        <h1>{worker ? "My work orders" : "Review queue"}</h1>
      </div>
      <div className="row filters">
        <Search />
        <input
          placeholder="Search location, order or ID"
          aria-label="Search"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <select
          aria-label="Filter tasks"
          value={filter}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All statuses</option>
          {[...new Set(data.map((j) => j.state))].map((x) => (
            <option key={x} value={x}>
              {pretty(x)}
            </option>
          ))}
        </select>
      </div>
      {message && <p role="alert">{message}</p>}
      {!list.length && (
        <div className="panel">
          No matching work orders.{" "}
          {worker
            ? "Try a different filter."
            : "Submitted and escalated cases appear here."}
        </div>
      )}
      {list.map((j) => (
        <button className="panel task" key={j.id} onClick={() => start(j)}>
          <span>
            <strong>
              {j.id} · {j.location}
            </strong>
            <p>
              {j.name} · {j.meter_id}
            </p>
          </span>
          <span className="badge">{pretty(j.state)}</span>
          <span className="row">
            {worker
              ? j.state === "TASK_ASSIGNED"
                ? "Start inspection"
                : "Open inspection"
              : "Review"}
            <ArrowRight />
          </span>
        </button>
      ))}
      {data.some((j) => j.last) && (
        <section className="panel stack">
          <h2>Recent activity</h2>
          {data
            .filter((j) => j.last)
            .sort((a, b) => b.last!.time.localeCompare(a.last!.time))
            .slice(0, 5)
            .map((j) => (
              <Link key={j.id} to={"/case/" + j.id}>
                {j.id} · {pretty(j.last!.action)} ·{" "}
                {new Date(j.last!.time).toLocaleString()}
              </Link>
            ))}
        </section>
      )}
    </div>
  );
}
function Preferences() {
  const s = useStatus(),
    [lang, set] = useState(localStorage.lang || "auto"),
    [cloud, toggle] = useState(localStorage.cloud === "true");
  return (
    <div className="stack narrow">
      <h1>Settings</h1>
      <section className="panel stack">
        <h2>Preferences</h2>
        <label>
          Speech language
          <Language value={lang} set={set} />
        </label>
        <div className="row">
          Theme <Theme />
        </div>
        <h2>System health</h2>
        <p>
          API connected · {s.storage} ·{" "}
          {s.ocr ? "Tesseract installed" : "OCR unavailable"}
        </p>
        <p>
          Speech · {s.speech} {s.speech !== "off" && s.model}{" "}
          {s.speech === "whisper"
            ? "(loaded on demand)"
            : s.speech === "sarvam" && !s.sarvam
              ? "(key missing)"
              : ""}
        </p>
        <p>
          Gemini vision ·{" "}
          {s.gemini ? "Key configured, connection untested" : "Disabled"}
        </p>
        <h2>Evidence privacy</h2>
        <label className="row">
          <input
            type="checkbox"
            checked={cloud}
            onChange={(e) => {
              toggle(e.target.checked);
              localStorage.cloud = String(e.target.checked);
            }}
          />
          Allow optional cloud inference
        </label>
        <p>
          Uploads go to your application server. With permission, configured
          providers can receive recordings (Sarvam) or photos when OCR returns
          no fields (Gemini). Retention target is {s.retention} days after
          review.{" "}
          {s.demo && "Demo accounts are shared. Only upload fictional data."}
        </p>
        <h2>Active task pack</h2>
        <p>
          {s.pack.name} · v{s.pack.version}
        </p>
        <p>{s.pack.description}</p>
      </section>
    </div>
  );
}
if (localStorage.theme === "dark")
  document.documentElement.classList.add("dark");
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <MotionConfig reducedMotion="user">
      <HashRouter>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login/worker" element={<Login role="worker" />} />
          <Route path="/login/reviewer" element={<Login role="reviewer" />} />
          <Route element={<Shell />}>
            <Route path="/tasks" element={<Tasks />} />
            <Route
              path="/case/:id"
              element={
                <Suspense fallback={<Loading />}>
                  <Inspection />
                </Suspense>
              }
            />
            <Route path="/settings" element={<Preferences />} />
            <Route
              path="/analytics"
              element={
                <Suspense fallback={<Loading />}>
                  <Analytics />
                </Suspense>
              }
            />
          </Route>
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </HashRouter>
    </MotionConfig>
  </QueryClientProvider>,
);
