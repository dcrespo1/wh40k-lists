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

def wound_needed(s, t):
    """D6 result needed to wound: the Strength vs Toughness comparison."""
    if s >= 2 * t: return 2
    if s > t: return 3
    if s == t: return 4
    if 2 * s <= t: return 6
    return 5


def plain_int(v):
    """'8' or '8▲' -> 8; 'D6', 'User', '' -> None (not a fixed number)."""
    v = str(v).strip().rstrip("▲▼").strip()
    return int(v) if v.isdigit() else None


def weapon_label(name):
    """'Bolt Rifle - Focused Fire ×10' / 'Bolt Pistol (Librarian)' -> base name."""
    name = re.sub(r"\s*×\d+.*$", "", name)
    return re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()


def notes_block(items):
    if not items:
        return ""
    return "<h3>This army</h3><ul>" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>"


T_COLS = range(3, 13)   # T3 (light infantry) to T12 (big tanks and monsters)


def wound_card(units, notes):
    by_s, odd = {}, set()
    for u in units:
        for w in u.get("weapons", []):
            s = plain_int(w[4]) if len(w) > 4 else None
            if s is None:
                if len(w) > 4 and str(w[4]).strip() not in ("", "—", "-"):
                    odd.add(f"{weapon_label(w[0])} (S{w[4]})")
                continue
            names = by_s.setdefault(s, [])
            if weapon_label(w[0]) not in names:
                names.append(weapon_label(w[0]))
    h = ["<div class='card dice'><div class='head'><h2>Wound rolls</h2><span>Strength vs Toughness</span></div>",
         "<p class='role'>Roll a D6 for each hit. Compare the attack's Strength (S) with the "
         "target's Toughness (T) to see what you need:</p>",
         "<table class='rule'><tr><th class='l'>Strength vs Toughness</th><th>Need</th></tr>"]
    for text, n in [("S is at least DOUBLE the T", 2), ("S is HIGHER than T", 3), ("S EQUALS T", 4),
                    ("S is LOWER than T", 5), ("S is HALF the T or less", 6)]:
        h.append(f"<tr><td class='l'>{text}</td><td class='w{n}'>{n}+</td></tr>")
    h.append("</table>")
    if by_s:
        h.append("<h3>Your weapons vs each Toughness</h3><table class='grid'><tr><th class='l'>Your weapons</th>"
                 + "".join(f"<th>T{t}</th>" for t in T_COLS) + "</tr>")
        for s in sorted(by_s):
            names = by_s[s]
            shown = ", ".join(names[:4]) + (f" +{len(names) - 4} more" if len(names) > 4 else "")
            h.append(f"<tr><td class='l sm'><strong>S{s}</strong> {E(shown)}</td>"
                     + "".join(f"<td class='w{wound_needed(s, t)}'>{wound_needed(s, t)}+</td>" for t in T_COLS)
                     + "</tr>")
        h.append("</table>")
    if odd:
        h.append(f"<p class='sm'>Strength not a fixed number (work it out at the table): {E(', '.join(sorted(odd)))}</p>")
    h.append(notes_block(notes))
    h.append("<div class='watch'>An unmodified 6 always wounds and an unmodified 1 always fails, whatever the "
             "numbers say. Rough guide to Toughness: T3–4 most infantry · T5–6 heavy infantry, bikes · "
             "T7–10 vehicles and monsters · T11+ the biggest tanks and monsters.</div>")
    h.append("<div class='foot'>Strengths are as printed on your cards; rules that add Strength or modify the "
             "wound roll aren't applied in the grid.</div></div>")
    return "".join(h)


AP_COLS = [0, -1, -2, -3, -4]


def save_card(units, notes):
    yours = {}
    for u in units:
        for r in u.get("stats", []):
            sv = plain_int(str(r[3]).rstrip("+")) if len(r) > 3 else None
            if sv:
                who = yours.setdefault(sv, [])
                name = re.sub(r"^\d+×\s*", "", r[0])   # "5× Hellblaster Squad" -> "Hellblaster Squad"
                if name not in who:
                    who.append(name)
    h = ["<div class='card dice'><div class='head'><h2>Saving throws</h2><span>Armour, AP and invulnerable saves</span></div>",
         "<p class='role'>Each successful wound gets a save before it does damage. "
         "The player being attacked rolls.</p><ol>",
         "<li><strong>Allocate.</strong> The defender picks which model in the unit takes the attack. "
         "If a model in the unit has already lost wounds, it must take it.</li>",
         "<li><strong>Pick one save.</strong> Armour (Sv) or invulnerable, whichever is better after AP. Never both.</li>",
         "<li><strong>Roll a D6.</strong> Need the save value or higher. A lower Sv number is better. "
         "An unmodified 1 always fails.</li>",
         "<li><strong>AP makes armour worse.</strong> AP −2 turns a 3+ save into a 5+. If that pushes it past 6+, "
         "there's no armour save. AP never affects an invulnerable save.</li>",
         "<li><strong>Failed?</strong> The model loses wounds equal to the weapon's Damage (D). "
         "Damage left over when it dies is lost; it doesn't carry to the next model.</li>",
         "<li><strong>Feel No Pain</strong> (if the model has it): roll for each wound lost; on its value or higher, ignore it.</li>",
         "</ol><h3>Armour save after AP</h3><table class='grid'><tr><th class='l'>Save</th>"
         + "".join(f"<th>AP {str(ap).replace('-', '−')}</th>" for ap in AP_COLS) + "</tr>"]
    for sv in range(2, 7):
        tag = f" <span class='sm'>← {E(', '.join(yours[sv][:3]))}{' …' if len(yours[sv]) > 3 else ''}</span>" if sv in yours else ""
        cells = ""
        for ap in AP_COLS:
            need = sv - ap
            cells += f"<td class='w{need}'>{need}+</td>" if need <= 6 else "<td class='w7'>none</td>"
        h.append(f"<tr><td class='l'><strong>{sv}+</strong>{tag}</td>{cells}</tr>")
    h.append("</table>")
    h.append(notes_block(notes))
    h.append("<div class='watch'><strong>Cover isn't a save in 11th Edition:</strong> attacks against a unit in "
             "cover get −1 BS (worse to hit). <strong>Mortal wounds</strong> skip saves entirely, invulnerable "
             "included; Feel No Pain still works.</div>")
    h.append("<div class='foot'>Allocation and damage steps follow the 10th Edition core rules; if the 11th "
             "Edition Core Rules or a sheet says otherwise, they win.</div></div>")
    return "".join(h)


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

    # 2c/2d. Wound roll and saving throw cards (references/dice-rolls.md),
    # built from the numbers already on the unit cards.
    if d.get("units"):
        notes = d.get("dice_notes", {})
        out.append(wound_card(d["units"], notes.get("wound", [])))
        out.append(save_card(d["units"], notes.get("save", [])))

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
