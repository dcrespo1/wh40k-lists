#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["weasyprint>=62"]
# ///
"""Render a phase cheat sheet + unit reference cards from JSON to HTML (and PDF).

Usage: uv run build_cards.py army.json out_basename [--no-pdf] [--attached]
Writes out_basename.html and out_basename.pdf. Styling comes from
assets/card-template.html. See references/output-formats.md for the JSON shape.
--attached replaces the one-card-per-datasheet section with one card per unit
as fielded (leader + support + bodyguard), built from "battle_units".
"""
import copy, json, sys, os, html, re
E = lambda x: html.escape(str(x))
PASSIVE_TAGS = {"ALWAYS"}
HERE = os.path.dirname(os.path.abspath(__file__))
STAT_HEAD = ["Model", "M", "T", "Sv", "Inv", "W", "Ld", "OC", "Other"]
WEAPON_HEAD = ["Weapon", "Rng", "A", "BS/WS", "S", "AP", "D", "Keywords", "Good vs"]

def main():
    src, base = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
    d = json.load(open(src))
    todos = [k for k, v in d.items() if not k.startswith("_") and "TODO" in json.dumps(v)]
    if todos:
        sys.exit(f"Unfilled TODO fields in: {', '.join(todos)}. Fill them before rendering.")
    units = d.get("units", [])
    flat = [u["name"] for u in units if "models" not in u]
    if flat:
        sys.exit(f"Units need a \"models\" list (see references/output-formats.md): {', '.join(flat)}")
    tpl = open(os.path.join(HERE, "..", "assets", "card-template.html")).read()
    css = tpl.split("<style>")[1].split("</style>")[0]
    out = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{E(d['title'])}</title><style>{css}</style></head><body>"]

    def lead(text, sep, limit=45):
        # Bold the label in "Name: effect" or "Unit — effect", so a rule can be found at a glance.
        head, found, rest = str(text).partition(sep)
        if found and len(head) <= limit and "." not in head:
            return f"<strong>{E(head)}</strong>{E(found + rest)}"
        return E(text)

    def listsec(sections, cls=""):
        h = ""
        for sec in sections:
            items = sec.get("items", [])
            if items:
                h += f"<h3 class='{cls}'>{E(sec['name'])}</h3><ul>" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>"
        return h

    # 1. Game sequence card (order of operations)
    if d.get("sequence"):
        out.append(f"<div class='card seq'><div class='head'><h2>Game sequence</h2><span>{E(d.get('edition',''))}</span></div>")
        out.append(listsec(d["sequence"]))
        if d.get("sequence_note"):
            out.append(f"<div class='foot'>{E(d['sequence_note'])}</div>")
        out.append("</div>")

    # 2. Game plan card (deployment + scoring tips)
    if d.get("plan"):
        pl = d["plan"]
        out.append(f"<div class='card plan'><div class='head'><h2>Game plan</h2><span>{E(pl.get('disposition',''))}</span></div>")
        if pl.get("summary"):
            out.append(f"<p class='role'>{E(pl['summary'])}</p>")
        if pl.get("choice"):
            out.append(listsec([{"name": "Which disposition?", "items": pl["choice"]}]))
        out.append(listsec(pl.get("sections", [])))
        if pl.get("note"):
            out.append(f"<div class='watch'>{E(pl['note'])}</div>")
        out.append("</div>")

    # 2b. Matchups card: what both players play vs each opponent disposition
    if d.get("plan", {}).get("matchups"):
        mu = d["plan"]["matchups"]
        out.append("<div class='card plan'><div class='head'><h2>Matchups</h2><span>Your mission vs theirs</span></div>")
        for grp in mu:
            if len(mu) > 1:
                out.append(f"<h3>If you pick {E(grp['yours'])}</h3>")
            t = "<tr><th class='l'>Opponent picks</th><th class='l'>You play</th><th class='l'>They play</th><th class='l'>Watch for</th></tr>"
            for r in grp["rows"]:
                t += (f"<tr><td class='l'>{E(r['opponent'])}</td><td class='l'>{E(r['you_play'])}</td>"
                      f"<td class='l'>{E(r['they_play'])}</td><td class='l sm'>{E(r['tip'])}</td></tr>")
            out.append(f"<table>{t}</table>")
        out.append("<div class='foot'>Each player plays the mission from their own disposition's row. Mission names from the 11th Edition disposition matrix; scoring is on the mission card.</div></div>")

    # 3. Cheat sheet, with reminders boxed at the top
    if d.get("phases") or d.get("reminders"):
        out.append(f"<div class='cheat'><h1>{E(d['title'])} — Turn Cheat Sheet</h1>")
        if d.get("subtitle"):
            out.append(f"<p class='role'>{E(d['subtitle'])}</p>")
        if d.get("reminders"):
            out.append("<div class='remind'><h2>Don't forget</h2>")
            rems = []
            for r in d["reminders"]:
                rems.append(f"<tr><td>{E(r['when'])}</td><td>" + " · ".join(E(i) for i in r["items"]) + "</td></tr>")
            out.append(f"<table>{''.join(rems)}</table></div>")
        out.append("<div class='phases'>")
        for sec in d.get("phases", []):
            if sec.get("items"):
                out.append(f"<div class='phase'><h3>{E(sec['name'])}</h3><ul>" + "".join(f"<li>{lead(i, ' — ')}</li>" for i in sec["items"]) + "</ul></div>")
        out.append("</div>")
        out.append("</div>")

    def table(head, rows, first_sm, marks=(), kind="", show_head=True):
        # Columns from first_sm on are small left-aligned text; marks are (row, col) cells to highlight.
        t = "<tr>" + "".join(f"<th class='l'>{c}</th>" if i == 0 or i >= first_sm else f"<th>{c}</th>" for i, c in enumerate(head)) + "</tr>" if show_head else ""
        for ri, r in enumerate(rows):
            r = list(r) + [""] * (len(head) - len(r))
            cells = ""
            for i, x in enumerate(r[:len(head)]):
                cls = " ".join(c for c in ("l" if i == 0 or i >= first_sm else "", "sm" if i >= first_sm else "", "chg" if (ri, i) in marks else "") if c)
                cells += f"<td class='{cls}'>{E(x)}</td>" if cls else f"<td>{E(x)}</td>"
            t += f"<tr>{cells}</tr>"
        return f"<table class='{kind}'>{t}</table>" if kind else f"<table>{t}</table>"

    def rule_list(rules):
        return "<ul class='abil'>" + "".join(f"<li><span class='tag{' passive' if t in PASSIVE_TAGS else ''}'>{E(t)}</span>{lead(x, ': ')}</li>" for t, x in rules) + "</ul>"

    def model_block(e, marks={}, weapon_head=True):
        # One model type: its stat line(s), its weapons, then its own rules.
        h = table(STAT_HEAD, e["stats"], 8, marks.get("stats", ()), "st")
        if e.get("weapons"):
            h += table(WEAPON_HEAD, e["weapons"], 7, marks.get("weapons", ()), "wp", weapon_head)
        if e.get("rules"):
            h += "<h4>Model rules</h4>" + rule_list(e["rules"])
        return f"<div class='model'>{h}</div>"

    def model_blocks(entries):
        # Columns line up across a card, so only the first weapon table needs a header.
        h, armed = "", False
        for e, marks in entries:
            h += model_block(e, marks, not armed)
            armed = armed or bool(e.get("weapons"))
        return h

    def unit_rules(rules):
        return "<h3>Unit rules</h3>" + rule_list(rules) if rules else ""

    def card(name, pts, role, tables, ab, watch, flag, footer, changes=""):
        w = f"<div class='watch'><strong>Don't forget:</strong> {E(watch)}</div>" if watch else ""
        f = f"<div class='flag'><strong>Check:</strong> {E(flag)}</div>" if flag else ""
        return (f"<div class='card'><div class='head'><h2>{E(name)}</h2><span>{E(pts)}</span></div>"
                f"<p class='role'>{E(role)}</p>{changes}{tables}{ab}{w}{f}<div class='foot'>{E(footer)}</div></div>")

    def battle_card(b, by_name):
        """One card for a unit as fielded: every attached datasheet, with changes applied and highlighted."""
        where = f"battle_units '{b['name']}'"
        missing = [m for m in b["members"] if m not in by_name]
        if missing:
            sys.exit(f"{where}: members not in units: {', '.join(missing)}")
        ms = [by_name[m] for m in b["members"]]
        blocks = []  # (owning datasheet, model entry, highlighted cells)
        for m in ms:
            for e in copy.deepcopy(m["models"]):
                for key in ("stats", "weapons"):
                    e[key] = [list(r) + [""] * (9 - len(r)) for r in e.get(key, [])]
                blocks.append((m["name"], e, {"stats": set(), "weapons": set()}))
        lines = []
        for c in b.get("changes", []):
            key = "stats" if c["column"] in STAT_HEAD else "weapons"
            head = STAT_HEAD if key == "stats" else WEAPON_HEAD
            if c["column"] not in head[1:]:
                sys.exit(f"{where}: unknown column '{c['column']}'")
            # A weapon row can repeat across a datasheet's model types; the change applies to all of them.
            hits = [(owner, e, mk, i) for owner, e, mk in blocks for i, r in enumerate(e[key])
                    if c["row"] in (r[0], re.sub(r" ×\d+$", "", r[0])) and c.get("member", owner) == owner]
            if not hits or len({h[0] for h in hits}) > 1:
                sys.exit(f"{where}: row '{c['row']}' matched {len(hits)} rows; need rows from exactly 1 datasheet (use \"member\" if two share it)")
            col = head.index(c["column"])
            old = c.get("from", hits[0][1][key][hits[0][3]][col])
            for _, e, mk, i in hits:
                e[key][i][col] = c["to"]
                mk[key].add((i, col))
            label = "" if c["column"] == "Other" else c["column"] + " "
            before, after = [re.split(r"[,;] ", x) if x else [] for x in (old, c["to"])]
            if len(after) > 1 and set(before) < set(after):  # keyword-style list: say only what was added
                diff = "+ " + ", ".join(x for x in after if x not in before)
            else:
                diff = f"{old} → {c['to']}" if old else "+ " + c["to"]
            lines.append(f"{c['row']}: {label}{diff} ({c['why']})")
        box = ""
        if lines or b.get("notes"):
            box = "<div class='changes'><strong>Changed by this attachment:</strong><ul>" + "".join(f"<li>{E(x)}</li>" for x in lines + b.get("notes", [])) + "</ul></div>"
        tables = model_blocks([(e, mk) for _, e, mk in blocks])
        ab = unit_rules([a for m in ms for a in m.get("abilities", [])])
        solo = lambda k: b.get(k, ms[0].get(k, "") if len(ms) == 1 else "")
        footer = b.get("footer") or " · ".join(dict.fromkeys(x for m in ms for x in m.get("footer", "").split(" · ") if x))
        return card(b["name"], solo("pts"), solo("role"), tables, ab, solo("watch"), solo("flag"), footer, box)

    if "--attached" in sys.argv:
        if not isinstance(d.get("battle_units"), list):
            sys.exit("--attached needs a battle_units list in the JSON. See references/output-formats.md.")
        by_name = {u["name"]: u for u in units}
        left_out = set(by_name) - {m for b in d["battle_units"] for m in b["members"]}
        if left_out:
            sys.exit(f"battle_units leaves out: {', '.join(sorted(left_out))}")
        out += [battle_card(b, by_name) for b in d["battle_units"]]
    else:
        for u in units:
            tables = model_blocks([(e, {}) for e in u["models"]])
            out.append(card(u["name"], u.get("pts", ""), u.get("role", ""), tables, unit_rules(u.get("abilities", [])), u.get("watch"), u.get("flag"), u.get("footer", "")))
    out.append("</body></html>")
    open(base + ".html", "w").write("".join(out))
    print(base + ".html")

    if "--no-pdf" not in sys.argv:
        try:
            import weasyprint
        except (ImportError, OSError) as e:
            # macOS: Python often can't find Homebrew's pango/glib libraries. Re-run
            # once with Homebrew's lib folder on the library path before giving up.
            if sys.platform == "darwin" and not os.environ.get("_WH40K_REEXEC"):
                for lib in ("/opt/homebrew/lib", "/usr/local/lib"):
                    if os.path.exists(os.path.join(lib, "libgobject-2.0.0.dylib")) or \
                       os.path.exists(os.path.join(lib, "libgobject-2.0.dylib")):
                        env = dict(os.environ, _WH40K_REEXEC="1")
                        env["DYLD_FALLBACK_LIBRARY_PATH"] = ":".join(
                            x for x in (lib, env.get("DYLD_FALLBACK_LIBRARY_PATH")) if x)
                        os.execve(sys.executable, [sys.executable] + sys.argv, env)
            kind = "isn't installed" if isinstance(e, ImportError) else "can't load its system libraries"
            print(f"PDF skipped: WeasyPrint {kind}. HTML written; it prints fine from a browser.\n"
                  "Fix: run this script with `uv run` (installs WeasyPrint), and install pango\n"
                  "(macOS: brew install pango; Debian/Ubuntu: apt install libpango-1.0-0).\n"
                  "In the wh40k-lists repo, ./setup does all of this.",
                  file=sys.stderr)
            return
        weasyprint.HTML(base + ".html").write_pdf(base + ".pdf")
        print(base + ".pdf")

if __name__ == "__main__":
    main()
