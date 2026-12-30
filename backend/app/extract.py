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
        if x in WORDS or (x.isdigit() and len(x) == 1):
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
