"""Passive tree: shortest paths, and drawing them so a beginner sees exactly where to click.

Two ways to draw the same plan:
- `draw`   on the player's own screenshot (needs a model that can see images and point at two known nodes)
- `render` a clean map from the tree data (needs no image at all, so it is right for every model)

Data comes from the player's Path of Building 2 installation. Nothing from the tree is shipped here.
"""

from __future__ import annotations

import json
import math
import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from .config import DATA_DIR, DRAWINGS_DIR, settings, tree_file

_TOKEN = re.compile(r'\s*(?:(--[^\n]*)|(\[\[.*?\]\])|("(?:\\.|[^"\\])*")|(-?\d+\.?\d*(?:e-?\d+)?)|([A-Za-z_]\w*)|(.))', re.S)
CACHE_FORMAT = 2


class TreeError(Exception):
    """Shown to the model as-is, so the text has to say what to do next."""


# ---------------- reading tree.lua ----------------

def _tokens(src: str):
    for m in _TOKEN.finditer(src):
        if m.group(2):
            yield "str", m.group(2)[2:-2]
        elif m.group(3):
            yield "str", m.group(3)[1:-1].replace('\\"', '"').replace("\\n", "\n")
        elif m.group(4):
            g = m.group(4)
            yield "num", float(g) if ("." in g or "e" in g) else int(g)
        elif m.group(5):
            yield "name", m.group(5)
        elif m.group(6) and m.group(6).strip():
            yield "op", m.group(6)


def parse_lua(src: str):
    """Parse the `return { ... }` table literal. Data only: no Lua is executed."""
    toks, pos = list(_tokens(src)), 0

    def value():
        nonlocal pos
        kind, v = toks[pos]
        if (kind, v) == ("op", "{"):
            pos += 1
            d, arr = {}, []
            while toks[pos] != ("op", "}"):
                if toks[pos] == ("op", "["):
                    pos += 1
                    k = value()
                    pos += 2  # ] =
                    d[k] = value()
                elif toks[pos][0] == "name" and toks[pos + 1] == ("op", "="):
                    k = toks[pos][1]
                    pos += 2
                    d[k] = value()
                else:
                    arr.append(value())
                if toks[pos] in (("op", ","), ("op", ";")):
                    pos += 1
            pos += 1
            return arr if (arr and not d) else d
        pos += 1
        return {"true": True, "false": False, "nil": None}.get(v, v) if kind == "name" else v

    while pos < len(toks) and toks[pos] != ("name", "return"):
        pos += 1
    if pos >= len(toks):
        raise TreeError("The passive tree file has an unknown format. Update Path of Building 2.")
    pos += 1
    return value()


def _vals(x) -> list:
    return list(x.values()) if isinstance(x, dict) else (x or [])


def _angle(per_orbit: int, index: int) -> float:
    if per_orbit == 16:
        degs = [0, 30, 45, 60, 90, 120, 135, 150, 180, 210, 225, 240, 270, 300, 315, 330]
        return math.radians(degs[index])
    if per_orbit == 40:
        degs = [0, 10, 20, 30, 40, 45, 50, 60, 70, 80, 90, 100, 110, 120, 130, 135, 140, 150, 160, 170, 180, 190, 200, 210,
                220, 225, 230, 240, 250, 260, 270, 280, 290, 300, 310, 315, 320, 330, 340, 350]
        return math.radians(degs[index])
    return 2 * math.pi * index / per_orbit


