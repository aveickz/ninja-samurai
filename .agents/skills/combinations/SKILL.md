---
name: combinations
description: Propose new thematic synergy and counter interactions between pairs of existing simple cards in Самураи против Ниндзя. Create a temporary HTML page with card previews and return its link with a short text-only chat table. Use for combinations or two-card synergy/counter ideas.
---

# Combinations

Invocation: `combinations`, `$combinations 8`, or `combinations N=8`.
**N defaults to 5 and counts pair examples (table rows).**
Accept a positive integer. Each row uses exactly two distinct existing cards.
Cards may recur across rows; do not repeat an unordered pair.

## Dispatch from the parent chat

For every top-level invocation, use `collaboration.spawn_agent` with
`model="gpt-6.2-sol"`, `reasoning_effort="high"`, and `fork_turns="none"`.
Start the task message with `You are the combinations worker.` Ask the worker
to read this skill and follow the workflow below. Pass only the requested N
(5 by default), the user's explicit criteria, and the absolute repository and
skill paths. The worker reads the current source files and creates the HTML.
Wait for its result and relay the absolute HTML link and short text-only table.
If the required tool or configuration is unavailable, report the blocker.

When your task message explicitly identifies you as the combinations worker,
continue with the workflow below without spawning another agent.

## Scan existing combinations first

Repository root is three directories above this skill. Run commands from that root.
Use **`js/cards.js`** for IDs, names, types, tags, icons and current effects;
Russian `title` and `desc` are authoritative. Do not select from old idea documents.

Before selecting cards or proposing ideas, create a fresh run directory and run:

```powershell
py -3 tools/build-combinations.py scan --output tmp/combinations/<YYYYMMDD-HHMMSS>/scan.json
```

Inspect this inventory of **current** named-card references and combinations.
Scan every non-trash record, including Weapons, Traps, Modifiers, Characters,
Roles and drafts: a reference on an otherwise ineligible card still matters.
Read the Russian descriptions, including unbraced references and declined names;
context icons are supporting information, never the eligibility definition.

**Exclude BOTH ends of every existing named-card relationship.** Exclude the
card containing the reference and every card it refers to. A card with a simple
own description is still excluded when another current card references it.
This includes comparisons such as «как Подвиг», not just explicit bonuses.
For example, «Кислотный взрыв → Бочка зловония» excludes both cards.

The script scans names and common inflections and blocks the detected endpoints
in both `list` and `render`. It is a screening aid, not a complete language parser.
Audit the complete current descriptions (`list --all`) for missed aliases or
references, and record any additional blocked endpoints in the run's notes.
Generic type words such as «карта защиты» are not automatically a reference to
the specific card «Защита». Resolve the meaning from the actual description.
Do not start ideation until this scan and semantic review are complete.

## Select from the remaining cards

- **Simple:** the current card has a straightforward effect without special
  context conditionals, alternate `-ИЛИ-` / `-OR-` branches, or equivalent modes.
  Exclude HP, faction, character and named-card context bonuses, exceptions and
  conditional branches even if their context icon is missing. Ordinary timing
  of a single effect (such as drawing one extra card whenever you draw) is fine.
  Judge the whole description; a short card is not necessarily simple.
  For example, Всадник's «Атакуя сложность 1, вы наносите на 1 рану больше»
  excludes it despite its missing context icon. A missing icon is never a waiver.
- **No existing links:** neither card may participate in any current named-card
  relationship found in the initial scan, whether as source or referenced target.
  Any use of another card's name in the effect excludes both endpoints, even
  without a special context icon or an explicit conditional bonus.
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

In this Windows sandbox, if `py -3` reports no installed Python, use
`C:\Users\aveic\AppData\Local\Programs\Python\Python314\python.exe`.

Read every chosen card's full `desc` again before generating the final pairs.
Check it against the initial relationship inventory and semantic exclusions.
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
bypasses or turns the other card's effect. Prefer thematic coherence
(тематическая связность), as illustrated by the reference combinations below.
The actual Japanese imagery and objects on the cards can suggest why the
effects work together. No third specific card or particular character/role
may be required to make the proposal work.

In each idea, state which card changes and suggest concise Russian card wording,
then give a short explanation of the interaction and its flavor. For active +
active, make clear whether they are played together, in sequence, or in response;
for active + passive, identify whose table card is affected. Prefer one small
change to one card. Keep both source cards useful on their own and follow the
project's tempo and anti-pattern constraints. Include synergy and counter ideas
when good examples of both are available; do not pad the requested N.

