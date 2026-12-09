"""Aviateka MCP server: open aircraft-design tools, workflows, gaps, benchmarks, validation matrix, glossary and calculators (RU/EN).

Run (stdio, for Claude Desktop and other MCP clients):   aviateka-mcp          (or: python -m aviateka_mcp)
Run (HTTP, streamable):                                   aviateka-mcp --http [--port 8000]
Works with the official MCP Python SDK 1.x (FastMCP) and 2.x (MCPServer)."""
import json, os, re, sys
from typing import Annotated, Any

from pydantic import Field

try:                                    # MCP SDK 2.x
    from mcp.server.mcpserver import MCPServer
except ImportError:                     # MCP SDK 1.x
    from mcp.server.fastmcp import FastMCP as MCPServer

try:
    from . import calc
except ImportError:                     # run as a plain script: python server.py
    import calc

try:
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:
    from mcp.server.fastmcp.exceptions import ToolError


def _safe(fn, *a):
    """Report bad inputs as a clean tool error the agent can read."""
    try:
        return fn(*a)
    except ValueError as e:
        raise ToolError(str(e)) from None

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.environ.get("AVIATEKA_CATALOG") or os.path.join(HERE, "catalog.json"), encoding="utf-8") as f:
    CAT = json.load(f)
TOOLS = {t["id"]: t for t in CAT["tools"]}
STATUS_ORDER = {"active": 0, "unknown": 1, "freeware": 2, "on_request": 3, "announced": 4, "legacy": 5, "stale": 6, "proprietary": 7, "commercial": 8}


def L(obj: Any, lang: str) -> Any:
    """Pick one language from {ru, en} pairs, recursively."""
    if isinstance(obj, dict):
        if set(obj) == {"ru", "en"}:
            return obj.get(lang) or obj["ru"]
        return {k: L(v, lang) for k, v in obj.items()}
    if isinstance(obj, list):
        return [L(v, lang) for v in obj]
    return obj


CYRILLIC = re.compile("[а-яё]", re.I)


def _lang(lang: str = "", *texts: str) -> str:
    """Язык ответа: явный ru/en; иначе русский, если в запросе есть кириллица, иначе английский.
    Answer language: explicit ru/en; otherwise Russian when the query has Cyrillic, else English."""
    if lang in ("ru", "en"):
        return lang
    return "ru" if any(t and CYRILLIC.search(t) for t in texts) else "en"


# Короткие описания параметров: попадают в схему инструмента, которую агент читает в каждом запросе.
# Short parameter notes: they go into the tool schema the agent reads with every request.
Lang = Annotated[str, Field(description="ru or en; default: query language")]
Query = Annotated[str, Field(description="free text, Russian or English")]


def _text(t: dict) -> str:
    parts = [t["name"], t["org"] or ""]
    for k in ("summary", "use", "caveat"):
        if t.get(k):
            parts += [t[k]["ru"], t[k]["en"]]
    return " ".join(parts).lower()


def _brief(t: dict, lang: str) -> dict:
    b = {k: t[k] for k in ("id", "name", "url", "status", "last_commit", "license", "disciplines", "fidelity", "aircraft", "summary", "use")}
    if t.get("mcp"):
        b["mcp"] = [{k: m[k] for k in ("name", "url", "status", "tools")} for m in t["mcp"]]
    return L(b | {"status_label": CAT["statuses"][t["status"]]}, lang)


INSTRUCTIONS = (
    "Aviateka / Авиатека — a curated catalog of open aircraft-design tools (aerodynamics, propellers, stability, flight test, "
    "structures, aeroelasticity, MDO) for flying craft of every kind, from aircraft and rotorcraft to balloons, WIG, hydrofoils "
    "and civil rockets, with bilingual RU/EN data as of " + CAT["as_of"] + ". "
    "Start with find_workflows for a task or aircraft type, then search_tools / get_tool for details. "
    "Check list_gaps before promising that a tool exists; get_validation and list_benchmarks show expected accuracy. "
    "Statuses: active = code changed within 365 days; stale = older; unknown = date not checked. "
    "Licences marked null were not verified: check the repository. "
    "Many tools have an MCP server of their own (XFOIL, OpenVSP, AVL, SU2, TiGL, Aviary, flow5, JSBSim…): "
    "search_tools(has_mcp=True) lists them, get_tool shows how to install each. "
    "Every tool only reads the catalog: no side effects, no network calls. Long sections (get_process, get_classifier, "
    "list_gaps, glossary) answer with an outline first; ask for a part to get details. "
    "Answers follow the query's language (Russian if it has Cyrillic, else English); pass lang='ru' or 'en' to choose."
)

