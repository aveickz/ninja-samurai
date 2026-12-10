#!/usr/bin/env python3
"""List simple cards, or print a chat table with Python-generated card previews.

    py -3 tools/build-combinations.py list
    py -3 tools/build-combinations.py list --all
    py -3 tools/build-combinations.py render pairs.json --output-dir output/combinations/run --count 5

Input: {"title": "...", "pairs": [{"cards": [106, 59], "kind": "synergy",
"idea": "Draft interaction, proposed wording and flavor."}]}
`kind` is synergy (default) or counter. A bare list of pairs is also accepted.
Python 3 and Node.js are required; rendering also needs Playwright, Pillow and
Chrome. Markdown goes to stdout, PNG/WebP previews to --output-dir. No HTML.
"""

import argparse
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


def exclusion_reasons(card):
    types = set(card.get("types", [])) | {card.get("group")}
    reasons = []
    if "trash" in card.get("tags", []):
        reasons.append("trash")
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
    if CONDITION_RE.search(desc):
        reasons.append("context condition in description")
    if "TODO" in desc.upper():
        reasons.append("unfinished description")
    return reasons


def candidate_catalog(cards, include_excluded=False):
    catalog = []
    for card in cards.values():
        reasons = exclusion_reasons(card)
        if reasons and not include_excluded:
            continue
        entry = {key: card.get(key) for key in
                 ("id", "title", "group", "types", "icons", "tags", "desc")}
        entry["kind"] = card_kind(card)
        if include_excluded:
            entry["excluded_because"] = reasons
        catalog.append(entry)
    return catalog


def validate_pairs(data, cards, expected_count=None):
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
            reasons = exclusion_reasons(cards[cid])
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
        # The active card is always on the left for active + passive pairs.
        if card_kind(cards[ids[0]]) == "passive":
            ids = list(reversed(ids))
        validated.append({"cards": ids, "kind": kind, "idea": idea.strip()})
    return title.strip(), validated


def render_previews(cards, output_dir, root=ROOT):
    """Capture the existing app's full cards, including type icons and text."""
    try:
        from PIL import Image
        from playwright.sync_api import Error as PlaywrightError, sync_playwright
    except ImportError as error:
        raise ValueError("Preview rendering requires 'playwright', 'Pillow' and Google Chrome") from error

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
                thumbnail = output_dir / f"{cid}.webp"
                with Image.open(destination) as image:
                    image.thumbnail((220, 352), Image.Resampling.LANCZOS)
                    image.save(thumbnail, "WEBP", quality=90, method=6)
                previews[cid] = {"full": destination, "thumbnail": thumbnail}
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


def build_markdown(title, pairs, cards, previews):
    def card_cell(cid):
        card = cards[cid]
        name = markdown_text(card["title"])
        full = previews[cid]["full"].resolve().as_posix()
        thumbnail = previews[cid]["thumbnail"].resolve().as_posix()
        draft = " · draft" if "draft" in card.get("tags", []) else ""
        return f'**[{name} · #{cid}](<{full}>)**{draft}<br>![{name}](<{thumbnail}>)'

    lines = [f"**{markdown_text(title)}**", "",
             "Превью — текущие карты. Идеи — предложения для обсуждения и плейтеста.", "",
             "| Card 1 | Card 2 | Synergy Idea |", "|---|---|---|"]
    for number, pair in enumerate(pairs, 1):
        label = "Синергия" if pair["kind"] == "synergy" else "Контрсвязка"
        left, right = pair["cards"]
        lines.append(f'| {card_cell(left)} | {card_cell(right)} | '
                     f'**{number}. {label}**<br>{markdown_text(pair["idea"])} |')
    return "\n".join(lines) + "\n"


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("count must be positive")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)
    listing = subparsers.add_parser("list", help="List candidates from current js/cards.js as JSON")
    listing.add_argument("--all", action="store_true", help="Also show excluded cards with reasons")
    rendering = subparsers.add_parser("render", help="Generate card images and print a Markdown table for chat")
    rendering.add_argument("input", type=Path, help="JSON file containing card ID pairs and draft ideas")
    rendering.add_argument("--output-dir", type=Path, help="Preview directory (default: input stem + _previews)")
    rendering.add_argument("--count", type=positive_int, help="Require exactly N pair examples")
    args = parser.parse_args()
    try:
        cards = load_cards()
        if args.command == "list":
            print(json.dumps(candidate_catalog(cards, args.all), ensure_ascii=False, indent=2))
            return
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        title, pairs = validate_pairs(data, cards, args.count)
        preview_dir = (args.output_dir or args.input.with_name(args.input.stem + "_previews")).resolve()
        if preview_dir.exists() and (not preview_dir.is_dir() or any(preview_dir.iterdir())):
            raise ValueError(f"Output already exists: {preview_dir}. Choose a new output directory.")
        preview_dir.mkdir(parents=True, exist_ok=True)
        ids = dict.fromkeys(cid for pair in pairs for cid in pair["cards"])
        previews = render_previews(ids, preview_dir)
        print(build_markdown(title, pairs, cards, previews))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