def _convert(t: dict) -> dict:
    radii, per_orbit = _vals(t["constants"]["orbitRadii"]), _vals(t["constants"]["skillsPerOrbit"])
    nodes = {}
    for nid, n in t["nodes"].items():
        if not isinstance(n, dict) or not str(nid).isdigit():
            continue
        xy = None
        if "group" in n:
            g, o = t["groups"][n["group"]], n.get("orbit", 0)
            a = _angle(per_orbit[o], n.get("orbitIndex", 0))
            xy = [round(g["x"] + math.sin(a) * radii[o], 2), round(g["y"] - math.cos(a) * radii[o], 2)]
        options = n.get("options")
        variants = {}
        if isinstance(options, dict) and not n.get("isAttribute"):
            variants = {k: {"name": v.get("name"), "stats": _vals(v.get("stats"))}
                        for k, v in options.items() if isinstance(k, str) and isinstance(v, dict)}
        nodes[str(nid)] = {
            "name": n.get("name") or "?", "stats": [str(s) for s in _vals(n.get("stats"))], "xy": xy,
            "links": [int(c["id"]) for c in _vals(n.get("connections")) if isinstance(c, dict)],
            "kind": ("keystone" if n.get("isKeystone") else "notable" if n.get("isNotable") else
                     "jewel" if n.get("isJewelSocket") else "attribute" if n.get("isAttribute") else "small"),
            "ascendancy": n.get("ascendancyName"), "ascendancy_start": bool(n.get("isAscendancyStart")),
            "classes": _vals(n.get("classesStart")), "variants": variants,
            "skip": bool(n.get("isOnlyImage") or n.get("isMastery")), "locked": bool(n.get("unlockConstraint")),
        }
    classes = {c["name"]: [a.get("name") or a.get("id") for a in _vals(c.get("ascendancies")) if isinstance(a, dict)]
               for c in _vals(t["classes"]) if isinstance(c, dict) and c.get("name")}
    return {"format": CACHE_FORMAT, "nodes": nodes, "classes": classes}


@dataclass
class Tree:
    nodes: dict[int, dict]
    classes: dict[str, list[str]]
    cls: str
    ascendancy: str | None
    version: str

    def __post_init__(self) -> None:
        self.links: dict[int, set[int]] = {k: set() for k in self.nodes}
        for k, n in self.nodes.items():
            for c in n["links"]:
                if c in self.nodes and self.nodes[c]["ascendancy"] == n["ascendancy"]:
                    self.links[k].add(c)
                    self.links[c].add(k)

    def name(self, i: int) -> str:
        return self._variant(i).get("name") or self.nodes[i]["name"]

    def stats(self, i: int) -> list[str]:
        return self._variant(i).get("stats") or self.nodes[i]["stats"]

    def _variant(self, i: int) -> dict:
        v = self.nodes[i]["variants"]
        return v.get(self.ascendancy or "") or v.get(self.cls) or {}

    def start(self) -> int:
        hit = next((k for k, n in self.nodes.items() if self.cls in n["classes"]), None)
        if hit is None:
            raise TreeError(f"Unknown class '{self.cls}'. Known: {', '.join(sorted(self.classes))}. Use the English class name.")
        return hit

    def ascendancy_start(self) -> int | None:
        return next((k for k, n in self.nodes.items() if n["ascendancy_start"] and n["ascendancy"] == self.ascendancy), None)


def load(cls: str, ascendancy: str | None = None, version: str | None = None) -> Tree:
    f = tree_file(version)
    if not f:
        what = f"for tree version {version} " if version else ""
        raise TreeError(f"No passive tree data {what}was found. Run `uv run poe2-coach setup`, or update Path of Building 2.")
    cache = DATA_DIR / f"tree_{f.parent.name}.json"
    raw = None
    if cache.exists() and cache.stat().st_mtime > f.stat().st_mtime:
        try:
            raw = json.loads(cache.read_text(encoding="utf-8"))
        except ValueError:
            raw = None
    if not raw or raw.get("format") != CACHE_FORMAT:
        raw = _convert(parse_lua(f.read_text(encoding="utf-8")))
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    return Tree({int(k): v for k, v in raw["nodes"].items()}, raw["classes"], cls, ascendancy, f.parent.name)


# ---------------- whose tree is it ----------------

@dataclass
class Allocation:
    normal: set[int]  # normal points plus the class start
    set1: set[int]
    set2: set[int]
    ascendancy: set[int]

    @property
    def all(self) -> set[int]:
        return self.normal | self.set1 | self.set2 | self.ascendancy