try:
    server = MCPServer(name="aviateka", instructions=INSTRUCTIONS, version=CAT["version"])
except TypeError:                       # SDK 1.x has no version argument
    server = MCPServer(name="aviateka", instructions=INSTRUCTIONS)

try:
    from mcp.types import ToolAnnotations
    READ_ONLY = ToolAnnotations(readOnlyHint=True)
except Exception:                       # very old SDK without annotations
    READ_ONLY = None


def tool():
    """Регистрация инструмента с пометкой «только чтение»: клиент может не спрашивать человека перед вызовом.
    Register a tool marked read-only and closed-world, so clients can skip asking the user before each call."""
    if READ_ONLY is not None:
        try:
            return server.tool(annotations=READ_ONLY)
        except TypeError:
            pass
    return server.tool()


@tool()
def get_taxonomy(lang: Lang = "") -> dict:
    """Returns the filter ids for search_tools and find_workflows: disciplines, fidelity levels (L0 handbook … L3
    CFD/FEM, EXP measured), stages, aircraft types, statuses. For kinds of craft and their coverage use get_classifier."""
    lang = _lang(lang)
    return L({k: CAT[k] for k in ("disciplines", "fidelity", "stages", "aircraft", "statuses")} | {"version": CAT["version"], "as_of": CAT["as_of"], "method": CAT["method"]}, lang)


@tool()
def get_changelog(lang: Lang = "") -> dict:
    """Returns the catalog version, numbering rules and the change history, newest first. Use it to see what is new."""
    lang = _lang(lang)
    return L({"version": CAT["version"], "versioning": CAT["versioning"], "changelog": CAT["changelog"]}, lang)


@tool()
def search_tools(query: Query = "",
                 discipline: Annotated[str, Field(description="aero, airfoil, cfd, propulsion, stability, flightsim, sysid, structures, aeroelastic, mdo, geometry, hydro, acoustics, environment, systems")] = "",
                 aircraft: Annotated[str, Field(description="transport, ga, racer, glider, rc, uav, hale, evtol, rotorcraft, autogyro, compound, cyclocopter, hpa, flapping, wig, hydrofoil, seaplane, paraglider, hangglider, parachute, kite, balloon, airship, highspeed, reentry, rocket, planetary, hovercraft")] = "",
                 stage: Annotated[str, Field(description="concept, preliminary, detail, test")] = "",
                 fidelity: Annotated[str, Field(description="L0, L1, L2, L3, EXP")] = "",
                 include_stale: Annotated[bool, Field(description="False drops stale and legacy")] = True,
                 has_mcp: Annotated[bool, Field(description="only tools with their own MCP server")] = False,
                 lang: Lang = "",
                 limit: Annotated[int, Field(description="max cards, 1–60")] = 20) -> dict:
    """Finds individual open aircraft-design programs by free text (e.g. 'флаттер', 'propeller', 'low Reynolds') and
    filters. Returns count and brief cards (id, name, url, status, licence, summary, when to use), active tools first.
    For a whole design task use find_workflows; for one card in full use get_tool."""
    lang = _lang(lang, query)
    words = [w for w in re.split(r"\W+", query.lower()) if w]
    res = []
    for t in CAT["tools"]:
        if discipline and discipline not in t["disciplines"]:
            continue
        if aircraft and aircraft not in t["aircraft"]:
            continue
        if stage and stage not in t["stages"]:
            continue
        if fidelity and fidelity not in t["fidelity"]:
            continue
        if not include_stale and t["status"] in ("stale", "legacy"):
            continue
        if has_mcp and not t.get("mcp"):
            continue
        text = _text(t)
        score = sum(text.count(w) for w in words) if words else 1
        if words and score == 0:
            continue
        res.append((score, t))
    res.sort(key=lambda x: (-x[0], STATUS_ORDER.get(x[1]["status"], 9), -(int((x[1]["last_commit"] or "0000").replace("-", "")[:8] or 0))))
    return {"count": len(res), "tools": [_brief(t, lang) for _, t in res[:max(1, min(limit, 60))]]}


