import { useRef, useEffect, useState } from "react";
import { Mic, Pause, Play, Square, X } from "lucide-react";
export function Recorder({ send }: { send: (f: File) => void }) {
  const rec = useRef<MediaRecorder | null>(null),
    canvas = useRef<HTMLCanvasElement>(null),
    clean = useRef(() => {});
  const [state, set] = useState("idle"),
    [error, show] = useState("");
  useEffect(() => () => clean.current(), []);
  async function start() {
    show("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
      });
      clean.current = () => stream.getTracks().forEach((t) => t.stop());
      const ctx = new AudioContext(),
        a = ctx.createAnalyser();
      ctx.createMediaStreamSource(stream).connect(a);
      const r = (rec.current = new MediaRecorder(stream));
      const chunks: Blob[] = [];
      r.ondataavailable = (e) => chunks.push(e.data);
      r.onstop = () =>
        send(
          new File(
            chunks,
            [r.mimeType.includes("mp4") ? "voice.mp4" : "voice.webm"].join(""),
            { type: r.mimeType },
          ),
        );
      r.start();
      set("recording");
      let frame = 0;
      const timer = setTimeout(() => stop(false), 88000);
      clean.current = () => {
        clearTimeout(timer);
        cancelAnimationFrame(frame);
        stream.getTracks().forEach((t) => t.stop());
        ctx.close();
      };
      const signal = new Uint8Array(a.fftSize);
      function paint() {
        frame = requestAnimationFrame(paint);
        const g = canvas.current?.getContext("2d");
        if (!g || r.state === "paused") return;
        a.getByteTimeDomainData(signal);
        g.clearRect(0, 0, 280, 48);
        g.strokeStyle = "#0d9488";
        g.beginPath();
        signal.forEach((v, i) =>
          g.lineTo((280 * i) / signal.length, 24 + (v - 128) * 0.8),
        );
        g.stroke();
      }
      paint();
    } catch {
      clean.current();
      show(
        "Microphone unavailable. Check permissions, upload audio or type your note.",
      );
    }
  }
  function stop(cancel: boolean) {
    if (cancel) rec.current!.onstop = null;
    rec.current!.stop();
    clean.current();
    set("idle");
  }
  return (
    <div className="record">
      {state === "idle" ? (
        <button className="primary" onClick={start}>
          <Mic />
          Record voice
        </button>
      ) : (
        <>
          <canvas width="280" height="48" ref={canvas} />
          <div className="row">
            <button
              onClick={() => {
                if (state === "paused") {
                  rec.current?.resume();
                  set("recording");
                } else {
                  rec.current?.pause();
                  set("paused");
                }
              }}
            >
              {state === "paused" ? <Play /> : <Pause />}
              {state === "paused" ? "Resume" : "Pause"}
            </button>
            <button onClick={() => stop(false)}>
              <Square />
              Stop
            </button>
            <button aria-label="Cancel" onClick={() => stop(true)}>
              <X />
            </button>
          </div>
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}
