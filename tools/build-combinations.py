#!/usr/bin/env python3
"""List simple cards, or build a temporary HTML report and text-only chat table.

    py -3 tools/build-combinations.py scan --output tmp/combinations/run/scan.json
    py -3 tools/build-combinations.py list
    py -3 tools/build-combinations.py list --all
    py -3 tools/build-combinations.py render pairs.json --output-dir tmp/combinations/run --count 5

Input: {"title": "...", "pairs": [{"cards": [106, 59], "kind": "synergy",
"idea": "Draft interaction, proposed wording and flavor.",
"summary": "One short sentence for the chat table."}]}
`kind` is synergy (default) or counter. A bare list of pairs is also accepted.
Python 3 and Node.js are required; rendering also needs Playwright and Chrome.
The output directory contains index.html and full PNG previews. The HTML embeds
its images for offline viewing. Stdout contains the link and a short text table.
"""

import argparse
import base64
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ACTIVE_TYPES = {"action", "aoe", "intervention"}
PASSIVE_TYPES = {"stance", "aura", "effect"}
EXCLUDED_TYPES = {"weapon", "trap", "modifier", "character", "role"}
CONTEXT_ICONS = {"hpctx", "rolectx", "charctx", "cardctx"}
OR_RE = re.compile(r"[-–—]\s*(?:ИЛИ|OR)\s*[-–—]", re.IGNORECASE)
# This is a screening aid, not a semantic definition of simplicity. The skill
# must still read every candidate: context icons are not consistently present.
CONDITION_RE = re.compile(
    r"\bесли\b|\bв случае\b|\bпри наличии\b|\bпри полном здоров\w*"
    r"|\bна пороге\b|\bв стойк\w*|\bпод аур\w*|\bв паре с\b"
    r"|\bвместе с\b|\b(?:самура\w*|ниндз\w*)\b"
    r"|\bпосле (?:вашей |своей )?смерти\b",
    re.IGNORECASE,
)
EXTRA_CONDITION_RE = re.compile(
    r"\bатакуя\s+сложност\w*\s+\d|\bнедостающ\w*\s+(?:жетон\w*|жизн\w*)"
    r"|\bлибо\b.+\bлибо\b", re.IGNORECASE,
)
WORD_RE = re.compile(r"[a-zа-яё]+|\d+", re.IGNORECASE)
# Small, conservative inflection matcher, not a Russian grammar parser.
# The worker must still audit meaning, aliases and unmarked conditions.
RUSSIAN_ENDINGS = (
    "иями", "ией", "иям", "иях", "ого", "его", "ому", "ему", "ыми", "ими",
    "ами", "ями", "ием", "ия", "ие", "ий", "ая", "яя", "ую", "юю", "ью",
    "ое", "ее", "ые", "ой", "ых", "их", "ов", "ев", "ей", "ам", "ям",
    "ах", "ях", "ом", "ем", "ым", "им", "а", "я", "ы", "и", "о", "е", "у", "ю", "ь",
)
GENERIC_TITLES = {"защита", "исцеление", "воровство"}


def load_cards(root=ROOT):
    """Evaluate the actual JS data using Node; do not regex-parse JS objects."""
    source = root / "js" / "cards.js"
    javascript = (
        "const fs = require('node:fs');"
        "const src = fs.readFileSync(process.argv[1], 'utf8');"
        "process.stdout.write(JSON.stringify(new Function(src + '\\n;return CARDS;')()));"
    )
    result = subprocess.run(
        ["node", "-e", javascript, str(source)],
        capture_output=True, encoding="utf-8", check=True, timeout=15,
    )
    cards = json.loads(result.stdout)
    if not isinstance(cards, list):
        raise ValueError("js/cards.js must define the CARDS array")
    by_id = {}
    for card in cards:
        card_id = card["id"]
        if type(card_id) is not int or card_id <= 0 or card_id in by_id:
            raise ValueError(f"Invalid or duplicate card ID in js/cards.js: {card_id!r}")
        by_id[card_id] = card
    return by_id


def card_kind(card):
    """A persistent hybrid (e.g. Aura + Intervention) counts as passive."""
    types = set(card.get("types", [])) | {card.get("group")}
    if types & PASSIVE_TYPES:
        return "passive"
    if types & ACTIVE_TYPES:
        return "active"
    return None