def _validation_brief(tool_id: str) -> list:
    return [{"id": v["id"], "summary": v["summary"]} for v in CAT.get("validation", []) if v.get("tool") == tool_id]


@tool()
def get_tool(tool_id: Annotated[str, Field(description="catalog id from search_tools, e.g. xfoil, openvsp")],
             lang: Lang = "") -> dict:
    """Returns one tool's full card: links, licence, last commit, status, scope, summary, when to use, known issues,
    sources, MCP servers, and the workflows and validation rows that use it. Unknown id: did_you_mean."""
    lang = _lang(lang)
    t = TOOLS.get(tool_id)
    if not t:
        close = [i for i in TOOLS if tool_id.lower() in i or i in tool_id.lower()]
        return {"error": f"unknown tool_id '{tool_id}'", "did_you_mean": close[:5]}
    wf = [{"id": w["id"], "title": w["title"]} for w in CAT["workflows"] if any(s["tool"] == tool_id for s in w["steps"])]
    return L(dict(t, status_label=CAT["statuses"][t["status"]], workflows=wf, validation=_validation_brief(tool_id)), lang)


@tool()
def find_workflows(aircraft: Annotated[str, Field(description="aircraft type id, see get_taxonomy")] = "",
                   stage: Annotated[str, Field(description="concept, preliminary, detail or test")] = "",
                   query: Query = "", lang: Lang = "") -> dict:
    """Start here for a design task. Returns recommended tool chains: ordered steps (tool, what to do), a check that
    tells when the result can be trusted, and for steps whose tool was compared with measurements, how far it was
    (validation). For single programs use search_tools."""
    lang = _lang(lang, query)
    words = [w for w in re.split(r"\W+", query.lower()) if w]
    out = []
    for w in CAT["workflows"]:
        if aircraft and aircraft not in w["aircraft"]:
            continue
        if stage and stage != w["stage"]:
            continue
        if words:
            text = " ".join([w["title"]["ru"], w["title"]["en"], w["goal"]["ru"], w["goal"]["en"]] + [s["what"]["ru"] + " " + s["what"]["en"] + " " + s["tool"] for s in w["steps"]]).lower()
            if not any(x in text for x in words):
                continue
        steps = []
        for s in w["steps"]:
            st = dict(s, name=TOOLS[s["tool"]]["name"], url=TOOLS[s["tool"]]["url"], status=TOOLS[s["tool"]]["status"])
            val = _validation_brief(s["tool"])
            if val:
                st["validation"] = val
            steps.append(st)
        out.append(dict(w, steps=steps))
    return {"count": len(out), "workflows": L(out, lang)}


@tool()
def list_gaps(query: Query = "",
              mark: Annotated[str, Field(description="window or forbidden")] = "",
              detail: Annotated[bool, Field(description="True: reasons and sources for every gap")] = False,
              lang: Lang = "") -> dict:
    """Check before promising a tool exists. Returns niches with no ready open tool ('window': partial solutions
    nearby; 'forbidden': blocked by physics for cheap methods) and what the catalog leaves out. Default: outline
    (id, mark, title); a query or detail=True adds what is near, why and sources."""
    lang = _lang(lang, query)
    if mark and mark not in CAT["gap_marks"]:
        raise ToolError("unknown mark; use one of " + ", ".join(CAT["gap_marks"]))
    words = [w for w in re.split(r"\W+", query.lower()) if w]
    gaps = []
    for g in CAT["gaps"]:
        if mark and g["mark"] != mark:
            continue
        if words:
            text = " ".join([g["id"], g["title"]["ru"], g["title"]["en"], g["near"]["ru"], g["near"]["en"], g["why"]["ru"], g["why"]["en"]]).lower()
            if not any(x in text for x in words):
                continue
        gaps.append(g if (detail or words) else {k: g[k] for k in ("id", "mark", "title")})
    out = {"count": len(gaps), "gaps": gaps, "marks": CAT["gap_marks"], "out_of_scope": CAT["out_of_scope"]}
    if not (detail or words):
        out["more"] = {"ru": "Подробности: query=… или detail=True.", "en": "Details: query=… or detail=True."}
    return L(out, lang)