def context(cls: str | None = None, extra: list[int] | None = None, character: dict | None = None) -> tuple[Tree, Allocation]:
    """Tree + owned nodes from the PoB2 build. With `cls`, plan from scratch for that class instead."""
    from . import pob

    c = {} if cls else (character or pob.read_character())
    if "error" in c:
        if not (cls := settings()["class"]):
            raise TreeError(c["error"] + " Or pass --class <English class name> to plan from an empty tree.")
        c = {}
    t = load(cls or c["class"], c.get("ascendancy"), c.get("tree_version"))
    owned = [n for n in c.get("nodes", []) if n in t.nodes]
    s1, s2 = set(c.get("weapon_set_1", [])), set(c.get("weapon_set_2", []))
    asc = {n for n in owned if t.nodes[n]["ascendancy"]}
    normal = (set(owned) | set(extra or [])) - s1 - s2 - asc
    normal.add(t.start())
    if (a := t.ascendancy_start()) is not None:
        asc.add(a)
    return t, Allocation(normal, s1 & set(t.nodes), s2 & set(t.nodes), asc)


def describe_allocated(character: dict) -> str:
    try:
        t, a = context(character=character)
    except TreeError as exc:
        return str(exc)
    big = lambda ids: ", ".join(sorted(t.name(i) for i in ids if t.nodes[i]["kind"] in ("notable", "keystone"))) or "none"  # noqa: E731
    asc = a.ascendancy - {t.ascendancy_start()}
    return "\n".join([
        f"Tree version {t.version}. Points spent: {len(a.normal) - 1} normal, {len(a.set1)} weapon set 1, "
        f"{len(a.set2)} weapon set 2, {len(asc)} ascendancy.",
        f"Notables/keystones (normal): {big(a.normal)}", f"Weapon set 1: {big(a.set1)}", f"Weapon set 2: {big(a.set2)}",
        f"Ascendancy: {', '.join(sorted(t.name(i) for i in asc)) or 'none'}"])


# ---------------- paths ----------------

def find_targets(t: Tree, query: str) -> set[int]:
    q = query.strip()
    if q.isdigit():
        if int(q) not in t.nodes:
            raise TreeError(f"There is no passive with id {q} in tree version {t.version}.")
        return {int(q)}
    usable = {k for k, n in t.nodes.items()
              if n["xy"] and not n["skip"] and not n["classes"] and n["ascendancy"] in (None, t.ascendancy)}
    hits = {k for k in usable if t.name(k).casefold() == q.casefold()}
    if hits:
        return hits
    near = sorted({t.name(k) for k in usable if q.casefold() in t.name(k).casefold()})[:8]
    raise TreeError(f"No passive is called '{q}' for {t.ascendancy or t.cls}. Names must be English."
                    + (f" Close: {', '.join(near)}" if near else " Check the spelling with `game wiki tree`."))


def shortest(t: Tree, a: Allocation, starts: set[int], goals: set[int], blocked: set[int]) -> list[int] | None:
    prev: dict[int, int | None] = {s: None for s in starts}
    q = deque(sorted(starts))
    while q:
        u = q.popleft()
        if u in goals:
            path = []
            while u is not None and u not in starts:
                path.append(u)
                u = prev[u]
            return path[::-1]
        for v in sorted(t.links[u]):
            n = t.nodes[v]
            if v in prev or v in blocked or n["classes"] or n["skip"] or not n["xy"]:
                continue
            if n["locked"] and v not in goals:
                continue
            prev[v] = u
            q.append(v)
    return None


def plan(t: Tree, a: Allocation, targets: list[str], weapon_set: int = 0) -> list[dict]:
    """Ordered steps to reach each target in turn.

    Normal points cannot continue out of a weapon-set node, so those nodes are closed to them.
    Weapon-set points may continue from normal nodes and from their own set.
    """
    if weapon_set not in (0, 1, 2):
        raise TreeError("--weapon-set must be 1 or 2.")
    sets = {1: a.set1, 2: a.set2}
    own = set(a.normal) | (sets[weapon_set] if weapon_set else set())
    blocked = (a.set1 | a.set2) - own
    asc = set(a.ascendancy)
    steps: list[dict] = []
    for query in targets:
        goals = find_targets(t, query)
        if goals & (a.all | own | asc):  # several passives can share a name: owning one of them counts
            continue
        in_asc = any(t.nodes[g]["ascendancy"] for g in goals)
        if in_asc and weapon_set:
            raise TreeError(f"'{query}' is an ascendancy passive; weapon-set points cannot buy it.")
        starts = asc if in_asc else own
        path = shortest(t, a, starts, goals, set() if in_asc else blocked)
        if path is None:
            raise TreeError(f"'{query}' cannot be reached from the current tree.")
        starts |= set(path)
        for i in path:
            steps.append({"id": i, "name": t.name(i), "kind": t.nodes[i]["kind"], "stats": t.stats(i), "target": i == path[-1],
                          "points": "ascendancy" if in_asc else f"weapon set {weapon_set}" if weapon_set else "normal"})
    return steps