def word_key(word):
    word = word.casefold().replace("ё", "е")
    if len(word) <= 3:
        return word
    if word.endswith("й") and len(word) <= 5:
        return word[:-1]
    for ending in RUSSIAN_ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 2:
            return word[:-len(ending)]
    return word


def named_reference_context(desc, start, end):
    """Distinguish ambiguous card names from ordinary defense/healing/theft."""
    before, after = desc[:start], desc[end:]
    in_braces = before.rfind("{") > before.rfind("}") and "}" in after
    quoted = before.rstrip().endswith(('«', '„', '“', '"'))
    explicit_card = (desc[start:start + 1].isupper()
                     and re.search(r"\bкарт\w*\s+$", before, re.IGNORECASE))
    return bool(in_braces or quoted or explicit_card)


def scan_existing_links(cards):
    """Scan all non-trash card types, before narrowing the candidate pool."""
    live = [card for card in cards.values() if "trash" not in card.get("tags", [])]
    titles = {}
    for card in live:
        title_key = card["title"].casefold().replace("ё", "е")
        entry = titles.setdefault(title_key, {
            "title": card["title"], "ids": [],
            "words": tuple(word_key(word) for word in WORD_RE.findall(card["title"])),
        })
        entry["ids"].append(card["id"])
    references, linked_ids = [], set()
    for card in live:
        desc = card.get("desc", "")
        tokens = list(WORD_RE.finditer(desc))
        keys = tuple(word_key(token.group()) for token in tokens)
        matches = []
        for title_key, title in titles.items():
            words = title["words"]
            if not words:
                continue
            for start in range(len(keys) - len(words) + 1):
                end = start + len(words)
                if keys[start:end] != words:
                    continue
                char_start, char_end = tokens[start].start(), tokens[end - 1].end()
                if title_key in GENERIC_TITLES and not named_reference_context(desc, char_start, char_end):
                    continue
                matches.append((start, end, char_start, char_end, title_key))
        occupied, seen = [], set()
        # Prefer full names: Сон Ёкая should not also match Ёкай inside it.
        for start, end, char_start, char_end, title_key in sorted(matches, key=lambda m: (-(m[1] - m[0]), m[0])):
            if any(start < right and end > left for left, right in occupied):
                continue
            occupied.append((start, end))
            if title_key == card["title"].casefold().replace("ё", "е") or title_key in seen:
                continue
            seen.add(title_key)
            target = titles[title_key]
            references.append({
                "source_id": card["id"], "source_title": card["title"],
                "target_ids": target["ids"], "target_title": target["title"],
                "matched_text": desc[char_start:char_end], "source_desc": desc,
            })
            linked_ids.add(card["id"])
            linked_ids.update(target["ids"])
    references.sort(key=lambda ref: (ref["source_id"], ref["target_ids"]))
    return {"references": references, "linked_card_ids": sorted(linked_ids)}


def exclusion_reasons(card, linked_ids=()):
    types = set(card.get("types", [])) | {card.get("group")}
    reasons = []
    if "trash" in card.get("tags", []):
        reasons.append("trash")
    if card["id"] in linked_ids:
        reasons.append("participates in an existing named-card reference/combination")
    prohibited = sorted(types & EXCLUDED_TYPES)
    if prohibited:
        reasons.append("excluded type: " + ", ".join(prohibited))
    if card_kind(card) is None:
        reasons.append("neither active nor passive")
    icons = set(card.get("icons", [])) | set(card.get("iconsOr", []))
    contexts = sorted(icons & CONTEXT_ICONS)
    if contexts:
        reasons.append("context icons: " + ", ".join(contexts))
    if card.get("iconsOr"):
        reasons.append("alternative icon branch")
    desc = card.get("desc", "").strip()
    if not desc:
        reasons.append("empty description")
    if OR_RE.search(desc):
        reasons.append("alternative effect branch")
    if CONDITION_RE.search(desc) or EXTRA_CONDITION_RE.search(desc):
        reasons.append("context condition in description")
    if "TODO" in desc.upper():
        reasons.append("unfinished description")
    return reasons