### Excellent reference combinations

The user singled out these seven as the quality target. Read their live records
when using them as references; do not mistake old draft extensions for rules.

| Reference | What makes the link good |
|---|---|
| **Щитолом #1031 + Канабо #3** | A heavy club helps smash through: the named pairing with Канабо from hand produces a two-wound thrust. A concrete joint play with an immediate payoff. |
| **Тень #57 + Просветление #85** | Light dispels shadow: Просветление discards Тень, subject to the current printed exceptions. The counter is obvious from the names and imagery. |
| **Сапёр #112 + Капкан #43** | The specialist disarms the trap and can remove its lingering Капкан effect. The answer fits the specific physical threat; do not invent an intervention-at-trigger rule. |
| **Потасовка #83 + Ровный строй #1202** | A brawl breaks formation: Потасовка specifically discards Ровный строй, including from its own player and Сайго. A thematic active-to-aura counter. |
| **Плечом к плечу #1139 + Ровный строй #1202** | A coordinated pair becomes a whole formation. Плечом к плечу deals 1 wound and lets one chosen ally join. With a friendly Ровный строй aura, every ally may join. Each participating ally can play one Weapon as an Intervention to add 1 wound to the same target. |
| **Гонец #1141 + Подпольная сеть #1211** | A courier's delivery becomes a team relay. If the chosen recipient's team has Подпольная сеть, the recipient may immediately pass one of the two drawn cards face down to any other living teammate. The condition checks the recipient's team. |
| **Боевой крик #90 + Арсенал #1210** | A shared armory lets the team pool weapons under a threat. During Боевой крик, any member of a team with Арсенал may discard Weapons from their own hand toward allies' required payment. This works regardless of who played Боевой крик; it is not limited to the Aura's bearer or one contributed Weapon. |

These are **quality references**, not extra generated rows or exceptions to
eligibility. Weapons, Traps, and already contextual source cards remain excluded.
Do not reuse these already implemented links as new ideas.

## Create a temporary HTML review page

Create a **temporary, self-contained HTML page** with a three-column table:
`Card 1 | Card 2 | Synergy Idea`. The first two columns contain full-card previews;
the third contains proposed wording and flavor. Generate previews with Python,
not an image-generation model. Previews show the current cards; proposed changes
belong only in the idea column. Do not change `js/cards.js`, card art, or rules.

Use the same fresh directory under `tmp/combinations/<YYYYMMDD-HHMMSS>/`
that contains the initial `scan.json`, and save selected pairs as UTF-8 `pairs.json`:

```json
{
  "title": "Синергии и контрсвязки — черновик",
  "pairs": [
    {
      "cards": [106, 59],
      "kind": "synergy",
      "idea": "Изменить ...: «Предлагаемый текст».\nСвязка и флавор: ...",
      "summary": "Одно короткое предложение о новом взаимодействии."
    }
  ]
}
```

IDs above illustrate the schema; select from the live catalog on every run.
`kind` is `synergy` or `counter`. Write a concise `summary` for the chat table
(one sentence, at most 160 characters); `idea` contains the full proposal.
The script also accepts a bare pairs array. For older inputs without `summary`,
it falls back to a shortened first line of the idea.

```powershell
py -3 tools/build-combinations.py render tmp/combinations/<run>/pairs.json --output-dir tmp/combinations/<run> --count 5
```

Substitute the actual run path and requested N. The helper uses Python 3,
Node.js, Playwright and installed Google Chrome to capture the existing
`app.html?embed=<ID>` renderer offline (the app's jQuery is supplied from
`tools/vendor/`). It saves PNGs under `previews/` and embeds them in `index.html`,
which opens offline without a server. It prints the HTML link and a short
text-only Markdown table to stdout. It checks pair eligibility, count and
duplicates before launching the browser. Use a fresh run directory to preserve
earlier output. Generated run directories are temporary review material and
must not be added to git.

Inspect the HTML and previews for correct names, text, icons and uncropped art.
Return a clickable Markdown link to the actual absolute `index.html` path,
then a **compact text-only table**: `Card 1 | Card 2 | Synergy Idea`.
Use card names/IDs and the one-sentence summaries. Keep full proposed wording,
flavor paragraphs and all images in the HTML. No images in chat, visualization
plugin, or Markdown download.
