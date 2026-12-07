"""Aviateka MCP server: open aircraft-design tools, workflows, gaps, benchmarks, validation matrix, glossary and calculators (RU/EN).

Run (stdio, for Claude Desktop and other MCP clients):   aviateka-mcp          (or: python -m aviateka_mcp)
Run (HTTP, streamable):                                   aviateka-mcp --http [--port 8000]
Works with the official MCP Python SDK 1.x (FastMCP) and 2.x (MCPServer)."""
import json, os, re, sys
from typing import Any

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


def _lang(lang: str) -> str:
    return lang if lang in ("ru", "en") else "ru"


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
    "structures, aeroelasticity, MDO) with bilingual RU/EN data as of " + CAT["as_of"] + ". "
    "Start with find_workflows for a task or aircraft type, then search_tools / get_tool for details. "
    "Check list_gaps before promising that a tool exists, and list_benchmarks for expected accuracy. "
    "Statuses: active = code changed within 365 days; stale = older; unknown = date not checked. "
    "Licences marked null were not verified: check the repository. Calculators go through calculate(name, params): atmosphere, reynolds_mach, stall_speed, wing_loading, froude_model, cavitation, parachute_descent, buoyancy, rotor_hover, rocket_delta_v, entry_heating; calculate(name='help') lists their parameters. "
    "Covers flying craft of every kind: aircraft and rotorcraft, fabric craft and balloons, airships, seaplanes, WIG and hydrofoil craft, high-speed and entry vehicles, civil rockets; get_classifier shows the craft classes and how well each is covered. get_process gives a development and verification procedure for small teams (stages with gates, verification methods, the change procedure, a test card) built from NASA, SAE ARP4754B/4761A, EIA-649C, 14 CFR 21.93, FAA AC 90-89C and IMO sources. get_validation shows how well tools matched measurements. "
    "Many tools have an MCP server of their own (XFOIL, OpenVSP, AVL, SU2, TiGL, Aviary, flow5, JSBSim…): search_tools(has_mcp=True) lists them, get_tool shows how to install each, what it needs and how it was checked. "
    "get_changelog lists versions and what changed; how_to_contribute says how to send corrections and calculations. "
    "Pass lang='en' for English, default is Russian."
)

try:
    server = MCPServer(name="aviateka", instructions=INSTRUCTIONS, version=CAT["version"])
except TypeError:                       # SDK 1.x has no version argument
    server = MCPServer(name="aviateka", instructions=INSTRUCTIONS)


@server.tool()
def get_taxonomy(lang: str = "ru") -> dict:
    """Disciplines, fidelity levels (L0 handbook, L1 potential flow, L2 mid, L3 CFD/FEM, EXP measured), design stages, aircraft types and status labels. Use the ids as filters in other tools."""
    lang = _lang(lang)
    return L({k: CAT[k] for k in ("disciplines", "fidelity", "stages", "aircraft", "statuses")} | {"version": CAT["version"], "as_of": CAT["as_of"], "method": CAT["method"]}, lang)


@server.tool()
def get_changelog(lang: str = "ru") -> dict:
    """Catalog version, numbering rules and the change history, newest first."""
    lang = _lang(lang)
    return L({"version": CAT["version"], "versioning": CAT["versioning"], "changelog": CAT["changelog"]}, lang)


@server.tool()
def search_tools(query: str = "", discipline: str = "", aircraft: str = "", stage: str = "", fidelity: str = "",
                 include_stale: bool = True, has_mcp: bool = False, lang: str = "ru", limit: int = 20) -> dict:
    """Search open aircraft-design tools. query: free text in Russian or English (e.g. 'флаттер', 'propeller', 'low Reynolds').
    Filters take taxonomy ids: discipline (aero, airfoil, cfd, propulsion, stability, flightsim, sysid, structures, aeroelastic, mdo, geometry, hydro),
    aircraft (transport, ga, racer, glider, rc, uav, hale, evtol, rotorcraft, autogyro, compound, cyclocopter, hpa, flapping, wig, hydrofoil, seaplane, paraglider, hangglider, parachute, kite, balloon, airship, highspeed, reentry, rocket, planetary, hovercraft), stage (concept, preliminary, detail, test),
    fidelity (L0, L1, L2, L3, EXP). has_mcp=True keeps only tools with an MCP server an agent can connect to run them. Active tools come first."""
    lang = _lang(lang)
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


@server.tool()
def get_tool(tool_id: str, lang: str = "ru") -> dict:
    """Full card of one tool: links, licence, last commit, status, disciplines, fidelity, stages, aircraft, summary, when to use, known issues, sources, and the workflows that use it."""
    lang = _lang(lang)
    t = TOOLS.get(tool_id)
    if not t:
        close = [i for i in TOOLS if tool_id.lower() in i or i in tool_id.lower()]
        return {"error": f"unknown tool_id '{tool_id}'", "did_you_mean": close[:5]}
    wf = [{"id": w["id"], "title": w["title"]} for w in CAT["workflows"] if any(s["tool"] == tool_id for s in w["steps"])]
    val = [{"id": v["id"], "summary": v["summary"]} for v in CAT.get("validation", []) if v.get("tool") == tool_id]
    return L(dict(t, status_label=CAT["statuses"][t["status"]], workflows=wf, validation=val), lang)


