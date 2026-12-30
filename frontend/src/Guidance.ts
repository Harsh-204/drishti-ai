import type { Source } from "./Explorer";
type Step = { source: string; fields: string[] };
type InspectionState = {
  pack: { id: string; checklist: Step[] };
  checklist: { done: boolean }[];
  state: string;
  prompt: string;
  prompt_hi: string;
  issues: string[];
  valid: boolean;
  order: { meter_id: string };
  evidence: Source[];
};
export function guidance(d: InspectionState, lang: string) {
  const tr = (en: string, hinglish: string, hi: string) =>
    lang === "hi" ? hi : lang === "auto" ? hinglish : en;
  const active = d.evidence.filter((e) => !e.replaced_by);
  const notes = active.filter((e) => e.kind === "note");
  const last = active.at(-1);
  const problem = active.find((e) => e.error || e.kind === "audio");
  const missed =
    last?.kind === "note" &&
    !last.error &&
    !(
      "current_reading" in last.fields ||
      "meter_id" in last.fields ||
      "previous_reading" in last.fields
    );
  const pending = d.pack.checklist.filter((_, i) => !d.checklist[i].done);
  const next = pending[0];
  const water = d.pack.id === "water_meter_verification";
  const attention = d.issues.length > 0;
  const photo = !attention && next?.source === "image";
  const fallback = lang === "hi" ? d.prompt_hi : d.prompt;
  const fields = [
    ["meter_id", tr("Meter ID", "Meter ID", "मीटर आईडी")],
    ["current_reading", tr("Reading", "Reading", "रीडिंग")],
    [
      "previous_reading",
      tr("Previous reading", "Pichhli reading", "पिछली रीडिंग"),
    ],
  ].flatMap(([key, label]) => {
    const entries = notes.filter((e) => e.fields[key] != null);
    return entries
      .filter(
        (e, i) =>
          entries.findIndex((x) => x.fields[key] === e.fields[key]) === i,
      )
      .map((e) => ({ id: e.id, key, label, value: e.fields[key] }));
  });
  let instruction = fallback;
  let hint = tr("Add a field note", "Apna note likhein", "नोट लिखें");
  if (water && !attention && next?.source === "note") {
    if (next.fields.includes("meter_id")) {
      const both = pending.some(
        (s) => s.source === "note" && s.fields.includes("current_reading"),
      );
      instruction = both
        ? tr(
            "Enter the ID printed on the meter and the current reading. You can send them separately.",
            "Meter par likhi ID aur abhi ki reading bhejein. Dono alag bhi bhej sakte hain.",
            "मीटर पर लिखी आईडी और अभी की रीडिंग भेजें। दोनों अलग भी भेज सकते हैं।",
          )
        : tr(
            "Type the ID printed on the meter, including WM.",
            "Ab meter par likhi ID bhejein. WM bhi likhein.",
            "अब मीटर पर लिखी आईडी भेजें। WM भी लिखें।",
          );
      hint = both ? "WM…  " + tr("reading", "reading", "रीडिंग") + " …" : "WM…";
    } else if (next.fields.includes("current_reading")) {
      instruction = tr(
        "Enter the current reading in whole units. Just the digits are enough.",
        "Ab meter ki current reading bhejein. Sirf number likhna kaafi hai.",
        "अब मीटर की रीडिंग भेजें। सिर्फ़ पूरे अंक लिखें।",
      );
      hint = tr("Current reading", "Abhi ki reading", "अभी की रीडिंग");
    }
  } else if (water && photo) {
    const needs = pending
      .filter((s) => s.source === "image")
      .flatMap((s) => s.fields);
    const what =
      needs.includes("meter_id") && needs.includes("current_reading")
        ? tr(
            "the meter ID and reading",
            "Meter ID aur reading",
            "मीटर आईडी और रीडिंग",
          )
        : needs.includes("meter_id")
          ? tr("the meter ID", "Meter ID", "मीटर आईडी")
          : tr("the reading", "Reading", "रीडिंग");
    instruction = tr(
      "Add a clear photo showing " + what + ".",
      what + " ki clear photo upload karein.",
      what + " की साफ़ फ़ोटो अपलोड करें।",
    );
  } else if (d.valid && d.state === "READY_FOR_REVIEW") {
    instruction = tr(
      "All checks passed. Preview your report, then submit it for review.",
      "Sab checks pass ho gaye. Report dekhein aur review ke liye bhejein.",
      "सभी जाँच पूरी हैं। रिपोर्ट देखें और समीक्षा के लिए भेजें।",
    );
  }
  const example =
    water && !attention && next?.source === "note"
      ? tr("Example", "Jaise", "उदाहरण") +
        " · " +
        (next.fields.includes("meter_id") ? d.order.meter_id : "4580")
      : null;
  return {
    tr,
    fields,
    photo,
    instruction,
    hint,
    example,
    problem,
    attention,
    missed: water && missed ? last : null,
  };
}
