#!/usr/bin/env python3
"""Show candidate art in the actual card frame without changing the deck.

    python tools/cardimg-frame-preview.py 91 --sheet options.png --out framed.png
    python tools/cardimg-frame-preview.py 91 --art a.png b.png c.png d.png --out framed.png

Requires Pillow, Playwright and installed Chrome. Uses local jQuery and blocks
network requests. The sheet, cropped art, individual cards and layout measurements
remain separate so the framed preview is never used as a generation reference.
"""

import argparse
import base64
import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
JQUERY_URL = "https://cdnjs.cloudflare.com/ajax/libs/jquery/3.7.1/jquery.min.js"
CARD_SELECTOR = ".card-item:not(.card--hidden) .card"


def crop_art(image, top, bottom):
    image = image.convert("RGB")
    return image.crop((0, round(image.height * top), image.width,
                       round(image.height * (1 - bottom))))


def prepare_art(args):
    if args.sheet:
        with Image.open(args.sheet) as source:
            width, height = source.size
            # A central gutter may be excluded without cropping the outer edges.
            gap = args.gutter
            left, right = (width - gap) // 2, (width + gap) // 2
            upper, lower = (height - gap) // 2, (height + gap) // 2
            if min(left, width - right, upper, height - lower) < 16:
                raise ValueError("The sheet or its gutter leaves no usable panels")
            boxes = [(0, 0, left, upper), (right, 0, width, upper),
                     (0, lower, left, height), (right, lower, width, height)]
            return [crop_art(source.crop(box), args.crop_top, args.crop_bottom)
                    for box in boxes]
    result = []
    for path in args.art:
        with Image.open(path) as source:
            result.append(crop_art(source, args.crop_top, args.crop_bottom))
    return result


def render_cards(cid, lang, art, destinations, record=None):
    def local_assets(route):
        url = route.request.url
        if url == JQUERY_URL:
            route.fulfill(path=str(ROOT / "tools/vendor/jquery-3.7.1.min.js"),
                          content_type="application/javascript")
        elif url.startswith(("http://", "https://")):
            route.abort()
        else:
            route.continue_()

    measurements = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=str(CHROME))
        context = browser.new_context(viewport={"width": 600, "height": 600},
                                      device_scale_factor=2)
        context.route("**/*", local_assets)
        if record is not None:
            data = io.BytesIO()
            art[0].save(data, "PNG")
            preview_record = {"tags": [], "icons": [], "qty": 1, **record, "id": cid,
                              "art": "pending", "img": "data:image/png;base64,"
                              + base64.b64encode(data.getvalue()).decode("ascii")}
            # Registered before jQuery: the temporary record is in memory before
            # its DOM-ready callback builds the card. The source deck stays intact.
            context.add_init_script("""document.addEventListener('DOMContentLoaded', () => {
                const card = %s;
                const index = CARDS.findIndex(existing => existing.id === card.id);
                if (index >= 0) Object.assign(CARDS[index], card);
                else CARDS.push(card);
            }, {once: true});""" % json.dumps(preview_record))
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        url = (ROOT / "app.html").as_uri() + f"?embed={cid}&lang={lang}"
        page.goto(url, wait_until="load")
        card = page.locator(CARD_SELECTOR)
        card.wait_for(state="visible")
        if card.count() != 1:
            raise RuntimeError(f"Expected exactly one visible card for ID {cid}")
        page.add_style_tag(content=".card-item, .card { transition: none !important; }")
        page.wait_for_function("""() => document.fonts.status === 'loaded'
            && [...document.querySelectorAll('.card-item:not(.card--hidden) .card img')]
                .every(image => image.complete && image.naturalWidth > 0)""")
        for index, (candidate, destination) in enumerate(zip(art, destinations), 1):
            data = io.BytesIO()
            candidate.save(data, "PNG")
            source = "data:image/png;base64," + base64.b64encode(data.getvalue()).decode("ascii")
            page.evaluate("""async ({source, lang}) => {
                const image = document.querySelector('.card-item:not(.card--hidden) .card-art');
                image.src = source;
                await image.decode();
                window.CardLang.set(lang);
                await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            }""", {"source": source, "lang": lang})
            if errors:
                raise RuntimeError("Card rendering failed: " + "; ".join(errors))
            detail = card.evaluate("""card => {
                const art = card.querySelector('.card-art').getBoundingClientRect();
                const description = card.querySelector('.card-desc-wrap');
                const title = card.querySelector('.card-title').textContent;
                const top = description ? description.getBoundingClientRect().top : art.bottom;
                return {
                    title,
                    title_color: getComputedStyle(card.querySelector('.card-title-wrap')).backgroundColor,
                    description: description ? description.textContent.trim() : '',
                    visible_art_fraction: Math.max(0, Math.min(1, (top - art.top) / art.height)),
                    image_loaded: card.querySelector('.card-art').naturalWidth > 0
                };
            }""")
            if not detail["image_loaded"]:
                raise RuntimeError(f"Candidate {index} did not load")
            card.screenshot(path=str(destination), animations="disabled")
            measurements.append({"option": index, "card": str(destination), **detail})
        browser.close()
    return measurements