def candidate_catalog(cards, include_excluded=False, registry=None):
    registry = scan_existing_links(cards) if registry is None else registry
    linked_ids = set(registry["linked_card_ids"])
    catalog = []
    for card in cards.values():
        reasons = exclusion_reasons(card, linked_ids)
        if reasons and not include_excluded:
            continue
        entry = {key: card.get(key) for key in
                 ("id", "title", "group", "types", "icons", "tags", "desc")}
        entry["kind"] = card_kind(card)
        if include_excluded:
            entry["excluded_because"] = reasons
        catalog.append(entry)
    return catalog


def short_summary(text, limit=160):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit - 1)
    return text[:cut if cut > 0 else limit - 1].rstrip() + "…"


def validate_pairs(data, cards, expected_count=None):
    linked_ids = set(scan_existing_links(cards)["linked_card_ids"])
    if isinstance(data, list):
        title, pairs = "Синергии и контрсвязки — черновик", data
    elif isinstance(data, dict):
        title = data.get("title", "Синергии и контрсвязки — черновик")
        pairs = data.get("pairs")
    else:
        raise ValueError("Input must be a pairs array or an object with 'pairs'")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("'title' must be nonempty text")
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("'pairs' must be a nonempty array")
    if expected_count is not None and len(pairs) != expected_count:
        raise ValueError(f"Expected {expected_count} pairs, got {len(pairs)}")
    seen = set()
    validated = []
    for number, pair in enumerate(pairs, 1):
        prefix = f"Pair {number}"
        if not isinstance(pair, dict):
            raise ValueError(f"{prefix}: expected an object")
        ids = pair.get("cards")
        if not isinstance(ids, list) or len(ids) != 2:
            raise ValueError(f"{prefix}: 'cards' must contain exactly two IDs")
        if any(type(cid) is not int or cid <= 0 for cid in ids):
            raise ValueError(f"{prefix}: card IDs must be positive integers")
        if ids[0] == ids[1]:
            raise ValueError(f"{prefix}: use two distinct cards")
        key = tuple(sorted(ids))
        if key in seen:
            raise ValueError(f"{prefix}: duplicate pair {key}")
        seen.add(key)
        for cid in ids:
            if cid not in cards:
                raise ValueError(f"{prefix}: unknown card ID {cid}")
            reasons = exclusion_reasons(cards[cid], linked_ids)
            if reasons:
                raise ValueError(f"{prefix}: #{cid} {cards[cid]['title']}: " + "; ".join(reasons))
        if all(card_kind(cards[cid]) == "passive" for cid in ids):
            raise ValueError(f"{prefix}: passive + passive is not allowed")
        kind = pair.get("kind", "synergy")
        if kind not in ("synergy", "counter"):
            raise ValueError(f"{prefix}: 'kind' must be 'synergy' or 'counter'")
        idea = pair.get("idea")
        if not isinstance(idea, str) or not idea.strip():
            raise ValueError(f"{prefix}: 'idea' must be nonempty text")
        summary = pair.get("summary", idea.strip().splitlines()[0])
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError(f"{prefix}: 'summary' must be nonempty text when supplied")
        # The active card is always on the left for active + passive pairs.
        if card_kind(cards[ids[0]]) == "passive":
            ids = list(reversed(ids))
        validated.append({"cards": ids, "kind": kind, "idea": idea.strip(),
                          "summary": short_summary(summary)})
    return title.strip(), validated


def render_previews(cards, output_dir, root=ROOT):
    """Capture the existing app's full cards, including type icons and text."""
    try:
        from playwright.sync_api import Error as PlaywrightError, sync_playwright
    except ImportError as error:
        raise ValueError("Preview rendering requires 'playwright' and Google Chrome") from error

    previews = {}
    jquery = root / "tools" / "vendor" / "jquery-3.7.1.min.js"
    if not jquery.is_file():
        raise ValueError(f"Missing local renderer dependency: {jquery}")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        try:
            page = browser.new_page(viewport={"width": 600, "height": 640}, device_scale_factor=2)
            page.set_default_timeout(20000)
            # Keep captures offline without changing the app or system proxy.
            page.route("http://**/*", lambda route: route.abort())
            page.route("https://**/*", lambda route: route.abort())
            page.route(
                "https://cdnjs.cloudflare.com/ajax/libs/jquery/3.7.1/jquery.min.js",
                lambda route: route.fulfill(path=str(jquery), content_type="application/javascript"),
            )
            for cid in cards:
                url = (root / "app.html").as_uri() + f"?embed={cid}"
                page.goto(url, wait_until="load", timeout=45000)
                card = page.locator(f'.card-item[data-card-id="{cid}"] .card').first
                card.wait_for(state="visible")
                page.evaluate("document.fonts.ready")
                page.wait_for_function("""() => Array.from(document.querySelectorAll('.card img'))
                    .filter(img => getComputedStyle(img).display !== 'none')
                    .every(img => img.complete && img.naturalWidth > 0)""")
                destination = output_dir / f"{cid}.png"
                card.screenshot(path=str(destination), animations="disabled")
                previews[cid] = destination
                print(f"Preview #{cid}: {destination}", file=sys.stderr, flush=True)
        except PlaywrightError as error:
            raise ValueError(f"Could not render card previews: {error}") from error
        finally:
            browser.close()
    return previews


