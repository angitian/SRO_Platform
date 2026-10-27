"""
Power BI Public Embed Extractor
===============================

Extracts data from a public Power BI report (anonymous embed) via the
undocumented public endpoints the report page itself uses:

  GET  {api}/public/reports/{resourceKey}/modelsAndExploration?preferReadOnlySession=true
  GET  {api}/public/reports/{resourceKey}/conceptualschema
  POST {api}/public/reports/querydata?synchronous=true

Commands:
  probe    fetch page + list pages/visuals
  models   save modelsAndExploration + conceptualschema JSON
  extract  run every visual query -> CSV per visual
  dump     grouped entity dump paged by dimension (e.g. AcademicYear x Province)
           to beat the ~30k row server cap -> one big CSV
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import logging
import re
import uuid
from itertools import zip_longest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

log = logging.getLogger("pbi_extract")
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S"
)

DEFAULT_URL = (
    "https://app.powerbi.com/view?r="
    "eyJrIjoiNTU0MmJkZjYtOTM2My00YzM2LWI4MTYtYzU4ZGM3ZTk5ODI1IiwidCI6Ij"
    "NlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ%3D%3D"
)
DEFAULT_URL2 = (
    "https://app.powerbi.com/view?r="
    "eyJrIjoiNGQ5YTQ0ZTgtYjNkOS00YjY3LWE2MmUtODBjNjkyNDc2ODNkIiwidCI6Ij"
    "NlYWFjYjFmLTYzMTMtNDYxNC05NzYzLWI4NDNkODgwZDYwNiIsImMiOjEwfQ%3D%3D"
)

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0.0.0 Safari/537.36"
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUT = PROJECT_ROOT / "powerbi" / "output"
ROW_CAP = 29_999  # server returns at most 29,999 data rows + 1 total row
WINDOW = 60_000   # DataReduction window we request


# ---------------------------------------------------------------------------
# embed page bootstrap
# ---------------------------------------------------------------------------

def decode_resource_key(embed_url: str) -> str:
    token = parse_qs(urlparse(embed_url).query)["r"][0]
    token += "=" * (-len(token) % 4)
    return json.loads(base64.urlsafe_b64decode(token))["k"]


def fetch_embed_vars(url: str) -> dict:
    resp = requests.get(url, headers={"User-Agent": UA}, timeout=60)
    resp.raise_for_status()
    html = resp.text

    def grab(p):
        m = re.search(p, html)
        return m.group(1) if m else None

    m = re.search(r"function getModelsAndExploration.*?var requestId = '([^']+)'",
                  html, re.S)
    return {
        "cluster": grab(r"resolvedClusterUri\s*=\s*'([^']+)'"),
        "telemetry_session_id": grab(r"telemetrySessionId\s*=\s*'([^']+)'"),
        "request_id": (m.group(1) if m else grab(r"requestId\s*=\s*'([^']+)'")),
        "resource_key": decode_resource_key(url),
    }


def api_base_from_cluster(cluster_uri: str) -> str:
    p = urlparse(cluster_uri)
    host = p.hostname.split(".")
    host[0] = host[0].replace("-redirect", "").replace("global-", "") + "-api"
    return f"{p.scheme}://{'.'.join(host)}"


def headers(activity: str, request_id: str, key: str, post=False) -> dict:
    h = {
        "Accept": "application/json",
        "ActivityId": activity,
        "RequestId": request_id,
        "X-PowerBI-ResourceKey": key,
        "Origin": "https://app.powerbi.com",
        "User-Agent": UA,
    }
    if post:
        h["Content-Type"] = "application/json"
    return h


class Report:
    def __init__(self, url: str):
        self.url = url
        v = fetch_embed_vars(url)
        self.key = v["resource_key"]
        self.act = v["telemetry_session_id"]
        self.req = v["request_id"]
        self.api = api_base_from_cluster(v["cluster"])
        self.model_id = None
        self.dataset_id = None

    def get(self, path: str, params=None) -> dict:
        r = requests.get(
            f"{self.api}{path}", params=params,
            headers=headers(self.act, self.req, self.key), timeout=180,
        )
        log.info("GET %s -> %s (%d bytes)", path, r.status_code, len(r.content))
        r.raise_for_status()
        return r.json()

    def querydata(self, query: dict, ncols: int) -> dict:
        return self.querydata_commands([{
            "SemanticQueryDataShapeCommand": {
                "Query": query,
                "Binding": {
                    "Primary": {"Groupings": [{"Projections": list(range(ncols))}]},
                    "DataReduction": {"Primary": {"Window": {"Count": WINDOW}}},
                    "SuppliesJoinPredicates": False,
                },
            }
        }])

    def querydata_commands(self, commands: list) -> dict:
        """Post a ready-made Commands array (patching DataReduction)."""
        patched = []
        for cmd in commands:
            sq = cmd.get("SemanticQueryDataShapeCommand") or {}
            sq = json.loads(json.dumps(sq))
            b = sq.setdefault("Binding", {})
            b["DataReduction"] = {"Primary": {"Window": {"Count": WINDOW}}}
            patched.append({"SemanticQueryDataShapeCommand": sq})
        body = {
            "version": "1.0.0",
            "queries": [
                {
                    "Query": {"Commands": patched},
                    "ApplicationContext": {"DatasetId": self.dataset_id},
                }
            ],
            "cancelQueries": [],
            "modelId": self.model_id,
        }
        r = requests.post(
            f"{self.api}/public/reports/querydata",
            params={"synchronous": "true"},
            headers=headers(self.act, str(uuid.uuid4()), self.key, post=True),
            json=body,
            timeout=600,
        )
        if r.status_code != 200:
            log.warning("querydata HTTP %s: %s", r.status_code, r.text[:800])
        r.raise_for_status()
        return r.json()


# ---------------------------------------------------------------------------
# modelsAndExploration -> visuals
# ---------------------------------------------------------------------------

def get_models(rep: Report) -> dict:
    return rep.get(
        f"/public/reports/{rep.key}/modelsAndExploration",
        params={"preferReadOnlySession": "true"},
    )


def get_schema(rep: Report) -> dict:
    return rep.get(f"/public/reports/{rep.key}/conceptualschema")


def exploration_document(models: dict) -> dict:
    ec = (models.get("exploration") or {}).get("explorationContent") or {}
    ed = ec.get("explorationDocument")
    return json.loads(ed) if isinstance(ed, str) else (ed or {})


def report_filter_where(ed: dict) -> list | None:
    """Report-level filterConfig -> Query Where list."""
    fc = ((ed.get("report") or {}).get("content") or {}).get("filterConfig") or {}
    for f in fc.get("filters") or []:
        inner = f.get("filter") or {}
        if inner.get("Where"):
            return inner["Where"]
    return None


def iter_visuals(models: dict):
    """Yield (page, visual_name, visual_type, payload) where payload is
    ("state", queryState_json)  -> build SemanticQuery from projections, or
    ("commands", commands_list) -> ready-made Commands (old report format).
    """
    ed = exploration_document(models)
    # new Fabric explorationDocument format
    for p in (ed.get("pages") or {}).get("pages") or []:
        page = (p.get("content") or {}).get("displayName") or p.get("filePath", "?")
        for vc in p.get("visualContainers") or []:
            c = vc.get("content") or {}
            vis = c.get("visual") or {}
            q = vis.get("query")
            if isinstance(q, str):
                try:
                    q = json.loads(q)
                except Exception:
                    q = None
            if not isinstance(q, dict) or "queryState" not in q:
                continue
            yield page, c.get("name", ""), vis.get("visualType", "?"), \
                ("state", q, _visual_filters(c))
    # old sections format
    exp = models.get("exploration") or {}
    for s in exp.get("sections") or []:
        page = s.get("displayName") or s.get("name") or "?"
        for vc in s.get("visualContainers") or []:
            cfg = {}
            try:
                cfg = json.loads(vc.get("config") or "{}")
            except Exception:
                pass
            sv = cfg.get("singleVisual") or {}
            vt = sv.get("visualType", "?")
            vname = cfg.get("name") or str(vc.get("id", ""))
            q = vc.get("query")
            if q:
                try:
                    qj = json.loads(q) if isinstance(q, str) else q
                except Exception:
                    continue
                cmds = qj.get("Commands") or ([qj] if "Query" in qj else None)
                if cmds:
                    yield page, vname, vt, ("commands", cmds, None)
                continue
            pq = sv.get("prototypeQuery")
            if isinstance(pq, dict) and pq.get("Select"):
                yield page, vname, vt, ("proto", pq, None)


def _visual_filters(vc_content: dict) -> list:
    """Collect [(filter_From, Where)] from vc.content.filterConfig.filters."""
    out = []
    fc = vc_content.get("filterConfig") or {}
    for f in fc.get("filters") or []:
        inner = f.get("filter") or {}
        if inner.get("Where"):
            out.append((inner.get("From") or [], inner["Where"]))
    return out


# ---------------------------------------------------------------------------
# queryState -> SemanticQuery
# ---------------------------------------------------------------------------

def _field_to_select(field: dict, src, conv) -> dict | None:
    """Convert a queryState projection field -> Select expression."""
    if "Column" in field:
        c = field["Column"]
        return {"Column": {"Expression": conv(c["Expression"], src),
                           "Property": c["Property"]}}
    if "Measure" in field:
        m = field["Measure"]
        return {"Measure": {"Expression": conv(m["Expression"], src),
                            "Property": m["Property"]}}
    if "Aggregation" in field:
        ag = field["Aggregation"]
        kind = next(iter(ag["Expression"]))
        sub = dict(ag["Expression"][kind])
        sub["Expression"] = conv(sub["Expression"], src)
        return {"Aggregation": {"Expression": {kind: sub},
                                "Function": ag["Function"]}}
    return None


def build_query(qjson: dict) -> tuple[dict, list[str]]:
    """Visual query JSON -> (SemanticQuery, col names)."""
    froms: list = []
    alias: dict[str, str] = {}

    def src(entity: str) -> str:
        if entity not in alias:
            a = f"e{len(alias)}"
            alias[entity] = a
            froms.append({"Name": a, "Entity": entity, "Type": 0})
        return alias[entity]

    def conv(expr, srcfn):
        e = dict(expr)
        sr = e.get("SourceRef") or {}
        if "Entity" in sr:
            e["SourceRef"] = {"Source": srcfn(sr["Entity"])}
        return e

    selects, names = [], []
    for role, body in (qjson.get("queryState") or {}).items():
        for proj in (body or {}).get("projections") or []:
            sel = _field_to_select(proj.get("field") or {}, src, conv)
            if sel is None:
                continue
            sel["Name"] = proj.get("displayName") or proj.get("nativeQueryRef") \
                or proj.get("queryRef") or f"c{len(selects)}"
            selects.append(sel)
            names.append(sel["Name"])
    if not selects:
        return {}, []
    q = {"Version": 2, "From": froms, "Select": selects}
    return q, names


def command_names(commands: list) -> list[str]:
    """Select output names from a Commands array (old format)."""
    for cmd in commands:
        sq = cmd.get("SemanticQueryDataShapeCommand") or {}
        sel = (sq.get("Query") or {}).get("Select") or []
        if sel:
            return [s.get("NativeReferenceName") or s.get("Name") or f"c{i}"
                    for i, s in enumerate(sel)]
    return []


def make_sr(entity_or_alias, prop, use_entity=True):
    ref = {"Entity": entity_or_alias} if use_entity else {"Source": entity_or_alias}
    return {"Expression": {"SourceRef": ref}, "Property": prop}


def group_query(entity: str, dims: list, measures: list,
                where: list | None = None,
                extra_entities: list | None = None,
                raw_measures: list | None = None) -> dict:
    """Build grouped SemanticQuery.

    dims:         [(entity, property, out_name)]
    measures:     [(entity, property, agg_func, out_name)]  0=Sum 1=Avg 2=Min 3=Max 4=Count
    raw_measures: [(entity, property, out_name)]  select model measures directly
    """
    froms: list = []
    alias: dict[str, str] = {}

    def src(ent):
        if ent not in alias:
            a = f"e{len(alias)}"
            alias[ent] = a
            froms.append({"Name": a, "Entity": ent, "Type": 0})
        return alias[ent]

    for ent in [entity] + (extra_entities or []):
        src(ent)

    selects = []
    for ent, prop, name in dims:
        selects.append({"Column": make_sr(src(ent), prop, use_entity=False),
                        "Name": name})
    for ent, prop, fn, name in measures:
        selects.append({
            "Aggregation": {"Expression": {"Column": make_sr(src(ent), prop, use_entity=False)},
                            "Function": fn},
            "Name": name,
        })
    for ent, prop, name in raw_measures or []:
        selects.append({"Measure": make_sr(src(ent), prop, use_entity=False),
                        "Name": name})
    q = {"Version": 2, "From": froms, "Select": selects}
    if where:
        q["Where"] = _rewrite_where(where, src)
    return q


def _rewrite_where_resolved(where, src, filter_from):
    """Rewrite SourceRef in Where; resolve 'Source' names via filter's From."""
    name2entity = {f.get("Name"): f.get("Entity") for f in filter_from or []}

    def fix(node):
        if isinstance(node, dict):
            sr = node.get("SourceRef")
            if isinstance(sr, dict):
                if "Entity" in sr:
                    node["SourceRef"] = {"Source": src(sr["Entity"])}
                elif "Source" in sr:
                    ent = name2entity.get(sr["Source"])
                    if ent:
                        node["SourceRef"] = {"Source": src(ent)}
            for v in node.values():
                fix(v)
        elif isinstance(node, list):
            for v in node:
                fix(v)
    w = json.loads(json.dumps(where))
    for c in w:
        fix(c)
    return w