def contact_sheet(paths, destination):
    cards = []
    for path in paths:
        with Image.open(path) as image:
            cards.append(image.convert("RGB"))
    width = max(card.width for card in cards)
    height = max(card.height for card in cards)
    columns = min(2, len(cards))
    rows = math.ceil(len(cards) / columns)
    padding, label_height = 28, 44
    sheet = Image.new("RGB", (columns * width + (columns + 1) * padding,
                             rows * (height + label_height) + (rows + 1) * padding),
                      "#eeedf2")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 26)
    for index, card in enumerate(cards):
        x = padding + (index % columns) * (width + padding)
        y = padding + (index // columns) * (height + label_height + padding)
        draw.text((x, y), str(index + 1), font=font, fill="#403453")
        sheet.paste(card, (x, y + label_height))
    sheet.save(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", type=int, help="Existing card ID from js/cards.js")
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--sheet", type=Path, help="Text-free 2x2 prototype sheet")
    sources.add_argument("--art", type=Path, nargs="+", help="One or more art files")
    parser.add_argument("--out", type=Path, required=True, help="New PNG contact sheet")
    parser.add_argument("--lang", choices=("ru", "en"), default="ru")
    parser.add_argument("--card-json", type=Path,
                        help="Temporary complete card record, e.g. for a new card")
    parser.add_argument("--gutter", type=int, default=0, help="Central gutter in source pixels")
    parser.add_argument("--crop-top", type=float, default=0, help="Fraction of each panel to trim")
    parser.add_argument("--crop-bottom", type=float, default=0, help="Fraction of each panel to trim")
    args = parser.parse_args()
    if (args.gutter < 0 or not 0 <= args.crop_top < 1
            or not 0 <= args.crop_bottom < 1 or args.crop_top + args.crop_bottom >= 1):
        parser.error("Invalid gutter or crop fractions")
    args.out = args.out.resolve()
    if args.out.suffix.lower() != ".png":
        parser.error("--out must name a PNG file")
    art = prepare_art(args)
    if not art:
        parser.error("At least one candidate is required")
    record = None
    if args.card_json:
        record = json.loads(args.card_json.read_text(encoding="utf-8-sig"))
        if not isinstance(record, dict) or not all(key in record for key in ("title", "group", "types")):
            parser.error("--card-json requires an object with title, group and types")
    art_paths = [args.out.with_name(f"{args.out.stem}-{n:02d}-art.png")
                 for n in range(1, len(art) + 1)]
    card_paths = [args.out.with_name(f"{args.out.stem}-{n:02d}-card.png")
                  for n in range(1, len(art) + 1)]
    metadata = args.out.with_suffix(".json")
    for path in [args.out, metadata, *art_paths, *card_paths]:
        if path.exists():
            parser.error(f"Output already exists; choose a new --out name: {path}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for candidate, path in zip(art, art_paths):
        candidate.save(path)
    details = render_cards(args.id, args.lang, art, card_paths, record)
    contact_sheet(card_paths, args.out)
    metadata.write_text(json.dumps({"id": args.id, "lang": args.lang,
                                   "art": [str(path) for path in art_paths],
                                   "options": details}, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print(args.out)


if __name__ == "__main__":
    main()