def markdown_text(text):
    """Keep user text literal inside a Markdown table, including line breaks."""
    text = html.escape(text, quote=False)
    for character in ("\\", "|", "*", "_", "[", "]", "`", "~"):
        text = text.replace(character, "\\" + character)
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def build_html(title, pairs, cards, previews):
    """Self-contained review page; input text is always escaped."""
    encoded = {cid: base64.b64encode(path.read_bytes()).decode("ascii")
               for cid, path in previews.items()}

    def card_cell(cid):
        card = cards[cid]
        name = html.escape(card["title"])
        draft = " · draft" if "draft" in card.get("tags", []) else ""
        metadata = f'#{cid} · {card_kind(card).upper()} · ' + ", ".join(card["types"]) + draft
        return (f'<td class="card-cell"><figure><figcaption><strong>{name}</strong>'
                f'<span class="meta">{html.escape(metadata)}</span></figcaption>'
                f'<img src="data:image/png;base64,{encoded[cid]}" alt="{name} — #{cid}" '
                'width="280" loading="lazy"></figure></td>')

    rows = []
    for number, pair in enumerate(pairs, 1):
        label = "Синергия" if pair["kind"] == "synergy" else "Контрсвязка"
        paragraphs = [line.strip() for line in pair["idea"].splitlines() if line.strip()]
        proposal = f'<p class="proposal">{html.escape(paragraphs[0])}</p>'
        flavor = ''.join(f'<p class="flavor">{html.escape(line)}</p>' for line in paragraphs[1:])
        left, right = pair["cards"]
        rows.append(f'<tr id="pair-{number}">{card_cell(left)}{card_cell(right)}'
                    f'<td class="idea-cell"><span class="badge {pair["kind"]}">{number}. {label}</span>'
                    f'{proposal}{flavor}</td></tr>')

    return f'''<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 28px auto; padding: 0 24px; max-width: 1360px; background: #fff;
      color: #262626; font: 15px/1.55 -apple-system, "Segoe UI", Roboto, sans-serif; }}
    h1 {{ margin: 0 0 8px; font-size: 28px; font-weight: 600; }}
    .note {{ margin: 0 0 24px; max-width: 920px; color: #5c5c5c; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; min-width: 980px; border-collapse: collapse; table-layout: fixed; }}
    col.card-col {{ width: 304px; }}
    th, td {{ border: 1px solid #e0dcd3; padding: 18px; text-align: left; vertical-align: top; }}
    th {{ background: #f5f3ee; font-weight: 600; }}
    .card-cell {{ padding: 12px; text-align: center; background: #fafafa; }}
    figure {{ margin: 0; }}
    figcaption {{ margin-bottom: 12px; }}
    figcaption strong {{ display: block; font-size: 16px; font-weight: 600; }}
    .meta {{ display: block; margin-top: 3px; font-size: 12px; color: #666; }}
    figure img {{ display: block; width: 280px; max-width: 100%; height: auto; margin: 0 auto; }}
    .badge {{ display: inline-block; padding: 3px 9px; border-radius: 5px;
      margin-bottom: 14px; font-size: 12px; font-weight: 600; }}
    .synergy {{ background: #e6f1e8; color: #295c3a; }}
    .counter {{ background: #f8e9e1; color: #8b4327; }}
    .proposal {{ margin: 0; overflow-wrap: anywhere; }}
    .flavor {{ margin: 16px 0 0; color: #5c5c5c; overflow-wrap: anywhere; }}
    @media print {{
      body {{ margin: 0; padding: 0; max-width: none; font-size: 11px; }}
      .table-wrap {{ overflow: visible; }}
      table {{ min-width: 0; }}
      col.card-col {{ width: 27%; }}
      th, td {{ padding: 8px; }}
      tr {{ break-inside: avoid; }}
      .badge {{ print-color-adjust: exact; }}
    }}
  </style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p class="note">{len(pairs)} пар. Превью показывают текущие карты.
    Текст справа — черновые предложения для обсуждения и плейтеста.</p>
  <div class="table-wrap"><table>
    <colgroup><col class="card-col"><col class="card-col"><col></colgroup>
    <thead><tr><th scope="col">Card 1</th><th scope="col">Card 2</th><th scope="col">Synergy Idea</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table></div>
</body>
</html>
'''


