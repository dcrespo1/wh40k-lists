#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["weasyprint>=62"]
# ///
"""Render a phase cheat sheet + unit reference cards from JSON to HTML (and PDF).

Usage: uv run build_cards.py army.json out_basename [--no-pdf]
Writes out_basename.html and out_basename.pdf. Styling comes from
assets/card-template.html. See references/output-formats.md for the JSON shape.
"""
import json, sys, os, html, re
E = lambda x: html.escape(str(x))
HERE = os.path.dirname(os.path.abspath(__file__))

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
    tpl = open(os.path.join(HERE, "..", "assets", "card-template.html")).read()
    css = tpl.split("<style>")[1].split("</style>")[0]
    out = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{E(d['title'])}</title><style>{css}</style></head><body>"]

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
            for r in d["reminders"]:
                out.append(f"<p><strong>{E(r['when'])}:</strong> " + " · ".join(E(i) for i in r["items"]) + "</p>")
            out.append("</div>")
        out.append(listsec(d.get("phases", [])))
        out.append("</div>")

    for u in d.get("units", []):
        st = "<tr><th class='l'>Model</th><th>M</th><th>T</th><th>Sv</th><th>Inv</th><th>W</th><th>Ld</th><th>OC</th><th class='l'>Other</th></tr>"
        for r in u["stats"]:
            r = list(r) + [""] * (9 - len(r))
            st += f"<tr><td class='l'>{E(r[0])}</td>" + "".join(f"<td>{E(x)}</td>" for x in r[1:8]) + f"<td class='l sm'>{E(r[8])}</td></tr>"
        wp = "<tr><th class='l'>Weapon</th><th>Rng</th><th>A</th><th>BS/WS</th><th>S</th><th>AP</th><th>D</th><th class='l'>Keywords</th><th class='l'>Good vs</th></tr>"
        for r in u["weapons"]:
            r = list(r) + [""] * (9 - len(r))
            wp += f"<tr><td class='l'>{E(r[0])}</td>" + "".join(f"<td>{E(x)}</td>" for x in r[1:7]) + f"<td class='l sm'>{E(r[7])}</td><td class='l sm'>{E(r[8])}</td></tr>"
        ab = "".join(f"<li><span class='tag'>{E(t)}</span>{E(x)}</li>" for t, x in u.get("abilities", []))
        watch = f"<div class='watch'><strong>Don't forget:</strong> {E(u['watch'])}</div>" if u.get("watch") else ""
        flag = f"<div class='flag'><strong>Check:</strong> {E(u['flag'])}</div>" if u.get("flag") else ""
        out.append(f"<div class='card'><div class='head'><h2>{E(u['name'])}</h2><span>{E(u.get('pts',''))}</span></div>"
                   f"<p class='role'>{E(u.get('role',''))}</p><table>{st}</table><table>{wp}</table>"
                   f"<ul class='abil'>{ab}</ul>{watch}{flag}<div class='foot'>{E(u.get('footer',''))}</div></div>")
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