@tool()
def get_classifier(branch: Annotated[str, Field(description="branch id for one branch in full; 'all' for everything")] = "",
                   lang: Lang = "") -> dict:
    """Returns the classifier of flying craft: 9 branches by what holds the craft up, 34 leaves, each with catalog
    types and coverage (covered/partial/none). No branch: outline; branch=<id>: one branch; 'all': plus facets and
    how ICAO, FAA, EASA, UK, the Russian Air Code and IMO split craft. For filter ids use get_taxonomy."""
    lang = _lang(lang)
    cl = CAT["classifier"]
    head = {"principle": cl["principle"], "coverage_rule": cl["coverage_rule"], "summary": cl["summary"]}
    if branch == "all":
        return L(head | {"branches": cl["branches"], "facets": cl["facets"], "regulators": cl["regulators"]}, lang)
    if branch:
        found = [b for b in cl["branches"] if b["id"] == branch]
        if not found:
            raise ToolError("unknown branch; use one of " + ", ".join(b["id"] for b in cl["branches"]) + " or all")
        return L(head | {"branches": found}, lang)
    outline = [{"id": b["id"], "name": b["name"],
                "leaves": [{"id": l["id"], "name": l["name"], "coverage": l["coverage"]["status"]} for l in b["leaves"]]}
               for b in cl["branches"]]
    return L(head | {"branches": outline,
                     "facets": [{"id": f["id"], "name": f["name"]} for f in cl["facets"]],
                     "regulators": [{"id": r["id"], "name": r["name"]} for r in cl["regulators"]],
                     "more": {"ru": "Ветвь целиком: branch=<id>; всё с разбивками регуляторов: branch='all'.",
                              "en": "One branch in full: branch=<id>; everything with the regulators' splits: branch='all'."}}, lang)


PROCESS_PARTS = {
    "standards": {"ru": "стандарты-источники с датой, доступом (бесплатно/платно) и тем, что взять из каждого",
                  "en": "source standards with date, free or paid access and what to take from each"},
    "stages": {"ru": "этапы с воротами и уровнями готовности", "en": "stages with gates and readiness levels"},
    "methods": {"ru": "четыре способа проверки: анализ, осмотр, демонстрация, испытание",
                "en": "the four verification methods: analysis, inspection, demonstration, test"},
    "change": {"ru": "порядок доработки: список влияния и критерий малого и большого изменения (14 CFR 21.93)",
               "en": "the change procedure: impact checklist and the minor/major test of 14 CFR 21.93"},
    "test_card": {"ru": "шаблон карточки испытания", "en": "a test-card template"},
    "conflicts": {"ru": "где авиация и море расходятся", "en": "where aviation and marine practice disagree"},
}


@tool()
def get_process(part: Annotated[str, Field(description="standards, stages, methods, change, test_card, conflicts, or all")] = "",
                lang: Lang = "") -> dict:
    """Returns how to run the development of a small experimental craft, built from NASA SP-2016-6105, SAE ARP4754B,
    ARP4761A, EIA-649C, 14 CFR 21.93, FAA AC 90-89C, IMO MSC.1/Circ.1592 and TRL. Without part: an outline of the
    parts; part=<name> gives that part in full; part='all' everything."""
    lang = _lang(lang)
    pr = CAT["process"]
    head = {"intro": pr["intro"], "scope": pr["scope"]}
    if part == "all":
        return L(head | {k: pr[k] for k in ("summary",) + tuple(PROCESS_PARTS)}, lang)
    if part:
        if part not in PROCESS_PARTS:
            raise ToolError("unknown part; use one of " + ", ".join(PROCESS_PARTS) + " or all")
        return L(head | {part: pr[part]}, lang)
    return L(head | {"summary": pr["summary"], "parts": PROCESS_PARTS,
                     "more": {"ru": "Раздел целиком: part=<имя>; всё сразу: part='all'.",
                              "en": "One part in full: part=<name>; everything: part='all'."}}, lang)


@tool()
def list_benchmarks(lang: Lang = "") -> dict:
    """Returns published reference numbers for sanity checks (e.g. wind-tunnel L/D of a 200 g model, open vs
    commercial flutter speed) with sources. For how far one catalog tool was from measurements use get_validation."""
    return {"benchmarks": L(CAT["benchmarks"], _lang(lang))}


