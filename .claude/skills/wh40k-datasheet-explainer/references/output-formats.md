# Output Formats

## 1. Plain-language summary (chat)

**Scale to army size.** For one to four units, write each unit in full (below).
For a larger army, the chat gets an army overview plus the short "what it's for"
line and one notable thing per unit; the full detail goes on the cards. A full
per-unit write-up of a 2000-point list is too long to use.

### Army overview (any list with more than one unit)
Open the overview with a **Reminders** section: a short checklist of things the
player must actively DO, grouped by when (e.g. "Start of your Command phase:
pick a doctrine; pick the Lion's two Primarch abilities"). Include only active
choices and triggers that are easy to miss: not passive always-on effects, and
not everything on the cheat sheet. Aim for 6 to 10 items in total. If the army has a resource or switching state
(points, tokens, army-wide modes), the reminders MUST show when it's earned,
spent and checked, including on the opponent's turn. Add a "Start of battle"
entry when the army begins in a particular state.

Then:
- What the army is trying to do, in two or three sentences.
- Army rule and Detachment rule(s) in plain language, explained once here.
- The top two or three game plan tips (see strategy-guide.md), with a pointer to
  the full Game plan card.
- If the export lists several dispositions: the recommended pick and why. Every
  list: one line pointing to the Matchups card (strategy-guide.md section 8).

### Per unit (full form)
```
## [Unit name] ([points])
**What it's for:** its battlefield job in one or two sentences.
**Stats in context:** what's notable in the stat line. Newcomer: explain each
stat. Veteran: only what's unusual.
**Weapons:** what each one is good against and why.
**Abilities:** each in plain English, with *when* it applies in bold.
**Watch out for:** one to three timing traps or common misplays.
```

## 2 and 3. Cards and cheat sheet: build from JSON

For PDFs, start from the scaffolded JSON (SKILL.md Step 1) and fill the TODO
fields; for pasted text, write the JSON yourself. Then render:

```bash
uv run <skill-dir>/scripts/build_cards.py 40k-output/<army-name>.json 40k-output/<army-name>-reference
```

This writes `.html` and `.pdf`. Order in the file: Game sequence card →
Game plan card → Matchups card → Wound rolls card → Saving throws card →
cheat sheet (with the Reminders box on top) → unit cards.
Use `--no-pdf` to skip the PDF.

```json
{
  "title": "Dark Angels",
  "subtitle": "Detachment(s) · points · disposition · Warlord: Belial",
  "edition": "11th Edition",
  "sequence": [
    {"name": "Pre-game", "items": ["1. Muster armies: choose Force Disposition (this list: Take and Hold)"]},
    {"name": "Each turn", "items": ["1. Start of turn step: ..."]}
  ],
  "sequence_note": "Steps from the core rules; follow your mission pack where noted.",
  "plan": {
    "disposition": "Take and Hold",
    "summary": "One line: how this list wins.",
    "sections": [
      {"name": "Deployment", "items": ["tip"]},
      {"name": "Scoring", "items": ["tip"]}
    ],
    "note": "Exact scoring depends on your mission card. Share it for tailored tips.",
    "choice": ["Only when the export lists several dispositions: recommended pick + why"],
    "matchups": [{"yours": "Take and Hold", "rows": [
      {"opponent": "Purge the Foe", "you_play": "Immovable Object",
       "they_play": "Unstoppable Force", "tip": "They want kills: screen Ezekiel, ..."}
    ]}]
  },
  "dice_notes": {"wound": ["Belial — +1 to wound vs CHARACTER units"],
                 "save": ["Belial — 4+ invulnerable save"]},
  "reminders": [
    {"when": "Start of your Command phase", "items": ["Pick a combat doctrine"]}
  ],
  "phases": [
    {"name": "Command phase", "items": ["Unit — effect (condition)"]}
  ],
  "units": [{
    "name": "Azrael + Inner Circle Companions",
    "pts": "330 pts",
    "role": "One line: what it's for.",
    "models": [{
      "stats": [["Azrael", "6\"", "5", "2+", "4+", "6", "6+", "1", "other e.g. FNP"]],
      "weapons": [["Lion's Wrath", "24\"", "2", "2+", "8", "-3", "2", "keywords", "Good vs"]],
      "rules": [["ONCE", "Rule that belongs to this model type"]]
    }],
    "abilities": [["MOVE", "Rule that covers the whole unit"]],
    "watch": "The one thing most likely to be forgotten.",
    "flag": "Optional: anything uncertain the user should check.",
    "footer": "Key keywords · Leader/transport notes"
  }]
}
```

Card rules:
- **Card order:** each unit lists its model types, each with its stat line,
  weapons and model rules, then the unit rules once at the end.
- **One `models` entry per model type**, using the sheet's Models or Options list
  (e.g. "Sister Superior", "Battle Sister ×9"), even when two types have the same
  loadout. A shared stat row ("Battle Sister x10") prints under each type.
- **When the sheet doesn't say who carries what,** don't guess: keep the stat rows
  together in one entry, keep the weapon counts, and say so in `flag`. The scaffold
  starts every multi-row datasheet this way. Split it only if the counts settle it
  (one Great Weapon, one Knight Master).
- **Weapon counts:** "×N" is N of that weapon across the entry. Leave it off when
  each model carries one.
- **Sorting rules:** go by the sheet's wording. "This model" goes in the model's
  `rules`; "this unit", "models in this unit" or "while leading" goes in the unit's
  `abilities`, even on a Character's own datasheet. Single-model units often have
  only model rules, and an empty list prints nothing.
- Stats and weapons exactly as on the sheet (use "—" for no invulnerable save).
- "Good vs": a short judgment from Strength, AP, Damage and keywords
  (e.g. "Hordes", "Elite infantry", "Vehicles & monsters", "Characters").
- Ability tags: BEFORE, START, CMD, MOVE, SHOOT, CHARGE, FIGHT, REACT,
  ALWAYS, ONCE. One line each, effect first, condition after.
- Army-wide rules (doctrines, Detachment rules) go on the cheat sheet, not on
  every card. Only mention them on a card where they interact with that unit.
- Use "flag" for anything you aren't sure of; it prints as a red box.
- Start a rule with its name and a colon ("Medicus: ..."). The text before the
  colon prints in bold, so keep it to the name, not a sentence.
- Merge identical duplicate units into one card ("×2 (A & B)").
- Don't start list items with "•" or "-": the renderer adds bullets. For a sub-step, start with "↳ ".

## Attached view (`--attached`)

Use it when the player wants each unit as it's fielded, to see what a Leader,
Support model or Enhancement changes. It replaces the unit cards with one card
per entry in `battle_units`; the rest of the pack stays the same. Write it to
its own file:

```bash
uv run <skill-dir>/scripts/build_cards.py 40k-output/<army-name>.json 40k-output/<army-name>-attached-reference --attached
```

```json
"battle_units": [{
  "name": "Celestian Insidiants A + Hospitaller",
  "pts": "190 pts",
  "role": "One line: what this combination is for.",
  "members": ["Hospitaller", "Celestian Insidiants ×3"],
  "changes": [{"row": "Insidiant ×9", "column": "M", "from": "6\"", "to": "7\"",
               "why": "Hospitaller: Perfervid Haste"}],
  "notes": ["Changes that aren't a number on the card: returns 1 model each Command phase"],
  "watch": "Replaces the members' reminders.",
  "flag": "Replaces the members' flags."
}]
```

- List every unit on the table. A datasheet appears once per way it's fielded,
  so ×3 with two different attachments is three entries; identical unattached
  copies stay as one entry. Put attached units first, Leader or Support first
  within `members`. A `units` entry missing from every card stops the render.
- `members` are exact `units` names. `row` and `column` name a cell on the card
  (columns as printed, e.g. `M`, `Sv`, `Other`, `A`, `Keywords`). Bad names stop
  the render. `row` can leave off a weapon's "×N", and a weapon on several of a
  member's model types changes on all of them. If two members share a row name,
  add `"member"` to pick one.
- The card keeps the same order: all members' model types (Leader or Support
  first), then every member's unit rules together under one "Unit rules" heading.
