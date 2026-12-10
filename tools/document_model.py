"""Writes docs/model.md from the semantic model's TMDL files, so the measure
catalogue in the repo always matches the model.

Usage: python tools/document_model.py <project folder>
"""
import re
import sys
from pathlib import Path

NAME = r"('(?:[^']|'')+'|[^\s=]+)"


def unquote(s):
    return s[1:-1].replace("''", "'") if s.startswith("'") else s


def parse_table(text):
    lines = text.splitlines()
    table = {"name": None, "description": "", "hidden": False, "columns": [], "measures": []}
    pending_doc = []
    i = 0
    while i < len(lines):
        line = lines[i]
        doc = re.match(r"^\t?/// ?(.*)$", line)
        if doc:
            pending_doc.append(doc.group(1))
            i += 1
            continue
        m = re.match(rf"^table {NAME}", line)
        if m:
            table["name"], table["description"] = unquote(m.group(1)), " ".join(pending_doc)
            pending_doc = []
        elif line == "\tisHidden":
            table["hidden"] = True
        m = re.match(rf"^\tcolumn {NAME}", line)
        if m:
            col = {"name": unquote(m.group(1)), "description": " ".join(pending_doc), "hidden": False, "type": ""}
            pending_doc = []
            j = i + 1
            while j < len(lines) and lines[j].startswith("\t\t"):
                if lines[j].strip() == "isHidden":
                    col["hidden"] = True
                t = re.match(r"^\t\tdataType: (\w+)", lines[j])
                if t:
                    col["type"] = t.group(1)
                j += 1
            table["columns"].append(col)
        m = re.match(rf"^\tmeasure {NAME} =(.*)$", line)
        if m:
            meas = {"name": unquote(m.group(1)), "description": " ".join(pending_doc), "folder": "", "format": ""}
            pending_doc = []
            expr = [m.group(2).strip()] if m.group(2).strip() else []
            j = i + 1
            while j < len(lines) and lines[j].startswith("\t\t\t"):
                expr.append(lines[j][3:])
                j += 1
            while j < len(lines) and (lines[j].startswith("\t\t") or lines[j] == ""):
                p = re.match(r"^\t\t(\w+): (.*)$", lines[j])
                if p and p.group(1) == "displayFolder":
                    meas["folder"] = p.group(2)
                if p and p.group(1) == "formatString":
                    meas["format"] = p.group(2)
                if lines[j] == "" and j + 1 < len(lines) and not lines[j + 1].startswith("\t\t"):
                    break
                j += 1
            meas["dax"] = "\n".join(expr).strip()
            table["measures"].append(meas)
        if not line.startswith("\t///"):
            pending_doc = [] if not doc else pending_doc
        i += 1
    return table


def main(project):
    project = Path(project)
    model = next(project.glob("*.SemanticModel")) / "definition"
    tables = [parse_table(f.read_text(encoding="utf-8")) for f in sorted((model / "tables").glob("*.tmdl"))]
    rels = re.findall(r"fromColumn: (.+)\n\s*toColumn: (.+)", (model / "relationships.tmdl").read_text(encoding="utf-8"))
    out = ["# Semantic model", "",
           "Generated from the TMDL files by `tools/document_model.py`. Do not edit by hand.", "",
           "## Tables", "", "| Table | Purpose | Columns | Measures |", "|---|---|---|---|"]
    for t in sorted(tables, key=lambda t: (t["name"] != "Fires", t["name"])):
        visible = sum(not c["hidden"] for c in t["columns"])
        hidden = " (hidden)" if t["hidden"] else ""
        out.append(f"| {t['name']}{hidden} | {t['description']} | {visible} visible, {len(t['columns']) - visible} hidden | {len(t['measures'])} |")
    out += ["", "## Relationships", "", "All single-direction, many-to-one.", "", "| From (many) | To (one) |", "|---|---|"]
    out += [f"| `{a.strip()}` | `{b.strip()}` |" for a, b in rels]
    roles = sorted((model / "roles").glob("*.tmdl")) if (model / "roles").exists() else []
    if roles:
        out += ["", "## Row-level security", ""]
        for r in roles:
            text = r.read_text(encoding="utf-8")
            name = unquote(re.search(rf"^role {NAME}", text, re.M).group(1))
            desc = " ".join(re.findall(r"^/// ?(.*)$", text, re.M))
            perms = re.findall(r"tablePermission (.+?) = (.+)", text)
            out += [f"**{name}**: {desc}", ""]
            out += [f"```dax\n-- filter on {unquote(t)}\n{dax}\n```" for t, dax in perms]
    measures = [m for t in tables for m in t["measures"]]
    out += ["", f"## Measures ({len(measures)})", ""]
    for folder in sorted({m["folder"] for m in measures}):
        out += [f"### {folder}", ""]
        for m in [m for m in measures if m["folder"] == folder]:
            fmt = f" Format: `{m['format']}`." if m["format"] else " Returns text."
            out += [f"**{m['name']}**: {m['description']}{fmt}", "", "```dax", m["dax"], "```", ""]
    target = project / "docs" / "model.md"
    target.parent.mkdir(exist_ok=True)
    target.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    print(f"wrote {target} ({len(tables)} tables, {len(measures)} measures, {len(rels)} relationships)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