@tool()
def glossary(query: Annotated[str, Field(description="term or word, Russian or English; 'all' for every definition")] = "",
             lang: Lang = "") -> dict:
    """Returns short RU/EN definitions of aircraft-design terms, with Chinese/Japanese search keywords where useful.
    A query matches the term or its definition. Without a query: only the list of terms (id and name)."""
    lang = _lang(lang, "" if query == "all" else query)
    q = query.lower().strip()
    if not q:
        return {"count": len(CAT["glossary"]), "terms": L([{"id": g["id"], "term": g["term"]} for g in CAT["glossary"]], lang)}
    items = [g for g in CAT["glossary"] if q == "all" or q in (g["id"] + g["term"]["ru"] + g["term"]["en"] + g["definition"]["ru"] + g["definition"]["en"]).lower()]
    return {"count": len(items), "terms": L(items, lang)}


@tool()
def get_case(case_id: Annotated[str, Field(description="case id")] = "strizh",
             lang: Lang = "") -> dict:
    """Returns a worked design case and its backlog of checks, each mapped to a catalog tool. Available: 'strizh'
    (joined-diamond-wing pylon racer). An unknown id returns the list of available cases."""
    lang = _lang(lang)
    for c in CAT["cases"]:
        if c["id"] == case_id:
            c = dict(c, backlog=[dict(b, name=TOOLS[b["tool"]]["name"]) for b in c["backlog"]])
            return L(c, lang)
    return {"error": f"unknown case '{case_id}'", "available": [c["id"] for c in CAT["cases"]]}


# Калькуляторы собраны в один инструмент calculate: список инструментов у агента вдвое короче.
# Calculators live behind one tool, calculate: the agent's tool list is about half as long.
CALC_DOCS = {
    "atmosphere": "U.S. Standard Atmosphere 1976 (equal to ISA below 32 km), −500 m to 86 km: temperature, pressure, density, "
                  "speed of sound, viscosity. altitude_m is geopotential as in ISA tables; geometric=True for height above sea "
                  "level (matters above ~20 km). delta_t shifts temperature (°C) at standard pressure.",
    "reynolds_mach": "Reynolds number (speed × chord / kinematic viscosity) and Mach number at a given altitude.",
    "stall_speed": "Stall speed from mass, wing area and maximum lift coefficient; also 1.3·Vs approach speed.",
    "wing_loading": "Wing loading in kg/m² and g/dm², plus cubic wing loading (oz/ft^1.5) with the usual RC-model class.",
    "froude_model": "Dynamically similar (Froude-scaled) flying model: model mass, speed and inertias for a length scale "
                    "(full/model), plus time and Reynolds factors. rho_full/rho_model when the two fly at different densities.",
    "cavitation": "Hydrofoil cavitation: cavitation number at speed and depth, and the speed where it starts (sigma = -Cp_min). "
                  "cp_min is the section's minimum pressure coefficient (negative, e.g. from XFOIL). Salt water by default.",
    "parachute_descent": "Steady descent rate, or canopy size for a target rate: V = sqrt(2·m·g / (rho·CD0·S0)). mass_kg: all under "
                         "the canopy. Canopy as area_m2 (nominal S0) or diameter_m (D0), and/or target_speed_m_s. canopy: "
                         "flat_circular, extended_skirt_10, ringsail, ringslot, disk_gap_band, conical_ribbon, flat_ribbon, "
                         "guide_surface_ribbed (CD0 ranges from Knacke / AFFDL-TR-78-151), or pass cd0. Returns the rate with its "
                         "range, landing energy and equivalent free-fall height.",
    "buoyancy": "Lift of a balloon, airship or aerostat: L = V·(rho_air − rho_gas), gas at ambient pressure, dry air. gas: helium, "
                "hydrogen or hot_air (gas_temp_c = inside air, default 100 °C); for helium/hydrogen gas_temp_c is optional "
                "superheat and purity the lifting-gas share. volume_m3 gives gross lift; add mass_kg (everything but the gas) for "
                "net lift and the volume needed. Ambient: ISA at altitude_m, or ambient_temp_c / delta_t.",
    "rotor_hover": "Hover power by momentum theory: T = m·g/n, v_i = sqrt(T/(2·rho·A)), P = T·v_i/FM per rotor. fm: NASA measured "
                   "0.58–0.72 for 9–15 in drone rotors. download: share of thrust lost on the body (NASA 5–15 %). "
                   "drive_efficiency (motor+ESC, NASA 50–77 %) gives electrical power; battery_wh and usable_fraction give hover "
                   "time. No coaxial or overlap correction.",
    "rocket_delta_v": "Ideal velocity gain of one stage: dv = Isp·g0·ln(m0/mf), no gravity, drag or steering losses. Give "
                      "final_mass_kg or propellant_kg; with thrust_N also thrust-to-weight, mass flow and burn time.",
    "entry_heating": "Atmospheric entry: stagnation-point convective heat flux by Sutton–Graves, q = k·sqrt(rho/Rn)·V³ (Earth air, "
                     "cold wall, no radiation), plus Mach and dynamic pressure. altitude_m geometric, up to 86 km. W/cm² with a "
                     "range for k 1.63e-4…1.83e-4.",
}
CALC_SHORT = {
    "atmosphere": "standard atmosphere to 86 km: T, p, rho, a, mu",
    "reynolds_mach": "Reynolds and Mach numbers",
    "stall_speed": "stall and approach speed",
    "wing_loading": "wing loading, cubic loading, RC class",
    "froude_model": "Froude-scaled flying model: mass, speed, inertias",
    "cavitation": "hydrofoil cavitation number and onset speed",
    "parachute_descent": "parachute descent rate or canopy size",
    "buoyancy": "balloon or airship lift: helium, hydrogen, hot air",
    "rotor_hover": "multirotor or helicopter hover power and time",
    "rocket_delta_v": "ideal delta-v of one rocket stage",
    "entry_heating": "entry stagnation-point heat flux (Sutton–Graves)",
}
CALCS = {n: getattr(calc, n) for n in CALC_DOCS}