def _rewrite_where(where, src):
    def fix(node):
        if isinstance(node, dict):
            sr = node.get("SourceRef")
            if isinstance(sr, dict) and "Entity" in sr:
                node["SourceRef"] = {"Source": src(sr["Entity"])}
            for v in node.values():
                fix(v)
        elif isinstance(node, list):
            for v in node:
                fix(v)
    w = json.loads(json.dumps(where))
    for c in w:
        fix(c)
    return w


def where_in(entity, prop, values):
    return [{
        "Condition": {
            "In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Entity": entity}},
                                             "Property": prop}}],
                "Values": [[{"Literal": {"Value": f"'{v}'"}}] for v in values],
            }
        }
    }]


# ---------------------------------------------------------------------------
# dsr decode  (DMx blocks: S=schema, C=cells, R=repeat-mask; ValueDicts lookups)
# ---------------------------------------------------------------------------

def _cell(v, coldef, vdicts):
    if not isinstance(coldef, dict):
        return v
    dn = coldef.get("DN")
    if dn and isinstance(v, int) and not isinstance(v, bool):
        d = vdicts.get(dn) or []
        return d[v] if 0 <= v < len(d) else v
    return v


def decode_dsr(dsr: dict):
    rows_out: list[list] = []
    totals: list = []
    for ds in dsr.get("DS", []):
        vdicts = ds.get("ValueDicts") or {}
        for ph in ds.get("PH", []):
            for key, block in ph.items():
                if not isinstance(block, list):
                    continue
                schema = None
                refs: list[str] = []
                prev: list = []
                for row in block:
                    if not isinstance(row, dict):
                        continue
                    if "S" in row:
                        schema = row["S"]
                        refs = [s.get("N") for s in schema or []]
                    cells = row.get("C")
                    if cells is not None:
                        mask = row.get("R", 0)
                        ncols = len(schema or []) or (len(prev) if prev else len(cells))
                        vals = list(prev[:ncols]) if prev else [None] * ncols
                        ci = 0
                        for pos in range(ncols):
                            if mask & (1 << pos):
                                continue
                            v = cells[ci] if ci < len(cells) else None
                            s = (schema[pos] if schema and pos < len(schema) else None)
                            vals[pos] = _cell(v, s, vdicts)
                            ci += 1
                        while ci < len(cells):
                            vals.append(cells[ci]); ci += 1
                        prev = vals
                        rows_out.append(vals)
                        continue
                    # ref-keyed row: {"S":[...], "G0": v, "M0": v, ...}
                    vkeys = [k for k in row if k not in ("S", "R")]
                    if not vkeys:
                        continue
                    if refs:
                        vals = [_cell(row.get(r), s, vdicts)
                                for r, s in zip_longest(refs, schema or [])]
                    else:
                        vals = [row.get(k) for k in vkeys]
                    if all(k.startswith("A") for k in vkeys):
                        totals.extend(vals)
                    else:
                        rows_out.append(vals)
    return rows_out, totals


