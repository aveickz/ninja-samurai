---
name: combinations
description: Propose new thematic synergy and counter interactions between pairs of existing simple cards in Самураи против Ниндзя, and show a chat table with Python-rendered card previews. Use for combinations or requests for two-card synergy/counter ideas.
---

# Combinations

Invocation: `combinations`, `$combinations 8`, or `combinations N=8`.
**N defaults to 5 and counts pair examples (table rows), not distinct cards.**
Accept a positive integer. Each row uses exactly two distinct existing cards.
Cards may recur across rows; do not repeat an unordered pair.

## Select from the current cards

Repository root is three directories above this skill. Run commands from that root.
Use **`js/cards.js`** for IDs, names, types, tags, icons and current effects;
Russian `title` and `desc` are authoritative. Do not select from old idea documents.

- **Simple:** the current card has a straightforward effect without special
  context conditionals, alternate `-ИЛИ-` / `-OR-` branches, or equivalent modes.
  Exclude HP, faction, character and named-card context bonuses, exceptions and
  conditional branches even if their context icon is missing. Ordinary timing
  of a single effect (such as drawing one extra card whenever you draw) is fine.
  Judge the whole description; a short card is not necessarily simple.
- **Active:** `action`, `aoe`, `intervention`.
- **Passive:** an effect that stays on the table: `stance`, `aura`, `effect`.
  Traps fit the conceptual definition but are explicitly excluded below.
  A persistent hybrid such as `aura` + `intervention` counts as passive.
- Allowed pairs: **active + active** or **active + passive**. Put the active
  card first in the latter. A standalone `defense` does not qualify.
- Exclude `weapon`, `trap`, `modifier`, `character`, `role`, and cards tagged
  **`trash`**. Check all `types` and `group`, including hybrid cards.
  `draft` alone does not mean deleted: a complete simple draft may qualify;
  label it as a draft. Skip unfinished/TODO descriptions.

List candidates with the reusable helper:

```powershell
py -3 tools/build-combinations.py list
# To inspect rejection reasons:
py -3 tools/build-combinations.py list --all
```

This is a screening aid. Read every chosen card's full `desc` to catch semantic
conditions and named-card references that the script cannot reliably recognize.
If there are too few suitable pairs, say so rather than relaxing the constraints.

## Propose new interactions

These are **draft additions or changes**, not a list of combinations that already
work under the printed effects. Both source cards must be simple *before* the
proposal; the new interaction may explicitly name its partner.

Read `mechanics/meta_mechanics.md` and the idea indexes listed in the root
`AGENTS.md` before designing. Check relevant timing in `rules/content-ru.html`.
Existing idea documents help avoid repeats; they never override `js/cards.js`.

Aim for a concrete, immediately understandable link between the two cards:
a synergy gives their pairing a new payoff; a counter naturally removes,
bypasses or turns the other card's effect. Favor the flavor of the actual
Japanese images/objects over generic numeric bonuses. No third specific card
or particular character/role may be required to make the proposal work.

In each idea, state which card changes and suggest concise Russian card wording,
then give a short explanation of the interaction and its flavor. For active +
active, make clear whether they are played together, in sequence, or in response;
for active + passive, identify whose table card is affected. Prefer one small
change to one card. Keep both source cards useful on their own and follow the
project's tempo and anti-pattern constraints. Include synergy and counter ideas
when good examples of both are available; do not pad the requested N.

### Excellent reference combinations

The user singled out these four as the quality target. Read their live records
when using them as references; do not mistake old draft extensions for rules.

| Reference | What makes the link good |
|---|---|
| **Щитолом #1031 + Канабо #3** | A heavy club helps smash through: the named pairing with Канабо from hand produces a two-wound thrust. A concrete joint play with an immediate payoff. |
| **Тень #57 + Просветление #85** | Light dispels shadow: Просветление discards Тень, subject to the current printed exceptions. The counter is obvious from the names and imagery. |
| **Сапёр #112 + Капкан #43** | The specialist disarms the trap and can remove its lingering Капкан effect. The answer fits the specific physical threat; do not invent an intervention-at-trigger rule. |
| **Потасовка #83 + Ровный строй #1202** | A brawl breaks formation: Потасовка specifically discards Ровный строй, including from its own player and Сайго. A thematic active-to-aura counter. |

These are **quality references**, not extra generated rows or exceptions to
eligibility. Weapons, Traps, and already contextual source cards remain excluded.
Do not reuse these already implemented links as new ideas.

## Render and present directly in chat

Use a **normal Markdown table with images**:
`Card 1 | Card 2 | Synergy Idea`. No visualization plugin, separate HTML, or
Markdown download. Generate previews with Python, not an image-generation model.
The previews must show the current cards; put proposed wording only in the idea
column. Do not change `js/cards.js`, card art, or rules as part of this skill.

Create a fresh run directory under `output/combinations/<YYYYMMDD-HHMMSS>/`
and save the selected pairs as UTF-8 `pairs.json`:

```json
{
  "title": "Синергии и контрсвязки — черновик",
  "pairs": [
    {
      "cards": [106, 59],
      "kind": "synergy",
      "idea": "Изменить ...: «Предлагаемый текст».\nСвязка и флавор: ..."
    }
  ]
}
```

IDs above illustrate the schema; select from the live catalog on every run.
`kind` is `synergy` or `counter`. The script also accepts a bare pairs array.

```powershell
py -3 tools/build-combinations.py render output/combinations/<run>/pairs.json --output-dir output/combinations/<run>/previews --count 5
```

Substitute the actual run path and requested N. The helper uses Python 3,
Node.js, Playwright, Pillow and installed Google Chrome to capture the existing
`app.html?embed=<ID>` renderer offline (the app's jQuery is supplied from
`tools/vendor/`). It saves full PNGs and small WebP chat previews,
then prints the ready-to-use Markdown table to stdout. It checks pair eligibility,
count and duplicates before launching the browser. Use a fresh output directory
to preserve earlier previews.

Inspect generated previews for the correct names, text, icons and uncropped
art. Paste the table **directly into the final chat response**, with absolute
local image paths and working full-size image links, outside a code fence.
Keep the draft note and idea cells concise. Do not substitute a file link for
the table or automatically create `.html` / `.md` output files.