- **Check what the export already applied.** Some builders print modifiers into
  each copy's profile, others don't. Compare copies of a unit and read the
  ability: when the sheet already shows the modified value, give the unmodified
  one as `from`. Without `from`, the card's value is used. When you can't work
  out the old value, say so in `flag` instead of guessing.
- Keep `units` rows free of notes such as `6" (7" if led)`. If copies of a
  datasheet print differently, use the unattached copy's values.
- Leave out `role`, `pts`, `watch` or `flag` to inherit them, but only on
  single-member entries. Copies of a merged unit often need their own `watch`.
  Multi-member entries inherit only `footer`, as a de-duplicated merge.

## Cheat sheet sections (in this order; skip empty ones)
Before the battle · Start of each battle round · Command phase · Movement phase ·
Shooting phase · Charge phase · Fight phase · Opponent's turn (reactive) ·
Always on.

Within a phase, order by when things trigger (start, then during, then end).
Each item reads `[Unit] — [effect] ([condition])`. Stratagems from the sheet go
in the phase where they're used, prefixed "Strat:" with their CP cost. Add
edition-wide reminders that change play (e.g. the 11th Edition one stratagem per
unit per phase) under "Always on".

## Game sequence card
Build it from `references/game-sequence.md`: pre-game steps, the turn sequence
with the sub-steps that matter, and the planning rules. Then add this army's own
pre-game items in the right step (e.g. "place Teleport Homer token", "declare
Deep Strike reserves", "choose Force Disposition: Take and Hold").

## Game plan card
Build it from `references/strategy-guide.md`.

## Matchups card
`scaffold_pack.py` prefills `plan.matchups` from `assets/disposition-matrix.json`:
one group per disposition the user might pick, and one row per opponent
disposition with `you_play` and `they_play` filled in. Write only each `tip`
(strategy-guide.md section 8) and, when there are several options,
`plan.choice`. For pasted lists, copy the names from the matrix file, never
from memory. If the user's disposition isn't in the matrix, leave out
`matchups` and say so.

## Wound rolls and Saving throws cards
`build_cards.py` draws both from the unit cards: a Strength vs Toughness grid
for every fixed Strength among the army's weapons, and an armour save vs AP
grid with the army's own saves marked. Don't retype them. Fill only
`dice_notes` (`references/dice-rolls.md` section 3); leave it out if no rule
in the list changes these rolls.

## Warlord
`parse_datasheet.py` reads the Warlord from the export's army list into
`_army.warlord`, and the scaffold puts it in the subtitle. If there's none,
the builder has no Warlord set: say so in the chat reply, and if a rule needs
one (e.g. a CP ability "if your WARLORD has this"), recommend who and put it
in a unit card's "flag".