def render_plan(t: Tree, steps: list[dict], points: int | None = None) -> str:
    if not steps:
        return "Already allocated (with normal, weapon-set or ascendancy points)."
    out = [f"{len(steps)} {steps[0]['points']} point(s), class {t.ascendancy or t.cls}, tree {t.version}:"]
    for n, s in enumerate(steps, 1):
        if points is not None and n == points + 1:
            out.append(f"--- the player has {points} {steps[0]['points']} point(s) now; the rest is for later levels ---")
        tag = f" [{s['kind'].upper()}]" if s["kind"] in ("notable", "keystone", "jewel") else ""
        out.append(f"{n}. {s['name']}{tag} (id {s['id']}): {'; '.join(s['stats']) or '-'}")
    if steps[0]["points"] == "normal":
        out.append("Every step above costs a NORMAL point. Weapon-set points must not be spent on this path: normal points cannot continue "
                   "behind them. Plan weapon-set points separately with --weapon-set 1 (or 2), at the end of a branch.")
    for s in steps:
        twins = [i for i in find_targets(t, s["name"]) - {s["id"]} if t.stats(i) != s["stats"]] if s["target"] and s["kind"] != "attribute" else []
        if twins:
            out.append(f"NOTE: other passives are also called '{s['name']}' (ids {', '.join(map(str, sorted(twins)))}) with different "
                       f"effects. The nearest one was chosen. Compare the effect with the guide and pass the id if it is another one.")
    return "\n".join(out)


# ---------------- drawing ----------------

COLORS = {"owned": (225, 225, 225), "now": (70, 255, 90), "later": (255, 215, 0), "set": (90, 200, 255), "edge": (70, 78, 92),
          "idle": (96, 104, 120), "bg": (17, 20, 27)}


@dataclass
class Fit:
    scale: float
    ox: float
    oy: float
    error: float

    def __call__(self, xy) -> tuple[float, float]:
        return self.ox + xy[0] * self.scale, self.oy + xy[1] * self.scale


def fit_anchors(t: Tree, anchors: dict[int, tuple[float, float]]) -> Fit:
    """Least-squares zoom + offset. The in-game tree never rotates, so even two anchors can disagree:
    a misidentified node shows up as an error instead of a confidently wrong drawing."""
    if len(anchors) < 2:
        raise TreeError("Give at least two --anchor ID=X,Y (three is safer), far apart from each other.")
    for i in anchors:
        if i not in t.nodes or not t.nodes[i]["xy"]:
            raise TreeError(f"Anchor {i} is not a passive in tree {t.version}.")
    T = [t.nodes[i]["xy"] for i in anchors]
    P = list(anchors.values())
    n = len(T)
    mt, mp = [sum(v[k] for v in T) / n for k in (0, 1)], [sum(v[k] for v in P) / n for k in (0, 1)]
    den = sum((a[0] - mt[0]) ** 2 + (a[1] - mt[1]) ** 2 for a in T)
    if den < 1:
        raise TreeError("The anchors are the same node. Pick nodes that are far apart.")
    s = sum((a[0] - mt[0]) * (b[0] - mp[0]) + (a[1] - mt[1]) * (b[1] - mp[1]) for a, b in zip(T, P)) / den
    fit = Fit(s, mp[0] - s * mt[0], mp[1] - s * mt[1], 0.0)
    if s <= 0:
        raise TreeError("The anchors contradict each other: at least one node was misidentified. Look again or use `tree render`.")
    fit.error = max(math.dist(fit(a), b) for a, b in zip(T, P))
    limit = max(14.0, 60 * s)  # about half the gap between two neighbouring passives
    if fit.error > limit:
        raise TreeError(f"The anchors do not line up (off by {fit.error:.0f} px, limit {limit:.0f}). At least one node was "
                        "misidentified. Pick other nodes, or use `tree render`, which needs no screenshot.")
    return fit


def _font(size: int):
    from PIL import ImageFont

    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


