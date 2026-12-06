# Dice rolls: wounding and saving (for the Wound rolls and Saving throws cards)

Two cards in the pack, right after the Matchups card, teach the two rolls new
players most often get wrong. `build_cards.py` draws both from the numbers
already on the unit cards (weapon Strengths, model saves), so there is nothing
to fill in except the optional `dice_notes` (below). Use this file to explain
the rolls in chat too. Explanations here are our own wording; the user's core
rules and sheets are the authority.

The attack sequence, for context: **hit roll → wound roll → allocate → saving
throw → damage → Feel No Pain** (if the model has it).

## 1. Wound roll (Strength vs Toughness)

Each attack that hits rolls one D6 to wound. Compare the attack's Strength (S)
with the target's Toughness (T):

| Comparison                         | Need |
|------------------------------------|------|
| S is at least double T             | 2+   |
| S is greater than T                | 3+   |
| S equals T                         | 4+   |
| S is less than T (but more than half) | 5+ |
| S is half of T or less             | 6+   |

- "Double" and "half" include the exact value: S8 vs T4 is 2+, S2 vs T4 is 6+.
- An unmodified 6 always wounds and an unmodified 1 always fails. The 6 is
  also a **critical wound** (matters for Devastating Wounds, Anti-X; see
  keyword-glossary.md).
- 10th-era (check current Core Rules when exactness matters): wound roll
  modifiers are capped at +1 / −1 in total.

Newcomer framing: "Toughness 10 means most small arms (S4–5) need 6s;
anything S5 or more beats T4 Marines on 3s." Put stats in that context on unit
cards and in chat.

**The card.** A rule table, then a grid: one row per distinct Strength among
this army's weapons (with the weapon names), one column per Toughness 3–12,
shaded so easier rolls are darker. Variable Strengths (D6, "User") are listed
under the grid instead of guessed. Modifiers aren't applied in the grid.

## 2. Saving throws

1. **Allocate.** The defending player chooses which model in the target unit
   takes the attack. If a model in that unit has already lost wounds (or had
   an attack allocated to it this phase), it must take it. 10th-era: in an
   attached unit, Bodyguard models take attacks before the Character unless
   the attack has Precision. State that only where it matters for the list.
2. **Choose the save.** Armour save (Sv) or invulnerable save, whichever is
   better after AP. A model rolls one save per attack, never both.
3. **Roll a D6.** Equal to or higher than the save succeeds. A lower Sv
   number is better (2+ is the best armour). An unmodified 1 always fails.
4. **AP.** Armour Penetration makes the armour save worse by its number:
   AP −1 turns 3+ into 4+, AP −3 turns 3+ into 6+. If that takes it beyond
   6+, there's no armour save. AP 0 does nothing.
5. **Invulnerable saves** ignore AP entirely. That's their whole point: vs
   AP −3, a 2+ armour model with a 4+ invulnerable save uses the 4+ (2+ −3 =
   5+, worse than 4+).
6. **Failed save:** the model loses wounds equal to the attack's Damage (D).
   Damage beyond what kills the model is lost; it doesn't spill onto the next
   model. 10th-era: mortal wounds are the exception and do carry over.
7. **Feel No Pain**, if the model has it, comes last: roll for each wound
   lost; on its value or higher, that wound is ignored.

**Mortal wounds** skip the wound roll and all saves, invulnerable included.
Feel No Pain still applies.

**Cover (11th Edition, confirmed):** cover is not a save any more. Attacks
against a unit that has cover get −1 BS (worse to hit). See
keyword-glossary.md. Don't tell the user cover improves or replaces a save.

**The card.** The steps above in short form, then a grid of armour save (2+
to 6+) vs AP 0 to −4, with this army's models marked against their own save
row.

## 3. `dice_notes`: this army's rules that change these rolls

Optional, and recommended whenever the list has such rules. One short line
each, written like a cheat sheet item (`Source — effect (condition)`):

```json
"dice_notes": {
  "wound": ["Belial — +1 to wound vs CHARACTER units",
            "Dutiful Tenacity — enemy attacks with S higher than your INFANTRY/MOUNTED T get −1 to wound"],
  "save":  ["Belial — 4+ invulnerable save"]
}
```

What belongs here: army or Detachment rules and abilities that add Strength
or modify, re-roll or auto-succeed wound rolls (Lance, Twin-linked, Anti-X,
Lethal Hits, "+1 to wound vs"), and the army's own invulnerable saves, Feel
No Pain and save modifiers. Include defensive rules (they change the
opponent's rolls against you) and say so. Don't repeat weapon keywords that
only one unit has unless they're a reason to pick targets. Stratagems that do
this can go here too, with their CP cost, but they still also go in the cheat
sheet phase where they're used.

## 4. Older-edition rules to avoid

Rules summaries from older editions (before 8th) work differently, and users
sometimes paste them. Don't carry these over to an 11th Edition game:

- **"AP ignores saves equal or worse":** in old editions AP was a positive
  number (AP2, AP5) that cancelled armour saves of that value or worse.
  Now AP is a negative modifier to the save roll.
- **Cover saves:** old editions gave a separate 5+/4+/3+ cover save that
  ignored AP, and intervening models gave cover. In 11th Edition cover is
  −1 BS against the unit.
- **Wound allocation before saves for mixed units** in the old multi-step
  form: replaced by the defender allocating each attack to a model (step 1).

What did carry over: roll equal or higher, lower Sv is better, and
invulnerable saves ignore AP.
