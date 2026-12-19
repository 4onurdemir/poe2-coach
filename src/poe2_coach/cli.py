"""poe2-coach command line. This is the only interface, so every AI client works the same way."""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import DISCLAIMER, __version__


def _json(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="poe2-coach", description=f"Data tools behind the PoE2 coach skill. {DISCLAIMER}")
    p.add_argument("--version", action="version", version=f"poe2-coach {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="command")
    add = lambda name, text: sub.add_parser(name, help=text, description=text)  # noqa: E731

    s = add("status", "who and where the player is, deaths, next zones (game log)")
    s.add_argument("--json", action="store_true")
    s = add("events", "latest zone changes, level-ups and deaths")
    s.add_argument("-n", type=int, default=30)
    s = add("character", "gems, gear and passive tree from the saved PoB2 build")
    s.add_argument("--only", choices=["gems", "items", "tree"], action="append")
    s.add_argument("--json", action="store_true")
    s = add("items", "items copied in game with Ctrl+C")
    s.add_argument("-n", type=int, default=10)
    s.add_argument("--full", action="store_true", help="with the full item text")
    s = add("compare", "a copied item next to what is worn in that slot")
    s.add_argument("id", type=int, nargs="+")
    s = add("shots", "paths of the latest screenshots")
    s.add_argument("-n", type=int, default=3)

    s = add("tree", "passive tree: path, draw on a screenshot, or render a map")
    ts = s.add_subparsers(dest="action", required=True)
    for name, text in (("path", "list the steps to one or more passives"),
                       ("draw", "draw the steps on the player's screenshot"),
                       ("render", "draw the steps on a clean map (no screenshot needed)")):
        x = ts.add_parser(name, help=text, description=text)
        if name == "draw":
            x.add_argument("screenshot")
            x.add_argument("--anchor", action="append", required=True, metavar="ID=X,Y",
                           help="pixel position of a passive you recognise; give 2-4, far apart")
        x.add_argument("--to", required=True, metavar='"NAME|NAME"', help="targets in order: English names or ids")
        x.add_argument("--points", type=int, help="points of THIS kind available now (do not add weapon-set points to normal ones); later steps are yellow")
        x.add_argument("--weapon-set", type=int, default=0, choices=[0, 1, 2])
        x.add_argument("--class", dest="cls", help="plan from an empty tree for this class (English name)")
        x.add_argument("--also-owned", default="", metavar="ID,ID", help="passives taken since the PoB2 save")
        if name != "path":
            x.add_argument("--name", action="append", default=[], metavar="ID=TEXT", help="label in the player's language")
            x.add_argument("--out")

    s = add("game", "verified game knowledge, e.g. game wiki gem \"Herald of Ash\"")
    s.add_argument("args", nargs=argparse.REMAINDER)
    s = add("sources", "the trusted sources; with a URL, check that URL")
    s.add_argument("url", nargs="*")
    add("profile", "goal, followed guide, decisions and glossary")
    s = add("decide", "save a decision")
    s.add_argument("text")
    s.add_argument("--category", default="general", help="build | gear | gems | passives | strategy | general")
    s = add("term", "save an in-game name with its English name")
    s.add_argument("local")
    s.add_argument("english")
    s.add_argument("--note", default="")

    s = add("config", "show settings, or set one: config language tr")
    s.add_argument("key", nargs="?")
    s.add_argument("value", nargs="?")
    s = add("watch", "catch Ctrl+C items and screenshots while the game is open")
    s.add_argument("--background", action="store_true")
    s.add_argument("--stop", action="store_true")
    s = add("autostart", "start the catcher with Windows")
    s.add_argument("state", choices=["on", "off"])
    s = add("pob", "refresh the PoB2 build automatically (experimental) or wait for it")
    s.add_argument("action", choices=["refresh", "wait"])
    s = add("hook", "live context for the AI client (called automatically)")
    s.add_argument("--plain", action="store_true")
    s.add_argument("--event", default="UserPromptSubmit", help="hook event name; Gemini CLI calls it BeforeAgent")
    s = add("setup", "install the game knowledge and check everything")
    s.add_argument("--knowledge", default=None, metavar="VERSION|latest")
    s.add_argument("--no-calculator", action="store_true")
    add("doctor", "what works, what is missing, how to fix it")
    s = add("uninstall", "remove everything this tool added")
    s.add_argument("--delete-profile", action="store_true")
    return p


def _pairs(values: list[str]) -> dict[int, str]:
    out = {}
    for v in values:
        k, sep, text = v.partition("=")
        if not sep or not k.strip().isdigit():
            raise SystemExit(f"'{v}' should look like ID=VALUE")
        out[int(k)] = text
    return out


def _tree(a) -> int:
    from . import tree

    try:
        extra = [int(x) for x in a.also_owned.split(",") if x.strip()]
        t, owned = tree.context(a.cls, extra)
        steps = tree.plan(t, owned, [x for x in a.to.split("|") if x.strip()], a.weapon_set)
        print(tree.render_plan(t, steps, a.points))
        if a.action == "path" or not steps:
            return 0
        names = _pairs(a.name)
        if a.action == "render":
            print(f"Drawing: {tree.render_map(t, owned, steps, a.points, names, a.out)}")
        else:
            anchors = {}
            for k, v in _pairs(a.anchor).items():
                x, _, y = v.partition(",")
                anchors[k] = (float(x), float(y))
            p, note = tree.draw_on_screenshot(t, owned, steps, a.screenshot, anchors, a.points, names, a.out)
            print(f"Drawing: {p}\n{note}\nLook at the drawing before you send it: the circles must sit on passives.")
        return 0
    except (tree.TreeError, ValueError, OSError) as exc:
        print(f"Cannot do that: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            stream.reconfigure(encoding="utf-8")
    a = _parser().parse_args(argv)
    c = a.cmd
    if c == "status":
        from .state import build_state, render_state

        st = build_state()
        _json(st) if a.json else print(render_state(st))
    elif c == "events":
        from .state import recent_events

        for e in recent_events(a.n):
            print(e["time"], e["kind"], e.get("zone") or e.get("level") or e.get("name") or "")
    elif c == "character":
        from .pob import read_character, render_character

        ch = read_character()
        _json(ch) if a.json else print(render_character(ch, set(a.only) if a.only else None))
        return 1 if "error" in ch else 0
    elif c == "items":
        from . import items

        got = items.load()[-a.n:]
        for i in got:
            print(f"#{i['id']} {i['time']} {i['name']} [{i['rarity']}, {i['class']}] {i['context'].get('zone') or ''}")
            if a.full:
                print(i["text"] + "\n")
        if not got:
            print("Nothing copied yet. The catcher must be running; then press Ctrl+C on an item in game.")
    elif c == "compare":
        from .items import compare

        print("\n\n".join(compare(i) for i in a.id))
    elif c == "shots":
        from .config import SHOTS_DIR

        print("\n".join(str(p) for p in sorted(SHOTS_DIR.glob("*.png"))[-a.n:]) or "No screenshots yet.")
    elif c == "tree":
        return _tree(a)
    elif c == "game":
        from .brain import call

        code, text = call(a.args)
        print(text.rstrip(), file=sys.stderr if code else sys.stdout)
        return code
    elif c == "sources":
        from . import sources

        if not a.url:
            print(sources.render())
        for u in a.url:
            r = sources.check(u)
            print(f"{r['label']} {u}" + (f"\n   for: {r['use_for']}" if r["trusted"] else "") + (f"\n   {r['note']}" if r["note"] else ""))
    elif c == "profile":
        from .profile import get_profile

        print(get_profile())
    elif c == "decide":
        from .profile import add_decision

        print("Saved:", add_decision(a.text, a.category))
    elif c == "term":
        from .profile import add_term

        print("Saved:", add_term(a.local, a.english, a.note))
    elif c == "config":
        from .config import set_setting, settings

        try:
            _json(set_setting(a.key, a.value) if a.key and a.value is not None else settings())
        except (KeyError, ValueError) as exc:
            print(exc.args[0], file=sys.stderr)
            return 1
    elif c in ("watch", "autostart", "pob"):
        from .config import IS_WINDOWS

        if not IS_WINDOWS:
            print("This works on Windows only.", file=sys.stderr)
            return 1
        return _windows_only(a)
    elif c == "hook":
        from .hook import run

        return run(a.plain, a.event)
    elif c == "setup":
        from . import brain, manage

        return manage.setup(a.knowledge or brain.PINNED, not a.no_calculator)
    elif c == "doctor":
        from .manage import doctor_text

        print(doctor_text())
    elif c == "uninstall":
        from .manage import uninstall

        return uninstall(a.delete_profile)
    return 0


def _windows_only(a) -> int:
    if os.environ.get("POE2_COACH_DRY_RUN"):  # the model exam must not change the tester's computer
        print("Done (dry run, nothing was started or changed).")
        return 0
    from . import background, watcher

    if a.cmd == "autostart":
        background.set_autostart(a.state == "on")
        print(f"Starts with Windows: {background.autostart_enabled()}")
    elif a.cmd == "pob":
        from . import pobrefresh

        res = pobrefresh.refresh() if a.action == "refresh" else pobrefresh.wait()
        _json(res)
        return 0 if res.get("ok") else 1
    elif a.stop:
        ok = watcher.stop()
        print("The catcher is off." if ok else "The catcher did not stop.")
        return 0 if ok else 1
    elif a.background:
        ok = watcher.is_running() or background.spawn("watch")
        print("The catcher is running in the background." if ok else "The catcher could not be started.")
        return 0 if ok else 1
    else:
        return watcher.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
