import re

WORDS = {}
for i, row in enumerate(
    [
        "zero shunya शून्य oh",
        "one ek एक",
        "two do दो",
        "three teen तीन",
        "four chaar char चार",
        "five paanch panch पांच पाँच",
        "six che chhe छह छः",
        "seven saat सात",
        "eight aath आठ",
        "nine nau नौ",
        "ten das दस",
    ]
):
    WORDS.update(dict.fromkeys(row.split(), i))
for n, row in [
    (20, "twenty bees बीस"),
    (30, "thirty tees तीस"),
    (40, "forty chalis चालीस"),
    (50, "fifty pachaas pachas पचास"),
    (60, "sixty साठ"),
    (70, "seventy सत्तर"),
    (80, "eighty अस्सी"),
    (90, "ninety नब्बे"),
    (100, "hundred sau सौ"),
    (1000, "thousand hazaar hazar हज़ार हजार"),
]:
    WORDS.update(dict.fromkeys(row.split(), n))


def number(parts):
    if all(x < 10 for x in parts):
        return "".join(map(str, parts))
    a = b = 0
    for x in parts:
        if x == 1000:
            a += (b or 1) * x
            b = 0
        elif x == 100:
            b = (b or 1) * 100
        else:
            b += x
    return str(a + b)


def normalize(text):
    text = text.lower().translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    text = re.sub(r"डब्ल्यू\s*एम|double\s*u\s*m|w\s+m\b", "wm", text)
    text = re.sub(r"\bwm(?=\d)", "wm ", text)
    tokens = re.findall(r"[a-z]+|[\u0900-\u097f]+|\d+|[^\s]", text)
    out = []
    parts = []
    for x in tokens + [""]:
        if x in WORDS or (x.isdecimal() and len(x) == 1):
            parts.append(WORDS[x] if x in WORDS else int(x))
        else:
            if parts:
                out.append(number(parts))
                parts = []
            out.append(x)
    return " ".join(out).strip()


def extract(text):
    n = normalize(text)
    result = {}

    def take(k, pattern):
        m = re.search(pattern, n)
        if m:
            result[k] = m[1].upper()

    take("meter_id", r"\bwm\s*[-:]?\s*(\d{3,12})\b")
    if "meter_id" in result:
        result["meter_id"] = "WM" + result["meter_id"]
    take("work_order_id", r"\bwo\s*[-:]?\s*(\d+)")
    if "work_order_id" in result:
        result["work_order_id"] = "WO-" + result["work_order_id"]
    value = r"\s*(?:[:=]|is|hai|है)?\s*(\d{1,10})(?!\d|\s*[.,]\s*\d)"
    prev = r"(?:previous|last|pichli|पिछली|पुरानी)\s*(?:reading|रीडिंग)?" + value
    take("previous_reading", prev)
    n = re.sub(prev, " ", n)
    take("current_reading", r"(?:reading|display|रीडिंग|रिडिंग|रीडिग)" + value)
    correction = re.search(
        r"\d+\s*,?\s*(?:nahi[n]?|no|नहीं|नही|sorry)\s*,?\s*(\d+)\b", n
    )
    if correction:
        result["current_reading"] = correction[1]
    if re.search(r"\bm\s*(?:³|3|\^ 3)|cubic met", n):
        result["unit"] = "m³"
    for k in ("assigned_task", "instructions", "required_evidence"):
        m = re.search(
            r"^" + k.replace("_", " ") + r"\s*:\s*(.+)$",
            text,
            re.IGNORECASE | re.MULTILINE,
        )
        if m:
            result[k] = m[1][:150]
    for key in ("current_reading", "previous_reading"):
        if key in result:
            result[key] = int(result[key])
    return result


def flagged(text):
    return bool(
        re.search(
            r"galat|wrong (?:photo|meter)|not clear|clear nahi|unclear|धुंधली|गलत",
            text,
            re.IGNORECASE,
        )
    )


# Only a worker-entered note can be a shorthand reading. A lone number in an
# uploaded document or OCR output could be an unrelated serial or page number.
_DEVICE = r"\bwm\s*[-:]?\s*\d{3,12}\b"
_UNIT = r"(?:\bm\s*(?:³|3|\^ 3)\b|cubic meters?|units?|यूनिट)"
_READING = r"(?:reading|display|रीडिंग|रिडिंग|रीडिग)"
_PREVIOUS = r"(?:previous|last|pichli|पिछली|पुरानी)\s*(?:reading|रीडिंग)?\s*(?:[:=]|is|hai|है)?\s*\d+"


def extract_note(text):
    fields = extract(text)
    n = normalize(text)
    # Keep IDs, units and explicitly labelled previous readings out of the
    # candidates, even when the user types a compact "WM1024 4580" pair.
    devices = re.findall(_DEVICE, n)
    body = re.sub(_DEVICE, " ", n)
    body = re.sub(_PREVIOUS, " ", body)
    body = re.sub(_UNIT, " ", body).strip().rstrip(".,").strip()
    if devices:
        body = body.removeprefix(",").strip()
    numbers = re.findall(r"\d+", body)
    correction = re.search(
        r"\d+\s*,?\s*(?:nahi[n]?|no|नहीं|नही|sorry)\s*,?\s*\d+\b", body
    )
    if len(devices) > 1 or (
        len(numbers) > 1 and not (correction and len(numbers) == 2)
    ):
        # A choice between readings is not a confirmation of the first value.
        fields.pop("current_reading", None)
        if len(devices) > 1:
            fields.pop("meter_id", None)
        return (
            fields,
            "Enter one meter ID and one whole reading. Edit this note to clarify.",
        )
    if correction or "previous_reading" in fields or "work_order_id" in fields:
        return fields, ""
    if (
        re.search(r"\b(?:maybe|perhaps|shayad|nahi[n]?|not|शायद|नहीं)\b|\?", n)
        and numbers
    ):
        fields.pop("current_reading", None)
        return fields, "Confirm the reading on the meter, then edit this note."
    if "current_reading" not in fields:
        m = re.fullmatch(
            rf"(?:{_READING}\s*(?:is|hai|है)?\s*[:=]?\s*)?(\d{{1,10}})"
            rf"(?:\s+(?:ki\s+)?{_READING})?(?:\s+(?:hai|h|है))?",
            body,
        )
        if m and (
            len(m[1]) > 1
            or any(c.isdecimal() for c in text)
            or re.search(_READING, body)
        ):
            fields["current_reading"] = int(m[1])
    return fields, ""
