import { useRef, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  CheckCircle2,
  Circle,
  Camera,
  Paperclip,
  AudioLines,
  Image,
  Send,
  Volume2,
  FileText,
  ArrowUpRight,
  Download,
  ChevronRight,
  LoaderCircle,
} from "lucide-react";
import {
  api,
  base,
  client,
  dataOptions,
  Language,
  Loading,
  Modal,
  pretty,
  useStatus,
} from "./core";
import { guidance } from "./Guidance";
import { Recorder } from "./Recorder";
import { Explorer, type Source } from "./Explorer";

type Ref = { source: string; value: number | string; id: string };
type Check = {
  id: string;
  description: string;
  result: boolean;
  explanation: string;
};
export default function Inspection() {
  const guide = useRef<HTMLDivElement>(null);
  const { id } = useParams(),
    path = "/inspections/" + id,
    status = useStatus();
  const { data: d, error } = useQuery(dataOptions(path));
  const [text, set] = useState(""),
    [modal, open] = useState(""),
    [busy, wait] = useState(""),
    [alert, show] = useState(""),
    [feedback, reply] = useState(""),
    [lang, language] = useState(localStorage.lang || "auto");
  const worker = status.user.role === "worker";
  const [toast, notify] = useState("");
  if (error) return <p>{error.message}</p>;
  if (!d) return <Loading />;
  const locked = ["REPORT_GENERATED", "ESCALATED", "REVIEWED"].includes(
    d.state,
  );
  const editable = worker && !locked;
  const evidence: Source[] = d.evidence,
    active = evidence.filter((x) => !x.replaced_by);
  const item = evidence.find((x) => x.id === modal);
  const checklist: { label: string; done: boolean }[] = d.checklist;
  const done = checklist.filter((x) => x.done).length;
  const {
    tr,
    fields,
    photo,
    instruction,
    hint,
    example,
    problem,
    attention,
    missed,
  } = guidance(d, lang);
  const prompt = editable
    ? instruction
    : lang === "hi"
      ? d.prompt_hi
      : d.prompt;
  const saved = tr("Saved", "Save ho gaya", "सेव हुआ");
  const saving = tr(
    "Saving note…",
    "Note save ho raha hai…",
    "नोट सेव हो रहा है…",
  );
  const issueTarget = problem ?? missed;
  function revealGuide() {
    requestAnimationFrame(() => {
      const box = guide.current?.getBoundingClientRect();
      if (box && (box.top < 0 || box.bottom > window.innerHeight - 88))
        guide.current?.scrollIntoView({ block: "center" });
    });
  }
  async function act(url: string, payload: unknown = {}, message = "Saving…") {
    if (busy) return;
    wait(message);
    show("");
    try {
      const result = await api(url, payload);
      client.setQueryData([path], result);
      client.invalidateQueries({ queryKey: ["/tasks"] });
      open("");
      reply("");
      if (url.endsWith("/observations") && !modal) set("");
      if (!url.includes("/upload/audio")) revealGuide();
      const last = result.evidence.at(-1);
      if (url.includes("/upload/audio")) open(last.id);
      if (!url.endsWith("/observations")) {
        notify(saved);
        setTimeout(() => notify(""), 2000);
      }
    } catch (e) {
      show((e as Error).message);
    } finally {
      wait("");
    }
  }
  function note(value: string, replaces = "") {
    const same = active.find(
      (e) => e.kind === "note" && e.text === value.trim(),
    );
    if (!replaces && same) {
      set("");
      open(same.id);
      show(
        tr(
          "Already saved. Edit the existing note here.",
          "Ye note pehle hi save hai. Yahan edit karein.",
          "यह नोट पहले से सेव है। यहाँ बदलाव करें।",
        ),
      );
      return;
    }
    act(path + "/observations", { text: value, replaces }, saving);
  }
  function upload(file: File, kind: string, replaces = "") {
    const form = new FormData();
    form.append("file", file);
    act(
      path +
        "/upload/" +
        kind +
        "?language=" +
        lang +
        "&cloud=" +
        (localStorage.cloud === "true") +
        "&replaces=" +
        replaces,
      form,
      "Processing " + kind + "…",
    );
  }
  function picker(
    kind: string,
    title: string,
    Icon: typeof Image,
    accept: string,
    camera = false,
  ) {
    return (
      <label
        className={
          "button file" + (photo && kind === "image" ? " primary" : "")
        }
      >
        <Icon />
        {title}
        <input
          aria-label={title}
          disabled={!!busy}
          type="file"
          accept={accept}
          capture={camera ? "environment" : undefined}
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) upload(f, kind);
            e.target.value = "";
          }}
        />
      </label>
    );
  }
  const downloads = (
    <div className="row wrapline">
      {["pdf", "json"].map((v) => (
        <a
          className="button"
          key={v}
          href={base + path + "/report/" + v}
          download
        >
          <Download />
          {v.toUpperCase()}
        </a>
      ))}
    </div>
  );
  const facts = (
    <div className="stack">
      {Object.entries(d.facts as Record<string, Ref[]>).map(([k, refs]) => (
        <div key={k}>
          <small>{pretty(k)}</small>
          <div className="row wrapline">
            {refs.map((r) => (
              <button
                key={r.id}
                className="fact"
                onClick={() => open(r.source === "order" ? "Order" : r.id)}
              >
                {r.value} · {r.source}
              </button>
            ))}
          </div>
        </div>
      ))}
      {Object.entries(d.calculations).map(([k, v]) => (
        <strong key={k} className="success">
          {k} · {String(v)}
        </strong>
      ))}
    </div>
  );
  const checks = (
    <div className="stack">
      {d.checks.map((c: Check) => (
        <div key={c.id} className="row">
          {c.result ? <CheckCircle2 className="green" /> : <Circle />}
          <span>
            {pretty(c.description)}
            {!c.result && <p>{c.explanation}</p>}
          </span>
        </div>
      ))}
    </div>
  );
  const controls = editable ? (
    <div className="stack">
      <button
        disabled={!d.valid || !!busy}
        className="primary"
        onClick={() => act(path + "/submit", null)}
      >
        Submit for review <Send />
      </button>
      <button onClick={() => open("Request expert review")}>
        Escalate to reviewer <ArrowUpRight />
      </button>
    </div>
  ) : null;
  return (
    <>
      <div className="row between wrapline titlebar">
        <Link className="row" to="/tasks">
          <ArrowLeft />
          {worker ? "Work orders" : "Review queue"}
        </Link>
        <span className="badge">{pretty(d.state)}</span>
        <button onClick={() => open("Report preview")}>
          <FileText />
          Preview report
        </button>
      </div>
      <div className="workspace">
        <aside className="stack">
          <section className="panel stack">
            <small>
              {d.order.fictional ? "FICTIONAL · " : ""}
              {id}
            </small>
            <h2>{d.pack.name}</h2>
            <p>{d.order.location}</p>
            <dl>
              <dt>Expected ID</dt>
              <dd>{d.order.meter_id}</dd>
              <dt>Previous reading</dt>
              <dd>{d.order.previous_reading} m³</dd>
              <dt>Reviewer</dt>
              <dd>{d.reviewer.name}</dd>
            </dl>
            <button onClick={() => open("Order")}>Work order details</button>
          </section>
          <details open className="panel">
            <summary>
              Checklist · {done}/{checklist.length}
            </summary>
            <progress value={done} max={checklist.length} />
            <div className="stack">
              {checklist.map((c) => (
                <div className="row" key={c.label}>
                  {c.done ? <CheckCircle2 className="green" /> : <Circle />}
                  {c.label}
                </div>
              ))}
            </div>
          </details>
          <div className="panel stack">
            {downloads}
            {!d.valid && controls}
            <button onClick={() => open("Audit timeline")}>
              Audit timeline
            </button>
          </div>
        </aside>
        <div className="stack centerpane">
          <section className="panel stack">
            <div className="row between wrapline">
              <h2>{worker ? "Field assistant" : "Case review"}</h2>
              {editable && <Language value={lang} set={language} />}
            </div>
            {d.comments.map((c: any, i: number) => (
              <div key={i} className="warning">
                Reviewer · {c.text}
              </div>
            ))}
            <div
              className="next-step"
              ref={guide}
              aria-live="polite"
              aria-atomic="true"
            >
              {editable && (
                <>
                  <div className="step-count row between">
                    <span>
                      {done} / {checklist.length}{" "}
                      {tr("steps complete", "steps poore", "चरण पूरे")}
                    </span>
                    <progress
                      value={done}
                      max={checklist.length}
                      aria-label="Inspection progress"
                    />
                  </div>
                  {fields.length > 0 && (
                    <div className="receipts">
                      {fields.map((f) => (
                        <button key={f.key + f.id} onClick={() => open(f.id)}>
                          <CheckCircle2 />
                          <span>
                            {f.label} <strong>{f.value}</strong>
                          </span>
                          <small>{saved}</small>
                          <span className="edit">
                            {tr("Edit", "Edit", "बदलें")}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                  {missed && (
                    <div className="warning">
                      {tr(
                        `Note saved. I couldn’t identify a meter ID or reading. Try “${d.order.meter_id}” or “4580”.`,
                        `Note save hua, lekin meter ID ya reading samajh nahi aayi. “${d.order.meter_id}” ya “4580” jaise likhein.`,
                        `नोट सेव हुआ, लेकिन मीटर आईडी या रीडिंग समझ नहीं आई। “${d.order.meter_id}” या “4580” जैसे लिखें।`,
                      )}
                    </div>
                  )}
                </>
              )}
              <div
                className={
                  (attention && editable ? "warning" : "guide") + " row"
                }
              >
                <img src="/drishti.svg" width="30" alt="Drishti AI" />
                <div className="prompt">
                  {editable && (
                    <strong>
                      {attention
                        ? tr("Needs attention", "Check karein", "जाँच करें")
                        : tr("Next step", "Agla step", "अगला कदम")}
                    </strong>
                  )}
                  <div>
                    {locked
                      ? d.state === "REVIEWED"
                        ? "Documentation reviewed."
                        : d.state === "ESCALATED"
                          ? d.prompt
                          : "Submitted for expert review."
                      : prompt}
                  </div>
                  {editable && example && <small>{example}</small>}
                </div>
                {"speechSynthesis" in window && !locked && (
                  <button
                    aria-label="Read guidance aloud"
                    className="ghost icon"
                    onClick={() => {
                      const t = new SpeechSynthesisUtterance(prompt);
                      t.lang = lang === "hi" ? "hi-IN" : "en-IN";
                      speechSynthesis.speak(t);
                    }}
                  >
                    <Volume2 />
                  </button>
                )}
              </div>
              {editable && issueTarget && (
                <button onClick={() => open(issueTarget.id)}>
                  {issueTarget.kind === "note"
                    ? tr("Edit note", "Note edit karein", "नोट बदलें")
                    : issueTarget.kind === "audio"
                      ? "Review transcript"
                      : "Check or replace file"}{" "}
                  <ChevronRight />
                </button>
              )}
              {editable && d.valid && (
                <>
                  <button onClick={() => open("Report preview")}>
                    <FileText />
                    {tr("View dossier", "Report dekhein", "रिपोर्ट देखें")}
                  </button>
                  {controls}
                </>
              )}
            </div>
            {d.issues.slice(1).map((s: string, i: number) => (
              <p key={i} className="warning">
                {s}
              </p>
            ))}
            {d.conflicts.map((c: any) => (
              <div
                key={c.id}
                className={c.status === "open" ? "warning" : "success"}
              >
                <strong>
                  {pretty(c.field)} · {c.status}
                </strong>
                <div className="row wrapline">
                  {c.refs.map((r: Ref) => (
                    <button
                      key={r.id}
                      onClick={() =>
                        open(r.source === "order" ? "Order" : r.id)
                      }
                    >
                      {pretty(r.source)} · {r.value}
                    </button>
                  ))}
                </div>
                <small>
                  {c.status === "open"
                    ? "Open a source to correct or replace it."
                    : new Date(c.history[0].time).toLocaleString()}
                </small>
              </div>
            ))}
            {editable && (
              <>
                <div
                  className={
                    "entry-actions stack" + (photo ? " photo-next" : "")
                  }
                >
                  <div className="composer">
                    <textarea
                      aria-label="Field observation"
                      placeholder={hint}
                      value={text}
                      maxLength={2500}
                      disabled={!!busy}
                      onKeyDown={(e) => {
                        if (
                          e.key === "Enter" &&
                          !e.shiftKey &&
                          !e.nativeEvent.isComposing
                        ) {
                          e.preventDefault();
                          if (text.trim() && !busy) note(text);
                        }
                      }}
                      onChange={(e) => set(e.target.value)}
                    />
                    <button
                      className="primary"
                      aria-label="Send observation"
                      disabled={!text.trim() || !!busy}
                      onClick={() => note(text)}
                    >
                      {busy === saving ? (
                        <LoaderCircle className="spin" />
                      ) : (
                        <Send />
                      )}
                      {busy === saving ? saving : tr("Send", "Bhejein", "भेजें")}
                    </button>
                  </div>
                  <div className="capture">
                    <Recorder send={(f) => upload(f, "audio")} />
                    {picker("image", "Camera", Camera, "image/*", true)}
                  </div>
                  <div
                    className="drop"
                    onDragOver={(v) => v.preventDefault()}
                    onDrop={(v) => {
                      v.preventDefault();
                      const f = v.dataTransfer.files[0];
                      if (f)
                        upload(
                          f,
                          f.type.startsWith("audio")
                            ? "audio"
                            : f.type === "application/pdf"
                              ? "document"
                              : "image",
                        );
                    }}
                  >
                    <small>Drop a file here or select evidence</small>
                    <div className="row wrapline">
                      {picker("image", "Photo", Image, "image/png,image/jpeg")}
                      {picker("audio", "Audio", AudioLines, "audio/*")}
                      {picker(
                        "document",
                        "Document",
                        Paperclip,
                        ".png,.jpg,.jpeg,.pdf",
                      )}
                    </div>
                  </div>
                  {status.demo && (
                    <button
                      className="samples"
                      onClick={() => open("Sample evidence")}
                    >
                      Use sample evidence <ChevronRight />
                    </button>
                  )}
                </div>
              </>
            )}
            {!worker && locked && d.state !== "REVIEWED" && (
              <>
                <label>
                  Reviewer feedback
                  <textarea
                    value={feedback}
                    onChange={(e) => reply(e.target.value)}
                  />
                </label>
                <div className="row wrapline">
                  {["comment", "return", "complete"].map((key, i) => (
                    <button
                      className={i === 2 ? "primary" : ""}
                      disabled={
                        !!busy || !feedback.trim() || (i === 2 && !d.valid)
                      }
                      key={key}
                      onClick={() =>
                        act("/reviews/" + id + "/" + key, { text: feedback })
                      }
                    >
                      {["Comment", "Return to worker", "Mark reviewed"][i]}
                    </button>
                  ))}
                </div>
              </>
            )}
          </section>
          <section className="panel stack">
            <h2>Evidence · {active.length}</h2>
            {!evidence.length && (
              <p>Added notes, recordings and files will appear here.</p>
            )}
            {[...evidence].reverse().map((e) => (
              <button
                key={e.id}
                className="evidence"
                onClick={() => open(e.id)}
              >
                {e.mime.startsWith("image/") ? (
                  <img alt="" src={base + path + "/files/" + e.id} />
                ) : (
                  <FileText />
                )}
                <div>
                  <strong>{e.name}</strong>
                  <p>
                    {e.replaced_by
                      ? "Superseded"
                      : e.error ||
                        e.provider +
                          " · " +
                          Object.values(e.fields).join(" · ")}
                  </p>
                </div>
                <ChevronRight />
              </button>
            ))}
          </section>
        </div>
        <aside className="stack">
          <section className="panel stack">
            <h2>Observations</h2>
            {facts}
          </section>
          <details className="panel">
            <summary>Validation · {d.valid ? "Passed" : "Pending"}</summary>
            {checks}
          </details>
          <p>{d.disclaimer}</p>
        </aside>
      </div>
      {modal &&
        (item ? (
          <Explorer
            item={item}
            url={base + path + "/files/" + item.id}
            close={() => open("")}
            editable={editable}
            send={upload}
            save={note}
            busy={!!busy}
          />
        ) : (
          <Modal title={modal} close={() => open("")}>
            <div className="stack">
              {modal === "Order" && (
                <>
                  <p>{d.pack.description}</p>
                  <p>
                    Task pack {d.pack.id} · v{d.pack.version}
                  </p>
                  {Object.entries(d.order).map(([k, v]) => (
                    <div key={k}>
                      {pretty(k)} · {String(v)}
                    </div>
                  ))}
                </>
              )}
              {modal === "Audit timeline" &&
                d.audit.map((e: any, i: number) => (
                  <p key={i}>
                    {new Date(e.time).toLocaleString()} · {e.actor} ·{" "}
                    {pretty(e.action)} {e.detail}
                  </p>
                ))}
              {modal === "Report preview" && (
                <>
                  <h3>
                    {d.pack.report_title} · {id}
                  </h3>
                  <small>{pretty(d.state)}</small>
                  {facts}
                  {checks}
                  <p>{d.disclaimer}</p>
                  {downloads}
                  {controls}
                </>
              )}
              {modal === "Request expert review" && (
                <>
                  <label>
                    Reason for escalation
                    <textarea
                      value={feedback}
                      onChange={(e) => reply(e.target.value)}
                    />
                  </label>
                  <button
                    className="primary"
                    disabled={!feedback.trim() || !!busy}
                    onClick={() => act(path + "/escalate", { text: feedback })}
                  >
                    Request review
                  </button>
                </>
              )}
              {modal === "Sample evidence" && (
                <>
                  <p>
                    Synthetic examples for WO-1024. All files run through the
                    configured processing pipeline.
                  </p>
                  <button
                    onClick={() => {
                      set(
                        "Meter number WM ek zero do chaar hai aur reading four five eight zero hai.",
                      );
                      open("");
                    }}
                  >
                    Insert Hinglish note
                  </button>
                  {[
                    "clear.png",
                    "blur.png",
                    "conflict.png",
                    "mismatch.png",
                    "note.wav",
                    "noisy.wav",
                    "order.pdf",
                  ].map((name, i) => (
                    <button
                      key={name}
                      disabled={!!busy}
                      onClick={async () => {
                        const r = await fetch(base + "/samples/" + name);
                        const b = await r.blob();
                        upload(
                          new File([b], name, { type: b.type }),
                          i < 4 ? "image" : i < 6 ? "audio" : "document",
                          i < 4
                            ? active.findLast(
                                (e) => e.kind === "image" && !!e.error,
                              )?.id
                            : undefined,
                        );
                      }}
                    >
                      {
                        [
                          "Clear display",
                          "Blurred display",
                          "Conflicting display",
                          "Different meter ID",
                          "Speech recording",
                          "Noisy speech",
                          "Work order PDF",
                        ][i]
                      }
                    </button>
                  ))}
                </>
              )}
            </div>
          </Modal>
        ))}
      {(busy || alert || toast) && (
        <div className="toast row" role="status">
          {busy && <LoaderCircle className="spin" />}
          {busy || alert || toast}
          {alert && <button onClick={() => show("")}>Dismiss</button>}
        </div>
      )}
    </>
  );
}