def _signature(fn) -> str:
    import inspect
    parts = []
    for p in inspect.signature(fn).parameters.values():
        if p.name == "lang":
            continue
        parts.append(p.name if p.default is inspect.Parameter.empty else f"{p.name}={p.default!r}")
    return f"{fn.__name__}({', '.join(parts)})"


def _calc_help() -> dict:
    return {"calculators": [{"name": n, "call": _signature(CALCS[n]), "about": CALC_DOCS[n]} for n in CALC_DOCS],
            "usage": "calculate(name='stall_speed', params={'mass_kg': 150, 'wing_area_m2': 10, 'cl_max': 1.2})"}


def _round(x: Any, digits: int = 5) -> Any:
    """Пять значащих цифр: точнее исходные данные калькуляторов не знают, а лишние знаки стоят агенту токенов.
    Five significant digits: the inputs are not known better, and extra digits cost the agent tokens."""
    if isinstance(x, float):
        return float(f"{x:.{digits}g}")
    if isinstance(x, dict):
        return {k: _round(v, digits) for k, v in x.items()}
    if isinstance(x, list):
        return [_round(v, digits) for v in x]
    return x


def calculate(name: Annotated[str, Field(description="calculator name or help")],
              params: Annotated[dict | None, Field(description="its arguments by name, SI units")] = None,
              lang: Lang = "") -> dict:
    import inspect
    fn = CALCS.get(name)
    if not fn:
        return {"error": f"unknown calculator '{name}'" if name not in ("", "help") else None, **_calc_help()}
    args = dict(params or {})
    if "lang" in inspect.signature(fn).parameters:
        args["lang"] = _lang(args.get("lang") or lang)
    else:
        args.pop("lang", None)
    allowed = set(inspect.signature(fn).parameters)
    unknown = sorted(set(args) - allowed)
    if unknown:
        raise ToolError(f"{name}: unknown parameter(s) {unknown}; expected {_signature(fn)}")
    try:
        return _round(fn(**args))
    except TypeError as e:
        raise ToolError(f"{name}: {e}; expected {_signature(fn)}") from None
    except ValueError as e:
        raise ToolError(str(e)) from None


calculate.__doc__ = (
    "Runs one engineering calculator and returns its numbers (5 significant digits); plain arithmetic, nothing is stored. "
    "name = one of the calls below, params = its arguments by name (SI units). "
    "name='help' returns every calculator with its full notes.\n" +
    "\n".join(_signature(CALCS[n]) + " — " + CALC_SHORT[n] for n in CALC_DOCS))
tool()(calculate)