class _Labels:
    """Places texts next to their node without covering other texts or marked nodes."""

    def __init__(self, draw, size: tuple[int, int]):
        self.d, self.size, self.taken = draw, size, []

    def reserve(self, x: float, y: float, r: float) -> None:
        self.taken.append((x - r, y - r, x + r, y + r))

    def put(self, x: float, y: float, r: float, text: str, color, font) -> None:
        l, t_, r_, b = self.d.textbbox((0, 0), text, font=font, stroke_width=3)
        w, h = r_ - l, b - t_
        spots = []
        for gap in (8, 34, 70, 115, 170):
            spots += [(x + r + gap, y - h / 2), (x - r - gap - w, y - h / 2), (x - w / 2, y - r - gap - h), (x - w / 2, y + r + gap),
                      (x + r + gap, y - r - gap - h), (x + r + gap, y + r + gap), (x - r - gap - w, y - r - gap - h), (x - r - gap - w, y + r + gap)]
        box = None
        for sx, sy in spots:
            cand = (sx, sy, sx + w, sy + h)
            inside = cand[0] >= 4 and cand[1] >= 4 and cand[2] <= self.size[0] - 4 and cand[3] <= self.size[1] - 4
            if inside and all(cand[2] < o[0] or cand[0] > o[2] or cand[3] < o[1] or cand[1] > o[3] for o in self.taken):
                box = cand
                break
        if box is None:
            sx, sy = min(max(spots[0][0], 4), self.size[0] - w - 4), min(max(spots[0][1], 4), self.size[1] - h - 4)
            box = (sx, sy, sx + w, sy + h)
        cx, cy = min(max(x, box[0]), box[2]), min(max(y, box[1]), box[3])
        if math.dist((x, y), (cx, cy)) > r + 20:
            self.d.line([(x, y), (cx, cy)], fill=color, width=2)
        self.d.text((box[0] - l, box[1] - t_), text, fill=color, font=font, stroke_width=3, stroke_fill=(0, 0, 0))
        self.taken.append(box)


def _caption(s: dict, n: int, names: dict[int, str]) -> str:
    return f"{n} {names.get(s['id'], s['name'])}"


def _step_color(s: dict, n: int, points: int | None):
    if points is not None and n > points:
        return COLORS["later"]
    return COLORS["set"] if s["points"].startswith("weapon") else COLORS["now"]


def _save(im, out: str | None, prefix: str) -> Path:
    from datetime import datetime

    p = Path(out) if out else DRAWINGS_DIR / f"{prefix}_{datetime.now():%Y%m%d_%H%M%S}.png"
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p)
    return p.resolve()


def draw_on_screenshot(t: Tree, a: Allocation, steps: list[dict], shot: str, anchors: dict[int, tuple[float, float]],
                       points: int | None = None, names: dict[int, str] | None = None, out: str | None = None) -> tuple[Path, str]:
    from PIL import Image, ImageDraw

    fit, names = fit_anchors(t, anchors), names or {}
    im = Image.open(shot).convert("RGB")
    d, (W, H) = ImageDraw.Draw(im), im.size
    font = _font(max(18, W // 62))
    r = max(14, 62 * fit.scale)
    lab = _Labels(d, (W, H))
    on = lambda p: 0 <= p[0] < W and 0 <= p[1] < H  # noqa: E731
    for i in a.all:
        p = fit(t.nodes[i]["xy"]) if t.nodes[i]["xy"] else (-1, -1)
        if on(p):
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=COLORS["owned"], width=3)
    pos = {s["id"]: fit(t.nodes[s["id"]]["xy"]) for s in steps}
    for p in pos.values():
        lab.reserve(*p, r)
    hidden = []
    for n, s in enumerate(steps, 1):
        p, col = pos[s["id"]], _step_color(s, n, points)
        if not on(p):
            way = [w for w, c in (("down", p[1] >= H), ("up", p[1] < 0), ("right", p[0] >= W), ("left", p[0] < 0)) if c]
            hidden.append(f"{n} ({' and '.join(way)})")
            continue
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=col, width=6)
        lab.put(*p, r, _caption(s, n, names), col, font)
    note = f"Fit error {fit.error:.1f} px with {len(anchors)} anchors."
    if hidden:
        note += f" Outside the screenshot, tell the player which way to scroll: {', '.join(hidden)}."
    return _save(im, out, "tree"), note