def decode_response(resp: dict) -> tuple[list[str], list[list], dict]:
    meta = {"total": None, "truncated": False}
    all_rows: list[list] = []
    cols: list[str] = []
    for res in resp.get("results") or []:
        data = (res.get("result") or {}).get("data") or {}
        try:
            sel = (data.get("descriptor") or {}).get("Select") or []
            if sel and not cols:
                cols = [s.get("Name") or f"c{i}" for i, s in enumerate(sel)]
        except Exception:
            pass
        dsr = data.get("dsr") or {}
        if any(ds.get("DLEx") for ds in dsr.get("DS", [])):
            meta["truncated"] = True
        for shape in dsr.get("DataShapes") or []:
            err = (shape or {}).get("odata.error") or {}
            msg = ((err.get("message") or {}).get("value")
                   or err.get("message") or str(err))[:300]
            meta.setdefault("errors", []).append(msg)
        rows, totals = decode_dsr(dsr)
        if totals:
            meta["total"] = totals[0] if len(totals) == 1 else totals
        all_rows.extend(rows)
    return cols, all_rows, meta


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def safe(s: str) -> str:
    return re.sub(r"[^\w\-. ]+", "_", str(s), flags=re.UNICODE).strip() or "x"


def write_csv(path: Path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if cols:
            w.writerow(cols)
        w.writerows(rows)


def dump_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------

def bootstrap(url: str) -> Report:
    rep = Report(url)
    models = get_models(rep)
    mdl = models.get("models") or []
    rep.model_id = mdl[0].get("id") if mdl else None
    rep.dataset_id = mdl[0].get("dbName") if mdl else None
    rep.models = models
    log.info("resourceKey=%s api=%s model=%s dataset=%s",
             rep.key, rep.api, rep.model_id, rep.dataset_id)
    return rep


def cmd_probe(args):
    rep = bootstrap(args.url)
    pages = (exploration_document(rep.models).get("pages") or {}).get("pages") or []
    print(f"report={rep.key}  pages={len(pages)}")
    for i, p in enumerate(pages):
        c = p.get("content") or {}
        vcs = p.get("visualContainers") or []
        nq = sum(1 for v in vcs
                 if (v.get("content") or {}).get("visual", {}).get("query"))
        print(f"  [{i}] {c.get('displayName')!r}: {len(vcs)} visuals ({nq} with query)")
    dump_json(Path(args.out) / "_probe_models.json", rep.models)


def cmd_models(args):
    rep = bootstrap(args.url)
    out = Path(args.out) / "reports" / rep.key
    dump_json(out / "models.json", rep.models)
    try:
        dump_json(out / "schema.json", get_schema(rep))
    except Exception as e:
        log.warning("conceptualschema failed: %s", e)
    print(f"saved -> {out}")


def cmd_extract(args):
    urls = [args.url] + ([args.url2] if args.url2 else [])
    for url in urls:
        try:
            extract_one(url, Path(args.out), args.limit, args.debug)
        except Exception:
            log.exception("extract failed for %s", url)


def extract_one(url: str, out_root: Path, limit: int, debug: bool):
    rep = bootstrap(url)
    out_dir = out_root / "reports" / rep.key
    dump_json(out_dir / "models.json", rep.models)
    try:
        dump_json(out_dir / "schema.json", get_schema(rep))
    except Exception as e:
        log.warning("conceptualschema failed: %s", e)

    summary, done = [], 0
    for page, vname, vtype, (kind, obj, vfilt) in iter_visuals(rep.models):
        if limit and done >= limit:
            break
        if kind == "state":
            q, names = build_query(obj)
            if not q:
                continue
            # merge visual-level filters (filterConfig) into Where
            if vfilt:
                alias_by_entity = {f["Entity"]: f["Name"] for f in q["From"]}

                def src(ent):
                    if ent not in alias_by_entity:
                        a = f"e{len(alias_by_entity)}"
                        alias_by_entity[ent] = a
                        q["From"].append({"Name": a, "Entity": ent, "Type": 0})
                    return alias_by_entity[ent]

                where = q.setdefault("Where", [])
                for ffrom, fw in vfilt:
                    where.extend(_rewrite_where_resolved(fw, src, ffrom))
            run = lambda: rep.querydata(q, len(q["Select"]))
        elif kind == "proto":
            names = command_names(
                [{"SemanticQueryDataShapeCommand": {"Query": obj}}])
            run = lambda: rep.querydata(obj, len(obj["Select"]))
        else:
            names = command_names(obj)
            run = lambda: rep.querydata_commands(obj)
        fname = f"{safe(vtype)}_{safe(vname)}"
        pdir = out_dir / "pages" / safe(page)
        try:
            resp = run()
            if debug:
                dump_json(pdir / "raw" / f"{fname}.json", resp)
            cols, rows, meta = decode_response(resp)
            cols = names if len(names) == len(cols) else (cols or names)
            write_csv(pdir / f"{fname}.csv", cols, rows)
            log.info("  %s / %s -> %d rows%s", page, vname or vtype, len(rows),
                     " (TRUNCATED)" if meta["truncated"] else "")
            entry = {"page": page, "visual": vname, "type": vtype,
                     "rows": len(rows), "truncated": meta["truncated"],
                     "total": meta["total"]}
            if meta.get("errors"):
                entry["errors"] = meta["errors"]
            summary.append(entry)
        except Exception as e:
            log.warning("  %s / %s FAILED: %s", page, vname or vtype, e)
            summary.append({"page": page, "visual": vname, "type": vtype,
                            "error": str(e)})
        done += 1

    dump_json(out_dir / "meta.json", {
        "report_id": rep.key, "source_url": url, "model_id": rep.model_id,
        "dataset_id": rep.dataset_id, "extracted_visuals": done,
        "summary": summary,
    })
    print(f"done -> {out_dir} ({done} visuals)")


# ---------------------------------------------------------------------------
# dump: paged grouped entity extract
# ---------------------------------------------------------------------------

def cmd_dump(args):
    rep = bootstrap(args.url)
    out_dir = Path(args.out) / "reports" / rep.key
    out_dir.mkdir(parents=True, exist_ok=True)

    dims = []
    for x in args.dim:
        p = x.split(":")
        ent, prop = p[0], p[1]
        name = p[2] if len(p) > 2 else prop
        dims.append((ent, prop, name))
    measures = []
    for x in args.measure:
        p = x.split(":")
        ent, prop = p[0], p[1]
        fn = int(p[2]) if len(p) > 2 else 0
        name = p[3] if len(p) > 3 else prop
        measures.append((ent, prop, fn, name))
    raw_measures = []
    for x in args.raw_measure:
        p = x.split(":")
        ent, prop = p[0], p[1]
        name = p[2] if len(p) > 2 else prop
        raw_measures.append((ent, prop, name))
    page_cols = [tuple(x.split(":")) for x in args.page_by]

    where = []
    if args.apply_report_filter:
        where = report_filter_where(exploration_document(rep.models)) or []

    csv_path = out_dir / f"dump_{args.entity}.csv"
    state = {"header_written": False, "queries": 0}
    total = dump_recursive(
        rep, args.entity, dims, measures, page_cols, where,
        [], csv_path, state, args.max_pages, depth=0,
        raw_measures=raw_measures)
    log.info("TOTAL: %d rows in %d queries -> %s", total, state["queries"], csv_path)


def dump_recursive(rep, entity, dims, measures, page_cols, where, acc,
                   csv_path, state, max_pages, depth=0, raw_measures=None):
    if max_pages and state["queries"] >= max_pages:
        return 0
    q = group_query(entity, dims, measures, where=where,
                    raw_measures=raw_measures)
    resp = rep.querydata(q, len(q["Select"]))
    state["queries"] += 1
    cols, rows, meta = decode_response(resp)
    n = len(rows)
    tag = "/".join(str(v) for v in acc) or "(all)"
    log.info("%s%s: %d rows%s", "  " * depth, tag, n,
             " [CAP?]" if n >= ROW_CAP else "")
    if n >= ROW_CAP and page_cols:
        ent, prop = page_cols[0]
        total = 0
        for v in _distinct(rep, ent, prop, where, state):
            if max_pages and state["queries"] >= max_pages:
                break
            total += dump_recursive(
                rep, entity, dims, measures, page_cols[1:],
                where + where_in(ent, prop, [v]),
                acc + [v], csv_path, state, max_pages, depth + 1,
                raw_measures=raw_measures)
        return total
    if cols and not state["header_written"]:
        write_csv(csv_path, cols, [])
        state["header_written"] = True
    with csv_path.open("a", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    return n


def _distinct(rep, entity, prop, where, state):
    q = group_query(entity, [(entity, prop, prop)], [], where=where)
    resp = rep.querydata(q, 1)
    state["queries"] += 1
    _, rows, _ = decode_response(resp)
    return [r[0] for r in rows if r and r[0] is not None]


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["probe", "models", "extract", "dump"])
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--url2", default=None)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--entity", default="WarehouseSchoolViewsTotalSizeProvince")
    ap.add_argument("--dim", action="append", default=[],
                    help="entity:prop[:out_name]  (repeatable)")
    ap.add_argument("--measure", action="append", default=[],
                    help="entity:prop[:agg_fn[:out_name]]  (repeatable; "
                         "0=Sum 1=Avg 2=Min 3=Max 4=Count)")
    ap.add_argument("--raw-measure", dest="raw_measure", action="append",
                    default=[],
                    help="entity:prop[:out_name]  select a model measure "
                         "directly (repeatable)")
    ap.add_argument("--page-by", action="append", default=[],
                    help="entity:prop  split dimension for >30k paging (repeatable)")
    ap.add_argument("--apply-report-filter", action="store_true")
    ap.add_argument("--max-pages", type=int, default=0,
                    help="stop after N total queries (testing)")
    args = ap.parse_args()

    {"probe": cmd_probe, "models": cmd_models,
     "extract": cmd_extract, "dump": cmd_dump}[args.command](args)


if __name__ == "__main__":
    main()
