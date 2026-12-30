import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "motion/react";
import {
  ArrowRight,
  CirclePlay,
  Languages,
  AudioLines,
  ScanLine,
  FileCheck2,
  ShieldCheck,
  Check,
  Menu,
  Plus,
  Mic,
  AlertTriangle,
  Eye,
  EyeOff,
  ChevronRight,
  ScanEye,
  UserRoundCheck,
} from "lucide-react";
import { Brand, Theme, useStatus, client, api, Modal } from "./core";
import { z } from "zod";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";

const steps = [
  [
    AudioLines,
    "Capture evidence",
    "Speak in your language, take photos and upload field documents.",
  ],
  [
    ScanLine,
    "Verify observations",
    "Compare readings across voice, images and work orders.",
  ],
  [
    FileCheck2,
    "Resolve & report",
    "Clarify discrepancies and send an evidence-linked report for review.",
  ],
] as const;
const faq = [
  [
    "What can I try in the sample task?",
    "Use fictional work order WO-1024. Add a field note, try clear or blurred display images and see how conflicting readings block submission.",
  ],
  [
    "Which languages are supported?",
    "Record in English, Hindi or Hinglish. Review the transcript before confirming. Recognition varies by accent, noise and model.",
  ],
  [
    "Who makes the final decision?",
    "An assigned reviewer examines the evidence. Drishti AI cannot certify equipment safety or make professional decisions.",
  ],
  [
    "Where is my evidence processed?",
    "The default setup processes uploads on your application server. Optional cloud providers require configuration and consent in Settings. Only use synthetic data in the shared demo.",
  ],
];
export function Landing() {
  const status = useStatus();
  const [open, set] = useState(""),
    [reading, change] = useState("4580");
  const navigate = useNavigate();
  async function sample() {
    try {
      await api("/login", { id: "worker" });
      client.clear();
      const task = await api("/demo/start", {});
      navigate("/case/" + task.id);
    } catch (err) {
      set((err as Error).message);
    }
  }
  function scroll(id: string) {
    document.getElementById(id)?.scrollIntoView({
      behavior: matchMedia("(prefers-reduced-motion:reduce)").matches
        ? "instant"
        : "smooth",
    });
    set("");
  }
  const links = (
    <>
      {["How it works", "Features", "FAQ"].map((x) => (
        <button key={x} className="ghost" onClick={() => scroll(x)}>
          {x}
        </button>
      ))}
    </>
  );
  return (
    <div className="landing">
      <header>
        <div className="wrap row between">
          <Brand />
          <nav className="row">{links}</nav>
          <div className="row">
            <Theme />
            <Link className="review" to="/login/reviewer">
              Reviewer access
            </Link>
            <Link
              className="button primary"
              to={status?.user ? "/tasks" : "/login/worker"}
            >
              {status?.user ? "Workspace" : "Sign in"}
              <ArrowRight />
            </Link>
            <button
              className="icon ghost mob"
              aria-label="Menu"
              onClick={() => set("Menu")}
            >
              <Menu />
            </button>
          </div>
        </div>
      </header>
      <main>
        <section className="hero">
          <div className="gridpaper" />
          <div className="wrap heroGrid">
            <div className="intro">
              <div className="eyebrow">
                <ScanEye />
                Voice & vision copilot
              </div>
              <h1>
                Field observations
                <br />
                <em>you can trust.</em>
              </h1>
              <p>
                Capture voice, photos and documents. Spot conflicting evidence.
                Deliver review-ready field reports.
              </p>
              <div className="actions row">
                <Link
                  to={
                    status?.user?.role === "worker" ? "/tasks" : "/login/worker"
                  }
                  className="button primary"
                >
                  Start inspection <ArrowRight />
                </Link>
                <button
                  onClick={() =>
                    status?.demo ? sample() : set("Sample verification")
                  }
                >
                  <CirclePlay />
                  Try sample task
                </button>
              </div>
              <div className="langs row">
                <Languages /> English <i /> हिन्दी <i /> Hinglish
              </div>
            </div>
            <motion.div
              className="demo"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.42 }}
            >
              <img
                className="meter"
                src="/meter.png"
                alt="Illustrative water meter showing 04580 cubic metres"
              />
              <div className="corners">
                <i />
                <i />
                <i />
                <i />
                <div className="laser" />
              </div>
              <button
                className="float voice"
                aria-label="Compare sample voice reading"
                onClick={() => set("Sample verification")}
              >
                <span className="mic">
                  <Mic />
                </span>
                <div>
                  <div className="wave">
                    {Array.from({ length: 34 }, (_, i) => (
                      <b
                        key={i}
                        style={{
                          height:
                            4 +
                            Math.abs(Math.sin(i * 33) * Math.cos(i * 4.9)) * 21,
                          animationDelay: i * 0.07 + "s",
                        }}
                      />
                    ))}
                  </div>
                  <small>“Reading 4580 hai.”</small>
                </div>
              </button>
              <button
                className="float verified"
                onClick={() => set("Sample verification")}
              >
                <span>
                  <Check />
                </span>
                <div>
                  <strong>Reading verified</strong>
                  <small>4,580 m³</small>
                </div>
              </button>
              <button
                className="samplelink ghost"
                onClick={() => set("Sample verification")}
              >
                Interactive sample <ChevronRight />
              </button>
            </motion.div>
          </div>
        </section>
        <section className="wrap steps" id="How it works">
          <h2>How it works</h2>
          <div className="stepgrid">
            {steps.map(([Icon, title, copy], i) => (
              <article key={title}>
                <div className="tile">
                  <Icon />
                </div>
                <div>
                  <small>STEP 0{i + 1}</small>
                  <h3>{title}</h3>
                  <p>{copy}</p>
                </div>
              </article>
            ))}
          </div>
        </section>
        <section className="feature" id="Features">
          <div className="wrap">
            <h2>From field notes to expert review</h2>
            <div className="stepgrid">
              {[
                [
                  Languages,
                  "Multilingual notes",
                  "Record or type in English, Hindi or Hinglish. Confirm the transcript before it is used.",
                ],
                [
                  ShieldCheck,
                  "Traceable evidence",
                  "Open the original source behind each reading. Inspect OCR results and correction history.",
                ],
                [
                  UserRoundCheck,
                  "Human oversight",
                  "Escalate uncertain findings or missing evidence directly to the assigned reviewer.",
                ],
              ].map(([I, t, c]) => {
                const Icon = I as typeof Languages;
                return (
                  <div key={String(t)}>
                    <Icon />
                    <h3>{String(t)}</h3>
                    <p>{String(c)}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
        <section className="wrap faq" id="FAQ">
          <h2>Frequently asked questions</h2>
          {faq.map(([q, a]) => (
            <details key={q}>
              <summary>
                {q}
                <Plus />
              </summary>
              <p>{a}</p>
            </details>
          ))}
        </section>
      </main>
      <footer className="row wrap between">
        <Brand />
        <span>See. Verify. Resolve.</span>
      </footer>
      {open && (
        <Modal title={open} close={() => set("")}>
          {open === "Menu" ? (
            <div className="stack">
              {links}
              <Link to="/login/reviewer">Reviewer access</Link>
            </div>
          ) : open === "Sample verification" ? (
            <div className="stack">
              <p>Fictional meter · WM1024 · Display 04580 m³</p>
              <label>
                Try a different spoken reading
                <input
                  type="number"
                  value={reading}
                  onChange={(e) => change(e.target.value)}
                />
              </label>
              {Number(reading) === 4580 ? (
                <div className="success row">
                  <Check />
                  The two readings agree.
                </div>
              ) : (
                <div className="warning row">
                  <AlertTriangle />
                  Check the note against the photo. The display reads 4580.
                </div>
              )}
              <button
                className="primary"
                onClick={() =>
                  status?.demo ? sample() : navigate("/login/worker")
                }
              >
                Start inspection <ArrowRight />
              </button>
            </div>
          ) : (
            <p>Retry from the work order list.</p>
          )}
        </Modal>
      )}
    </div>
  );
}
const schema = z.object({
  id: z.string().trim().min(1, "Enter your user ID"),
  password: z.string().min(1, "Enter your password"),
});
export function Login({ role }: { role: string }) {
  const status = useStatus(),
    navigate = useNavigate(),
    [error, set] = useState(""),
    [show, toggle] = useState(false);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(schema) });
  async function submit(data: { id: string; password?: string }) {
    try {
      await api("/login", data);
      client.clear();
      navigate("/tasks");
    } catch (e) {
      set((e as Error).message);
    }
  }
  return (
    <div className="login">
      <div className="panel stack">
        <Brand />
        <h1>{prettyRole(role)} sign in</h1>
        <form onSubmit={handleSubmit(submit)} className="stack">
          <label>
            User ID
            <input autoComplete="username" {...register("id")} />
            {errors.id?.message}
          </label>
          <label>
            Password
            <div className="row">
              <input
                autoComplete="current-password"
                type={show ? "text" : "password"}
                {...register("password")}
              />
              <button
                className="icon"
                type="button"
                aria-label="Show or hide password"
                onClick={() => toggle(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </div>
            {errors.password?.message}
          </label>
          <button className="primary">
            Sign in
            <ArrowRight />
          </button>
          {error && <p role="alert">{error}</p>}
        </form>
        {status?.demo && (
          <>
            <p>Shared demo · Use fictional data only.</p>
            <button onClick={() => submit({ id: role })}>
              Continue as demo {role}
            </button>
          </>
        )}
        <Link to={"/login/" + (role === "worker" ? "reviewer" : "worker")}>
          Switch to {role === "worker" ? "reviewer" : "worker"} sign in
        </Link>
      </div>
    </div>
  );
}
function prettyRole(v: string) {
  return v === "worker" ? "Worker" : "Reviewer";
}
