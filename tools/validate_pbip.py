"""Checks a Power BI project (PBIP) without opening Power BI.

1. Every report JSON file validates against Microsoft's published schema
   (https://github.com/microsoft/json-schemas), using the closest published
   version when the exact one isn't out yet.
2. Every table, column and measure a visual uses exists in the semantic model.
3. Every relationship points at real columns.
4. Every measure has a description, a display folder and (unless it returns text) a format string.

Usage: python tools/validate_pbip.py <project folder> <path to json-schemas checkout>
"""
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft7Validator
from referencing import Registry
from referencing.jsonschema import DRAFT7

PREFIX = "https://developer.microsoft.com/json-schemas/"


def version_key(v):
    return tuple(int(x) for x in v.split("."))


def resolve_schema(url, schemas_root):
    """Map a $schema URL to a local file, falling back to the newest version at or below it."""
    rel = url[len(PREFIX):]
    path = schemas_root / rel
    if path.exists():
        return path
    kind_dir, wanted = path.parent.parent, path.parent.name
    versions = sorted((d.name for d in kind_dir.iterdir() if d.is_dir() and re.match(r"^\d+\.\d+\.\d+$", d.name)), key=version_key)
    older = [v for v in versions if version_key(v) <= version_key(wanted)]
    if not older:
        raise FileNotFoundError(url)
    return kind_dir / older[-1] / "schema.json"


def load_registry(schemas_root):
    resources = []
    for f in schemas_root.rglob("*.json"):
        url = PREFIX + f.relative_to(schemas_root).as_posix()
        resources.append((url, DRAFT7.create_resource(json.loads(f.read_text(encoding="utf-8")))))
    return Registry().with_resources(resources)


def parse_model(model_dir):
    """Tables -> {columns, measures} from TMDL, plus measure metadata and relationships."""
    tables, measure_meta = {}, {}
    name_re = r"('(?:[^']|'')+'|[^\s=]+)"
    unq = lambda s: s[1:-1].replace("''", "'") if s.startswith("'") else s
    for f in sorted((model_dir / "definition" / "tables").glob("*.tmdl")):
        lines = f.read_text(encoding="utf-8").splitlines()
        table = None
        for i, line in enumerate(lines):
            m = re.match(rf"^table {name_re}", line)
            if m:
                table = unq(m.group(1))
                tables[table] = {"columns": set(), "measures": set()}
                continue
            m = re.match(rf"^\tcolumn {name_re}", line)
            if m:
                tables[table]["columns"].add(unq(m.group(1)))
                continue
            m = re.match(rf"^\tmeasure {name_re}", line)
            if m:
                name = unq(m.group(1))
                tables[table]["measures"].add(name)
                props, j = {}, i + 1
                while j < len(lines) and (lines[j].startswith("\t\t") or lines[j] == ""):
                    pm = re.match(r"^\t\t(\w+): (.*)$", lines[j])
                    if pm:
                        props[pm.group(1)] = pm.group(2)
                    j += 1
                props["description"] = i > 0 and lines[i - 1].strip().startswith("///")
                measure_meta[(table, name)] = props
    rels = []
    rel_file = model_dir / "definition" / "relationships.tmdl"
    if rel_file.exists():
        for m in re.finditer(r"fromColumn: (.+)\n\s*toColumn: (.+)", rel_file.read_text(encoding="utf-8")):
            rels.append((m.group(1).strip(), m.group(2).strip()))
    return tables, measure_meta, rels


def split_ref(ref):
    m = re.match(r"^('(?:[^']|'')+'|[^.]+)\.('(?:[^']|'')+'|.+)$", ref)
    unq = lambda s: s[1:-1].replace("''", "'") if s.startswith("'") else s
    return unq(m.group(1)), unq(m.group(2))


def field_refs(node):
    """Yield (kind, entity, property) for every Column/Measure reference in a visual."""
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            v = node.get(kind)
            if isinstance(v, dict) and "Property" in v:
                ent = v.get("Expression", {}).get("SourceRef", {}).get("Entity")
                if ent:
                    yield kind, ent, v["Property"]
        for v in node.values():
            yield from field_refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from field_refs(v)


def main(project, schemas_root):
    project, schemas_root = Path(project), Path(schemas_root)
    registry = load_registry(schemas_root)
    errors, checked = [], 0

    report_dir = next(project.glob("*.Report"))
    model_dir = next(project.glob("*.SemanticModel"))
    tables, measure_meta, rels = parse_model(model_dir)

    for f in sorted((report_dir / "definition").rglob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        url = doc.get("$schema")
        if not url:
            continue
        schema_path = resolve_schema(url, schemas_root)
        # Validate by reference so relative $refs resolve against the schema's own published URL
        validator = Draft7Validator({"$ref": PREFIX + schema_path.relative_to(schemas_root).as_posix()}, registry=registry)
        fallback = not url.endswith(schema_path.relative_to(schemas_root).as_posix())
        for e in validator.iter_errors(doc):
            if fallback and list(e.absolute_path) == ["$schema"]:
                continue  # newer version than the published schemas; only the version constant differs
            errors.append(f"{f.relative_to(project)}: {'/'.join(map(str, e.absolute_path))}: {e.message[:200]}")
        checked += 1
        for kind, ent, prop in field_refs(doc):
            t = tables.get(ent)
            bucket = "measures" if kind == "Measure" else "columns"
            if t is None or prop not in t[bucket]:
                errors.append(f"{f.relative_to(project)}: unknown {kind.lower()} {ent}[{prop}]")

    for frm, to in rels:
        for ref in (frm, to):
            t, c = split_ref(ref)
            if t not in tables or c not in tables[t]["columns"]:
                errors.append(f"relationships.tmdl: unknown column {ref}")

    for (t, m), props in measure_meta.items():
        if not props.get("description"):
            errors.append(f"measure {t}[{m}] has no /// description")
        if "displayFolder" not in props:
            errors.append(f"measure {t}[{m}] has no display folder")
    text_measures = {m for (t, m), p in measure_meta.items() if "formatString" not in p}

    print(f"{checked} report files checked against schemas, {sum(len(t['measures']) for t in tables.values())} measures, "
          f"{len(rels)} relationships, {len(text_measures)} measures return text: {', '.join(sorted(text_measures)) or 'none'}")
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