def render_map(t: Tree, a: Allocation, steps: list[dict], points: int | None = None, names: dict[int, str] | None = None,
               out: str | None = None, width: int = 1500) -> Path:
    from PIL import Image, ImageDraw

    names = names or {}
    in_asc = bool(steps) and steps[0]["points"] == "ascendancy"
    owned = a.ascendancy if in_asc else a.all - a.ascendancy
    owned = {i for i in owned if t.nodes[i]["xy"]}
    path = [t.nodes[s["id"]]["xy"] for s in steps]
    # frame: the whole path plus the owned nodes closest to it, so the player recognises the spot
    near = sorted(owned, key=lambda i: min(math.dist(t.nodes[i]["xy"], p) for p in path))[:10] if path else list(owned)
    pts = path + [t.nodes[i]["xy"] for i in near]
    if not pts:
        raise TreeError("There is nothing to draw yet.")
    pad = 260
    x0, x1 = min(p[0] for p in pts) - pad, max(p[0] for p in pts) + pad
    y0, y1 = min(p[1] for p in pts) - pad, max(p[1] for p in pts) + pad
    want = (x1 - x0) * 0.6
    if y1 - y0 < want:
        mid = (y0 + y1) / 2
        y0, y1 = mid - want / 2, mid + want / 2
    s = min(width / (x1 - x0), 1500 / (y1 - y0))
    W, H = int((x1 - x0) * s), int((y1 - y0) * s)
    to = lambda p: ((p[0] - x0) * s, (p[1] - y0) * s)  # noqa: E731
    im = Image.new("RGB", (W, H), COLORS["bg"])
    d = ImageDraw.Draw(im)
    size = {"small": 24, "attribute": 24, "jewel": 34, "notable": 40, "keystone": 54}
    asc_name = t.ascendancy if in_asc else None
    shown = {i for i, n in t.nodes.items() if n["xy"] and not n["skip"] and n["ascendancy"] == asc_name
             and (not n["locked"] or i in owned) and x0 <= n["xy"][0] <= x1 and y0 <= n["xy"][1] <= y1}
    ids = {x["id"] for x in steps}
    later = {x["id"] for x in steps[points:]} if points is not None else set()
    for i in shown:
        for j in t.links[i]:
            if (j < i and j in shown) or not t.nodes[j]["xy"] or t.nodes[j]["skip"] or (t.nodes[j]["classes"] and j not in owned):
                continue
            pair, col, w = {i, j}, COLORS["edge"], 2
            if pair <= owned:
                col, w = COLORS["owned"], 4
            elif pair <= owned | ids:
                col, w = COLORS["later"] if pair & later else COLORS["now"], 4
            d.line([to(t.nodes[i]["xy"]), to(t.nodes[j]["xy"])], fill=col, width=w)
    lab = _Labels(d, (W, H))
    for i in shown & owned:
        lab.reserve(*to(t.nodes[i]["xy"]), max(5, size[t.nodes[i]["kind"]] * s))
    for i in shown:
        n = t.nodes[i]
        p, r = to(n["xy"]), max(5, size[n["kind"]] * s)
        fill = COLORS["owned"] if i in owned else COLORS["bg"]
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill, outline=COLORS["owned"] if i in owned else COLORS["idle"], width=2)
        if i in ids or n["kind"] in ("notable", "keystone"):
            lab.reserve(*p, r)
    font, small = _font(max(20, W // 58)), _font(max(13, W // 100))
    for n, st in enumerate(steps, 1):
        node = t.nodes[st["id"]]
        p, r, col = to(node["xy"]), max(12, size[node["kind"]] * s + 5), _step_color(st, n, points)
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=col, width=6)
        lab.put(*p, r, _caption(st, n, names), col, font)
    for i in shown - ids:  # landmarks: names of nearby big passives, in grey
        n = t.nodes[i]
        if n["kind"] in ("notable", "keystone") or n["classes"]:
            text = f"{t.cls} start" if n["classes"] else names.get(i, t.name(i))
            lab.put(*to(n["xy"]), max(5, size[n["kind"]] * s), text, COLORS["owned"] if i in owned else COLORS["idle"], small)
    return _save(im, out, "map")