@server.tool()
def find_workflows(aircraft: str = "", stage: str = "", query: str = "", lang: str = "ru") -> dict:
    """Recommended tool chains for a design task: ordered steps (tool + what to do) and a check that tells when the result can be trusted.
    Filter by aircraft type id, stage id, or free text (e.g. 'флаттер', 'propeller')."""
    lang = _lang(lang)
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
        steps = [dict(s, name=TOOLS[s["tool"]]["name"], url=TOOLS[s["tool"]]["url"], status=TOOLS[s["tool"]]["status"]) for s in w["steps"]]
        out.append(dict(w, steps=steps))
    return {"count": len(out), "workflows": L(out, lang)}


@server.tool()
def list_gaps(lang: str = "ru") -> dict:
    """Niches where no ready open tool was found. mark 'window' = partial solutions nearby, can be filled; 'forbidden' = blocked by physics for cheap methods. Also lists what the catalog does not cover."""
    lang = _lang(lang)
    return L({"gaps": CAT["gaps"], "marks": CAT["gap_marks"], "out_of_scope": CAT["out_of_scope"]}, lang)


@server.tool()
def get_classifier(lang: str = "ru", branch: str = "") -> dict:
    """Classifier of flying craft: 9 branches by what holds the craft in the air (lighter than air, fixed, soft, rotary
    and flapping wing, powered lift, ground effect and water, rockets and space, other worlds and unusual), 34 leaves,
    and for each leaf the catalog types and coverage (tools, workflows, status covered / partial / none).
    Also cross-cutting facets (take-off, speed, crew, propulsion, mass and rules, layout, purpose, environment) and how
    ICAO, the UK, FAA, EASA, the Russian Air Code and IMO split craft, with sources. branch: optional branch id."""
    lang = _lang(lang)
    cl = CAT["classifier"]
    branches = cl["branches"]
    if branch:
        branches = [b for b in branches if b["id"] == branch]
        if not branches:
            raise ToolError("unknown branch; use one of " + ", ".join(b["id"] for b in cl["branches"]))
    return L({"principle": cl["principle"], "coverage_rule": cl["coverage_rule"], "summary": cl["summary"],
              "branches": branches, "facets": cl["facets"], "regulators": cl["regulators"]}, lang)


@server.tool()
def get_process(lang: str = "ru", part: str = "") -> dict:
    """How to run the development of a small experimental craft: stages with gates and readiness levels, the four
    verification methods (analysis, inspection, demonstration, test), the change procedure with an impact checklist
    and the minor/major test of 14 CFR 21.93, a test-card template, where aviation and marine practice disagree,
    and the standards it is built from (NASA SP-2016-6105, SAE ARP4754B, ARP4761A, EIA-649C, FAA AC 90-89C, IMO
    MSC.1/Circ.1592, TRL) with date, free or paid access and what to take from each.
    part: optional — standards, stages, methods, change, test_card or conflicts."""
    lang = _lang(lang)
    pr = CAT["process"]
    parts = ("standards", "stages", "methods", "change", "test_card", "conflicts")
    if part:
        if part not in parts:
            raise ToolError("unknown part; use one of " + ", ".join(parts))
        return L({"intro": pr["intro"], "scope": pr["scope"], part: pr[part]}, lang)
    return L({k: pr[k] for k in ("intro", "scope", "summary") + parts}, lang)


@server.tool()
def list_benchmarks(lang: str = "ru") -> dict:
    """Published reference numbers for sanity checks (wind-tunnel L/D of a 200 g model, open vs commercial flutter speed, OpenVSP propeller error, etc.) with sources."""
    return {"benchmarks": L(CAT["benchmarks"], _lang(lang))}


@server.tool()
def glossary(query: str = "", lang: str = "ru") -> dict:
    """Short RU/EN definitions of aircraft-design terms, with Chinese/Japanese search keywords where useful. Empty query returns all terms."""
    lang = _lang(lang)
    q = query.lower().strip()
    items = [g for g in CAT["glossary"] if not q or q in (g["id"] + g["term"]["ru"] + g["term"]["en"] + g["definition"]["ru"] + g["definition"]["en"]).lower()]
    return {"count": len(items), "terms": L(items, lang)}


@server.tool()
def get_case(case_id: str = "strizh", lang: str = "ru") -> dict:
    """A worked design case and its backlog of checks mapped to catalog tools. Available: 'strizh' (joined-diamond-wing pylon racer)."""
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


def calculate(name: str, params: dict | None = None, lang: str = "ru") -> dict:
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
        return fn(**args)
    except TypeError as e:
        raise ToolError(f"{name}: {e}; expected {_signature(fn)}") from None
    except ValueError as e:
        raise ToolError(str(e)) from None


calculate.__doc__ = (
    "Engineering calculators. name = one of the calls below, params = its arguments by name (SI units). "
    "name='help' returns every calculator with its full notes.\n" +
    "\n".join(_signature(CALCS[n]) + " — " + CALC_SHORT[n] for n in CALC_DOCS))
server.tool()(calculate)


@server.tool()
def get_validation(tool_id: str = "", quantity: str = "", task: str = "", lang: str = "ru") -> dict:
    """Validation matrix: who computed what with which tool and how far it was from measurements (diff_pct, direction over/under).
    Filter by tool_id (catalog id) or quantity (CL, CD, Cm…). Each row names its source, the comparison case and caveats.
    Use it before trusting a tool's absolute numbers. Benchmark tasks (one case with open test data that anyone can compute
    and send in): the reply lists them; task=<id> gives the task in full and only the rows that answer it."""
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


@server.tool()
def how_to_contribute(lang: str = "ru") -> dict:
    """Where to send a new tool, a correction, your own calculation for the validation matrix or a new topic.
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
def plan_design(aircraft_type: str, goal: str, lang: str = "ru") -> str:
    """Prompt template: plan the analysis chain for an aircraft concept using Aviateka."""
    if _lang(lang) == "en":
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
