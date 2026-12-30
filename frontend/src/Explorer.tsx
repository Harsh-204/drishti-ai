import { useState, useRef } from "react";
import { RotateCw, Crop } from "lucide-react";
import { Modal, pretty } from "./core";
export type Source = {
  id: string;
  kind: string;
  name: string;
  mime: string;
  text: string;
  normalized: string;
  fields: Record<string, string | number>;
  replaced_by?: string;
  replaces?: string;
  error: string;
  provider: string;
  model: string;
  confidence: string;
  boxes: { rect: number[]; text: string; score: number }[];
  pages?: { page: number; text: string }[];
  quality?: Record<string, number | string[]>;
  processed?: string;
  latency: number;
  time: string;
};
export function Explorer({
  item: e,
  url,
  close,
  send,
  save,
  editable,
  busy,
}: {
  item: Source;
  url: string;
  close: () => void;
  send: (file: File, kind: string, id: string) => void;
  save: (text: string, id: string) => void;
  editable: boolean;
  busy: boolean;
}) {
  const [text, edit] = useState(e.text),
    [processed, toggle] = useState(false),
    [boxes, show] = useState(true),
    [zoom, scale] = useState(1),
    [region, set] = useState([0, 0, 1, 1]),
    [crop, select] = useState(false);
  const img = useRef<HTMLImageElement>(null),
    anchor = useRef<number[]>([]);
  const can = editable && !e.replaced_by && !busy;
  function transform(rotate: boolean) {
    const i = img.current!,
      canvas = document.createElement("canvas");
    const [x, y, w, h] = rotate ? [0, 0, 1, 1] : region;
    canvas.width = i.naturalWidth * (rotate ? h : w);
    canvas.height = i.naturalHeight * (rotate ? w : h);
    const ctx = canvas.getContext("2d")!;
    if (rotate) {
      ctx.translate(canvas.width, 0);
      ctx.rotate(Math.PI / 2);
    }
    ctx.drawImage(
      i,
      x * i.naturalWidth,
      y * i.naturalHeight,
      w * i.naturalWidth,
      h * i.naturalHeight,
      0,
      0,
      w * i.naturalWidth,
      h * i.naturalHeight,
    );
    canvas.toBlob((blob) => {
      if (blob)
        send(
          new File([blob], "adjusted.png", { type: "image/png" }),
          e.kind,
          e.id,
        );
    });
  }
  return (
    <Modal title={e.name} close={close}>
      <div className="stack">
        <small>
          {e.id} · {new Date(e.time).toLocaleString()}{" "}
          {e.replaced_by ? "· Superseded" : ""}
        </small>
        {e.mime.startsWith("image/") && (
          <>
            <div className="row wrapline">
              <label>
                Zoom
                <input
                  type="range"
                  min={1}
                  max={3}
                  step=".1"
                  value={zoom}
                  onChange={(v) => scale(+v.target.value)}
                />
              </label>
              {e.processed && (
                <button onClick={() => toggle(!processed)}>
                  {processed ? "Original" : "Processed"}
                </button>
              )}
              {!!e.boxes.length && (
                <button onClick={() => show(!boxes)}>
                  {boxes ? "Hide boxes" : "OCR boxes"}
                </button>
              )}
            </div>
            <div className="scroll">
              <div
                className={"photo " + (crop ? "cropping" : "")}
                style={{ width: zoom * 100 + "%" }}
                onPointerDown={(v) => {
                  if (!crop) return;
                  v.currentTarget.setPointerCapture(v.pointerId);
                  const r = v.currentTarget.getBoundingClientRect();
                  anchor.current = [
                    (v.clientX - r.x) / r.width,
                    (v.clientY - r.y) / r.height,
                  ];
                }}
                onPointerMove={(v) => {
                  if (!crop || !v.currentTarget.hasPointerCapture(v.pointerId))
                    return;
                  const r = v.currentTarget.getBoundingClientRect(),
                    [x, y] = anchor.current,
                    u = Math.min(1, Math.max(0, (v.clientX - r.x) / r.width)),
                    w = Math.min(1, Math.max(0, (v.clientY - r.y) / r.height));
                  set([
                    Math.min(x, u),
                    Math.min(y, w),
                    Math.abs(x - u),
                    Math.abs(y - w),
                  ]);
                }}
              >
                <img
                  ref={img}
                  draggable={false}
                  src={url + (processed ? "?processed=true" : "")}
                  alt={e.name}
                />
                {boxes &&
                  e.boxes.map(({ rect: [y, x, h, w], text, score }, i) => (
                    <i
                      key={i}
                      title={text + " · OCR score " + score}
                      style={{
                        left: x * 100 + "%",
                        top: y * 100 + "%",
                        width: w * 100 + "%",
                        height: h * 100 + "%",
                      }}
                    />
                  ))}
                {crop && (
                  <i
                    style={{
                      left: region[0] * 100 + "%",
                      top: region[1] * 100 + "%",
                      width: region[2] * 100 + "%",
                      height: region[3] * 100 + "%",
                      border: "2px dashed orange",
                    }}
                  />
                )}
              </div>
            </div>
            {can && (
              <div className="row wrapline">
                <button onClick={() => transform(true)}>
                  <RotateCw />
                  Rotate & replace
                </button>
                <button onClick={() => select(!crop)}>
                  <Crop />
                  {crop ? "Cancel crop" : "Select region"}
                </button>
                {crop && (
                  <>
                    <p>Drag over the image to select a region.</p>
                    <button
                      disabled={region[2] < 0.05 || region[3] < 0.05}
                      onClick={() => transform(false)}
                    >
                      Crop & replace
                    </button>
                  </>
                )}
              </div>
            )}
          </>
        )}
        {e.kind === "audio" && <audio controls src={url} />}
        {e.mime === "application/pdf" && <iframe title="Document" src={url} />}
        {e.error && <div className="warning">{e.error}</div>}
        {can && ["audio", "note"].includes(e.kind) ? (
          <>
            <label>
              {e.kind === "audio" ? "Transcript" : "Field note"}
              <textarea value={text} onChange={(v) => edit(v.target.value)} />
            </label>
            <button
              className="primary"
              disabled={!text.trim()}
              onClick={() => save(text, e.id)}
            >
              {e.kind === "audio" ? "Confirm transcript" : "Save correction"}
            </button>
          </>
        ) : (
          <p className="preserve">{e.text}</p>
        )}
        {e.normalized && <p>Normalized · {e.normalized}</p>}
        {e.pages?.map((p) => (
          <details key={p.page}>
            <summary>Page {p.page}</summary>
            {p.text}
          </details>
        ))}
        <p>
          {e.provider} · {e.model} · {e.latency} ms
          <br />
          Confidence · {e.confidence}
        </p>
        {e.quality && (
          <p>
            {Object.entries(e.quality)
              .map(([k, v]) => pretty(k) + " " + v)
              .join(" · ")}
          </p>
        )}
        {Object.entries(e.fields).map(([k, v]) => (
          <strong key={k}>
            {pretty(k)} · {v}
          </strong>
        ))}
        {can && e.kind !== "note" && (
          <>
            <label>
              Replace original
              <input
                type="file"
                onChange={(v) => {
                  const f = v.target.files?.[0];
                  if (f) send(f, e.kind, e.id);
                }}
              />
            </label>
            {e.error && (
              <button
                onClick={async () => {
                  const blob = await (await fetch(url)).blob();
                  send(
                    new File([blob], e.name, { type: e.mime }),
                    e.kind,
                    e.id,
                  );
                }}
              >
                Retry processing
              </button>
            )}
          </>
        )}
      </div>
    </Modal>
  );
}
