"""Self-contained reports. Never execute snapshot strings as code or markup."""
import csv
import json
from pathlib import Path


def read_json(file):
    return json.loads(Path(file).read_text(encoding="utf-8-sig"))


def dump(data):
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def render(report):
    template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    data = json.dumps(report, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return template.replace("__REPORT_JSON__", data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def save(report, dest):
    out = Path(dest)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(dump(report), encoding="utf-8")
    (out / "index.html").write_text(render(report), encoding="utf-8")
    with (out / "findings.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        fields = ["status", "priority", "rule", "title", "title_zh", "target", "value", "limit",
                  "previous", "action", "action_zh"]
        writer.writerow(fields + ["actor_count", "actor_paths"])
        for row in report["findings"]:
            writer.writerow([cell(row[f]) for f in fields] +
                            [len(row["actors"]), cell(" | ".join(row["actors"]))])
    return out / "index.html"