def build_markdown(pairs, cards, report_path):
    def card_name(cid):
        card = cards[cid]
        draft = " · draft" if "draft" in card.get("tags", []) else ""
        return f'{markdown_text(card["title"])} #{cid}{draft}'

    lines = [f'[Открыть подборку с превью](<{report_path.resolve().as_posix()}>)', "",
             "| Card 1 | Card 2 | Synergy Idea |", "|---|---|---|"]
    for number, pair in enumerate(pairs, 1):
        label = "Синергия" if pair["kind"] == "synergy" else "Контрсвязка"
        left, right = pair["cards"]
        lines.append(f'| {card_name(left)} | {card_name(right)} | '
                     f'**{number}. {label}:** {markdown_text(pair["summary"])} |')
    return "\n".join(lines) + "\n"


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("count must be positive")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)
    scanning = subparsers.add_parser("scan", help="Scan existing named-card links across all live card types")
    scanning.add_argument("--output", type=Path, help="Save the initial scan as JSON")
    listing = subparsers.add_parser("list", help="List candidates from current js/cards.js as JSON")
    listing.add_argument("--all", action="store_true", help="Also show excluded cards with reasons")
    rendering = subparsers.add_parser("render", help="Build temporary HTML with previews and print a text-only chat table")
    rendering.add_argument("input", type=Path, help="JSON file containing card ID pairs and draft ideas")
    rendering.add_argument("--output-dir", type=Path, help="Report directory (default: input stem + _report)")
    rendering.add_argument("--count", type=positive_int, help="Require exactly N pair examples")
    args = parser.parse_args()
    try:
        cards = load_cards()
        if args.command == "scan":
            registry = scan_existing_links(cards)
            report = {
                "source": "js/cards.js",
                "source_sha256": hashlib.sha256((ROOT / "js/cards.js").read_bytes()).hexdigest(),
                **registry,
                "candidates": candidate_catalog(cards, registry=registry),
                "semantic_review_required": True,
            }
            content = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            if args.output:
                if args.output.exists():
                    raise ValueError(f"Scan output already exists: {args.output}. Choose a new run directory.")
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(content, encoding="utf-8")
                print(f"{len(registry['references'])} references; {len(registry['linked_card_ids'])} linked cards excluded; "
                      f"{len(report['candidates'])} candidates requiring semantic review.")
                print(args.output.resolve())
            else:
                print(content)
            return
        if args.command == "list":
            print(json.dumps(candidate_catalog(cards, args.all), ensure_ascii=False, indent=2))
            return
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        title, pairs = validate_pairs(data, cards, args.count)
        output_dir = (args.output_dir or args.input.with_name(args.input.stem + "_report")).resolve()
        report_path = output_dir / "index.html"
        preview_dir = output_dir / "previews"
        if report_path.exists():
            raise ValueError(f"Output already exists: {report_path}. Choose a new output directory.")
        if preview_dir.exists() and (not preview_dir.is_dir() or any(preview_dir.iterdir())):
            raise ValueError(f"Output already exists: {preview_dir}. Choose a new output directory.")
        preview_dir.mkdir(parents=True, exist_ok=True)
        ids = dict.fromkeys(cid for pair in pairs for cid in pair["cards"])
        previews = render_previews(ids, preview_dir)
        report_path.write_text(build_html(title, pairs, cards, previews), encoding="utf-8")
        print(build_markdown(pairs, cards, report_path))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
