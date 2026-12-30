import re
from datetime import UTC, datetime
from operator import eq, ge, gt, le
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, model_validator


def uid():
    return uuid4().hex[:16]


def now():
    return datetime.now(UTC).isoformat()


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Step(Strict):
    label: str
    source: Literal["note", "document", "image"]
    fields: list[str]


class Calculation(Strict):
    name: str
    left: str
    right: str
    unit: str


class Rule(Strict):
    id: str
    description: str
    operator: Literal["gte", "gt", "eq", "lte"]
    left: str
    right: str


class Pack(Strict):
    id: str
    version: str
    name: str
    description: str
    fields: dict[str, Literal["integer", "text", "id"]]
    required_fields: list[str]
    checklist: list[Step]
    rules: list[Rule]
    calculations: list[Calculation]
    escalate: list[str]
    prompts: dict[str, list[str]]
    report_title: str

    @model_validator(mode="after")
    def verify(self):
        for key in self.required_fields + [f for s in self.checklist for f in s.fields]:
            if key not in self.fields:
                raise ValueError("Undefined field " + key)
        for rule in self.rules + self.calculations:
            if any(self.fields.get(f) != "integer" for f in [rule.left, rule.right]):
                raise ValueError("Numeric operands required")
        if not self.checklist or any(
            len(self.prompts.get(lang, [])) != len(self.checklist)
            for lang in ["en", "hi"]
        ):
            raise ValueError("Provide one prompt per step")
        return self


def event(d, actor, action, detail=""):
    d["audit"].append(dict(time=now(), actor=actor, action=action, detail=detail))


def state(d, status):
    if d["state"] != status:
        d["state"] = status
        event(d, "Drishti AI", status)


def professional(text, pack):
    return bool(
        re.search(
            r"\b(?:"
            + "|".join(
                map(
                    re.escape,
                    pack.escalate
                    + [
                        "safety",
                        "diagnosis",
                        "certification",
                        "unsafe",
                        "lawful",
                        "hazardous",
                        "safe",
                    ],
                )
            )
            + r")\b",
            text,
            re.IGNORECASE,
        )
    )


def assess(d, actor):
    p = Pack.model_validate(d["pack"])
    state(d, "VALIDATING")
    facts = {
        k: [dict(source="order", id=d["id"], value=v)]
        for k, v in d["order"].items()
        if k in p.fields
    }
    active = [e for e in d["evidence"] if not e.get("replaced_by")]
    issues = []
    checks = []
    missing = []
    found = set()

    def test(key, label, inputs, ok, action):
        checks.append(
            dict(
                id=key,
                description=label,
                inputs=inputs,
                result=ok,
                explanation="Requirement met" if ok else action,
                next="Continue" if ok else action,
            )
        )

    for e in active:
        problem = e.get("error") or (
            "Confirm or edit the transcript" if not e["confirmed"] else ""
        )
        if problem:
            issues.append(problem)
        test("source-" + e["id"], e["name"], e.get("quality", {}), not problem, problem)
        if e["confirmed"]:
            for k, v in e["fields"].items():
                if k in p.fields:
                    facts.setdefault(k, []).append(
                        dict(source=e["kind"], id=e["id"], value=v)
                    )
    values = {}
    for k, refs in facts.items():
        vals = {r["value"] for r in refs}
        if len(vals) == 1:
            v = refs[0]["value"]
            if (p.fields[k] == "integer" and type(v) is not int) or (
                p.fields[k] == "id" and not re.fullmatch("WM[0-9]{3,12}", str(v))
            ):
                issues.append("Check format for " + k)
            else:
                values[k] = v
        else:
            found.add(k)
            if not any(
                c["status"] == "open" and c["refs"] == refs and c["field"] == k
                for c in d["conflicts"]
            ):
                d["conflicts"].append(
                    dict(
                        id=uid(),
                        field=k,
                        refs=refs,
                        time=now(),
                        rule="agreement",
                        severity="Blocking",
                        status="open",
                        history=[],
                    )
                )
            issues.append(
                k.replace("_", " ").capitalize()
                + " differs. "
                + ", ".join(f"{r['source']} shows {r['value']}" for r in refs)
                + ". Correct the source or request review."
            )
    for c in d["conflicts"]:
        if c["status"] == "open" and (
            c["field"] not in found or facts[c["field"]] != c["refs"]
        ):
            c["status"] = "resolved" if c["field"] in values else "superseded"
            c["history"].append(
                dict(time=now(), actor=actor, updated=facts.get(c["field"], []))
            )
    test(
        "agreement",
        "Sources agree",
        sorted(found),
        not found,
        "Review conflicting sources",
    )
    checklist = []
    prompts = {}
    for i, s in enumerate(p.checklist):
        sources = [
            e
            for e in active
            if e["confirmed"]
            and not e.get("error")
            and (e["kind"] == s.source or (s.source == "note" and e["kind"] == "audio"))
        ]
        ok = bool(sources) and all(
            any(f in e["fields"] for e in sources) for f in s.fields
        )
        checklist.append(dict(label=s.label, done=ok))
        test(f"C{i + 1}", s.label, [x["id"] for x in sources], ok, s.label)
        if not ok:
            missing.append(s.label)
            if not prompts:
                prompts = {lang: q[i] for lang, q in p.prompts.items()}
    for f in p.required_fields:
        if f not in facts:
            missing.append("Missing " + f.replace("_", " "))
        test("required-" + f, f, facts.get(f, []), f in values, "Confirm " + f)
    for r in p.rules:
        a, b = values.get(r.left), values.get(r.right)
        ok = (
            a is not None
            and b is not None
            and {"gte": ge, "gt": gt, "eq": eq, "lte": le}[r.operator](a, b)
        )
        test(r.id, r.description, [a, b], ok, "Check values or escalate")
        if not ok and None not in (a, b):
            issues.append(r.description + ". Check for rollover or request review.")
    valid = all(c["result"] for c in checks)
    calculations = {
        c.name: f"{values[c.left] - values[c.right]} {c.unit}"
        for c in p.calculations
        if valid and c.left in values and c.right in values
    }
    prompt = (issues or [prompts.get("en")] or missing)[0] or (
        missing
        or ["All checks passed. Preview the dossier and submit for expert review."]
    )[0]
    d.update(
        checklist=checklist,
        valid=valid,
        issues=issues,
        missing=missing,
        checks=checks,
        values=values,
        facts=facts,
        calculations=calculations,
        prompt=prompt,
        prompt_hi=prompt if issues else prompts.get("hi", prompt),
    )
    state(
        d,
        "READY_FOR_REVIEW"
        if valid
        else "CLARIFICATION_REQUIRED"
        if issues
        else "COLLECTING_OBSERVATIONS"
        if not active
        else "COLLECTING_EVIDENCE",
    )