@tool()
def get_validation(tool_id: Annotated[str, Field(description="catalog id, e.g. xfoil")] = "",
                   quantity: Annotated[str, Field(description="CL, CD, Cm, cl_max…")] = "",
                   task: Annotated[str, Field(description="benchmark task id")] = "",
                   lang: Lang = "") -> dict:
    """Returns the validation matrix: who computed what with which tool and how far it was from measurements (diff_pct,
    over/under), with source, case and caveats. Use it before trusting a tool's absolute numbers. Also lists benchmark
    tasks (open test data anyone can compute and send in); task=<id> gives one with its rows. For reference numbers
    not tied to a tool use list_benchmarks."""
    lang = _lang(lang)
    tasks = CAT.get("tasks", [])
    if task and task not in {t["id"] for t in tasks}:
        raise ToolError("unknown task; use one of " + ", ".join(t["id"] for t in tasks))
    rows = [v for v in CAT.get("validation", []) if (not tool_id or v.get("tool") == tool_id) and (not task or v.get("task") == task)]
    if quantity:
        q = quantity.lower()
        rows = [dict(v, points=[p for p in v["points"] if p["quantity"].lower() == q]) for v in rows]
        rows = [v for v in rows if v["points"]]
    out = {"count": len(rows), "rows": rows, "how_to_add": _contribute_links()["calculation"]}
    if task:
        out["task"] = next(t for t in tasks if t["id"] == task)
        out["how_to_add"] += "&task=" + task
    else:
        out["tasks"] = [{"id": t["id"], "title": t["title"], "entries": len(t["entries"])} for t in tasks]
    return L(out, lang)


def _contribute_links() -> dict:
    base = f"https://github.com/{CAT['repo']}"
    return {"repo": base,
            "new_tool": f"{base}/issues/new?template=new_tool.yml",
            "correction": f"{base}/issues/new?template=correction.yml",
            "calculation": f"{base}/issues/new?template=calculation.yml",
            "new_topic": f"{base}/issues/new?template=new_topic.yml",
            "guide": f"{base}/blob/main/CONTRIBUTING.md"}


@tool()
def how_to_contribute(lang: Lang = "") -> dict:
    """Returns GitHub issue-form links (no Git needed) for a new tool, a correction, a calculation for the validation
    matrix or a new topic, and the licences.
    Agents: offer these links to the user; do not file issues on the user's behalf without asking."""
    lang = _lang(lang)
    return L({"links": _contribute_links(),
              "license": {"code": CAT["license"]["code"], "data": CAT["license"]["data"]},
              "note": {"ru": "Формы не требуют знания Git: опишите своими словами, хранители переведут в формат каталога со ссылкой на источник.",
                       "en": "The forms need no Git: describe it in your own words; maintainers turn it into catalog format with a source link."}}, lang)


@server.resource("aviateka://catalog", name="catalog", mime_type="application/json", description="The whole Aviateka catalog (RU/EN) as JSON.")
def catalog_resource() -> str:
    return json.dumps(CAT, ensure_ascii=False)


@server.prompt()
def plan_design(aircraft_type: str, goal: str, lang: str = "") -> str:
    """Prompt template: plan the analysis chain for an aircraft concept using Aviateka."""
    if _lang(lang, aircraft_type, goal) == "en":
        return (f"Plan the design analysis for a {aircraft_type} with the goal: {goal}. Use find_workflows (aircraft='{aircraft_type}'), "
                "then get_tool for each step. Prefer active tools, say which tools are stale or unverified, check list_gaps for missing capabilities "
                "and list_benchmarks for expected accuracy. End with an ordered plan: step, tool, input, output, acceptance check.")
    return (f"Спланируй расчёты для аппарата типа {aircraft_type}, цель: {goal}. Начни с find_workflows (aircraft='{aircraft_type}'), "
            "затем get_tool по каждому шагу. Предпочитай живые инструменты, отметь устаревшие и непроверенные, проверь list_gaps на отсутствующие возможности "
            "и list_benchmarks на ожидаемую точность. В конце — упорядоченный план: шаг, инструмент, вход, выход, критерий приёмки.")


def main() -> None:
    if "--http" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000
        # --host 0.0.0.0 для облака (Hugging Face Space, Docker); по умолчанию только этот компьютер.
        # --host 0.0.0.0 for a cloud host (Hugging Face Space, Docker); default is this machine only.
        host = sys.argv[sys.argv.index("--host") + 1] if "--host" in sys.argv else "127.0.0.1"
        try:
            server.run("streamable-http", host=host, port=port)
        except TypeError:                       # SDK 1.x takes host and port from settings
            server.settings.host, server.settings.port = host, port
            server.run("streamable-http")
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
