"""Build the offline Phase 2 package. Requires Markdown and the local snapshot."""

import json
import shutil
import zipfile
from pathlib import Path

import markdown

from phase2_model import O, build

ROOT = Path(__file__).parent


def main():
    data = build()
    template = (ROOT / "phase2_dashboard.html").read_text(encoding="utf8")
    assert template.count("__DATA__") == 1
    dashboard = template.replace('.md"', '.html"').replace(
        "__DATA__", json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")
    )
    (O / "dashboard.html").write_text(dashboard, encoding="utf8")
    docs = ["investigation", "pilot-blueprint", "CSV-import"]
    files = [
        "dashboard.html",
        "phase2_import.py",
        "comparison.csv",
        "estimated-months.csv",
        "subscriber-targets.csv",
        "group-medians.csv",
        "runway-sensitivity.csv",
    ]
    for doc in docs:
        md = (O / (doc + ".md")).read_text(encoding="utf8")
        body = markdown.markdown(md, extensions=["tables", "fenced_code"]).replace(
            '.md"', '.html"'
        )
        html = (
            """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>ScreenScape • """
            + doc
            + """</title><style>body{background:#f6f6f0;color:#163937;max-width:880px;margin:auto;padding:4vw;font:17px/1.58 system-ui;overflow-wrap:anywhere}h1,h2{font-family:Georgia;line-height:1.15}h1{font-size:clamp(32px,5vw,56px)}h2{margin-top:2em;border-top:1px solid #aec8be;padding-top:20px}a{color:#066960}table,pre{display:block;overflow:auto;background:white;border-collapse:collapse;font-size:14px}pre{padding:12px}td,th{padding:8px;border-bottom:1px solid #cee0dc;min-width:75px;text-align:left}th{background:#123631;color:white}nav{font-size:14px} @media print{body{font-size:10pt;padding:0}table{font-size:8pt}td,th{min-width:0}h2{break-after:avoid}}</style><nav><a href="dashboard.html">Dashboard</a> · <a href="investigation.html">Evidence</a> · <a href="pilot-blueprint.html">Production</a> · <a href="CSV-import.html">CSV guide</a></nav>"""
            + body
            + "</html>"
        )
        (O / (doc + ".html")).write_text(html, encoding="utf8")
        files.extend([doc + ".html", doc + ".md"])
    shutil.copyfile(ROOT / "phase2_import.py", O / "phase2_import.py")
    files.extend("images/" + x["id"] + ".jpg" for x in data["sample"])
    files.extend(["images/frame-" + x + ".jpg" for x in ["0", "1873.65", "3747.24"]])
    assert len(files) == len(set(files))
    with zipfile.ZipFile(O.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for name in files:
            z.write(O / name, name)
    with zipfile.ZipFile(O.with_suffix(".zip")) as z:
        assert z.testzip() is None
    print(len(files), "files verified")


if __name__ == "__main__":
    main()
