from base64 import b64encode
from html import escape
from io import BytesIO

from PIL import Image
from weasyprint import HTML

from .providers import read
from .settings import ROOT


def readable(v):
    if isinstance(v, dict):
        if "source" in v and "value" in v:
            return f"{v['source']} {v['value']}"
        return (
            " · ".join(
                k.replace("_", " ") + " " + readable(val)
                for k, val in v.items()
                if val != [] and val != ""
            )
            or "—"
        )
    if isinstance(v, list):
        return ", ".join(map(readable, v)) or "—"
    if isinstance(v, bool):
        return "Yes" if v else "No"
    return str(v)


def esc(v):
    return escape(readable(v))


def table(rows):
    return (
        "<table>"
        + "".join(
            "<tr>" + "".join("<td>" + esc(v) + "</td>" for v in row) + "</tr>"
            for row in rows
        )
        + "</table>"
    )


def pdf(d):
    logo = b64encode((ROOT / "frontend/public/drishti.svg").read_bytes()).decode()
    content = f"""<style>@page{{size:A4;margin:18mm;@bottom-right{{content:'Drishti AI     /     ' counter(page) ' of ' counter(pages);font:9pt sans-serif;color:#586877}}}}
    body{{font:10pt/1.5 'DejaVu Sans','Noto Sans Devanagari',sans-serif;color:#172734;overflow-wrap:anywhere}}
    header{{color:#0f766e;font-size:15pt;font-weight:bold;border-bottom:2px solid;padding-bottom:12px}}header img{{vertical-align:middle;width:36px}}
    h1{{letter-spacing:-1px;margin-bottom:6px}}h2{{color:#0f766e;font-size:13pt;break-after:avoid}}
    table{{table-layout:fixed;border-collapse:collapse;width:100%;font-size:9pt}}tr{{break-inside:avoid;border-bottom:1px solid #dde4ec}}td{{padding:6px;vertical-align:top}}td:first-child{{background:#f3f7f9;width:26%}}aside{{padding:12px;background:#e5f6f2}}section{{break-inside:avoid}}small{{color:#53647a}}</style>
    <header><img src="data:image/svg+xml;base64,{logo}"> Drishti AI　 <small>See. Verify. Resolve.</small></header>
    <h1>{esc(d["pack"]["report_title"])}</h1>
    <small>{d["report_id"]} · {esc(d["id"])} · Pack {esc(d["pack"]["version"])} · {d["generated"][:19]} UTC</small>
    <p>{esc(d["worker"]["name"])} → {esc(d["reviewer"]["name"])}</p>
    <aside><b>{d["state"].replace("_", " ")}</b> · {esc(d["prompt"])}<br>{esc(d["disclaimer"])}</aside>
    <h2>Work order</h2>""" + table(d["order"].items())
    content += (
        "<h2>Observations and sources</h2>"
        + table(
            [
                (k, r["value"], r["source"], r["id"])
                for k, refs in d["facts"].items()
                for r in refs
            ]
        )
        + table(d["calculations"].items())
    )
    content += "<h2>Checklist</h2>" + table(
        [("Done" if c["done"] else "Missing", c["label"]) for c in d["checklist"]]
    )
    content += "<h2>Validation</h2>" + table(
        [
            (c["id"], c["description"], c["inputs"], c["explanation"])
            for c in d["checks"]
        ]
    )
    content += "<h2>Evidence history</h2>"
    for e in d["evidence"]:
        content += "<section><b>" + esc(e["name"]) + " · " + e["id"] + "</b><br>"
        if e["mime"].startswith("image/"):
            im = Image.open(BytesIO(read(e["file"])))
            im.thumbnail((260, 150))
            buf = BytesIO()
            im.save(buf, "PNG")
            content += (
                '<img width="185" src="data:image/png;base64,'
                + b64encode(buf.getvalue()).decode()
                + '">'
            )
        content += (
            "<p>"
            + esc(e["text"])
            + "</p>"
            + table(
                [
                    (k, e[k])
                    for k in (
                        "time",
                        "provider",
                        "model",
                        "confidence",
                        "quality",
                        "error",
                        "fields",
                        "confirmed",
                        "replaced_by",
                    )
                    if e.get(k) != "" and k in e
                ]
            )
            + "</section>"
        )
    for key in ["conflicts", "escalations", "comments", "audit"]:
        content += (
            "<h2>"
            + key.title()
            + "</h2>"
            + (
                table(
                    [
                        (
                            r["time"][:19],
                            " · ".join(
                                readable(v)
                                for k, v in r.items()
                                if k != "time" and v != ""
                            ),
                        )
                        for r in d[key]
                    ]
                )
                if d[key]
                else "None recorded"
            )
        )
    return HTML(string=content).write_pdf()
