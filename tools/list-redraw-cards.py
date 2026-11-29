#!/usr/bin/env python3
"""Вывести текущую очередь перерисовки арта с локального сервера картотеки (node server/server.js)."""

import json
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def load_redraw_ids(base="http://localhost:8787"):
    with urlopen(Request(f"{base}/api/art-status"), timeout=10) as response:
        statuses = json.load(response)
    if not isinstance(statuses, dict):
        raise ValueError("Сервер вернул неожиданный формат статусов")
    return {id_ for id_, status in statuses.items() if status == "requires_redraw"}


def load_card_titles():
    js = (
        "const fs = require('node:fs');"
        "const src = fs.readFileSync('js/cards.js', 'utf8');"
        "const cards = new Function(src + ';return CARDS;')();"
        "process.stdout.write(JSON.stringify(cards.map(({ id, title }) => ({ id, title }))));"
    )
    result = subprocess.run(
        ["node", "-e", js], cwd=ROOT, capture_output=True,
        encoding="utf-8", check=True, timeout=10,
    )
    return json.loads(result.stdout)


def main():
    try:
        redraw_ids = load_redraw_ids()
        cards = [card for card in load_card_titles() if str(card["id"]) in redraw_ids]
    except HTTPError as error:
        raise SystemExit(f"Не удалось прочитать очередь REDRAW: сервер вернул HTTP {error.code}") from None
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Не удалось получить очередь REDRAW: {error}") from None

    print(f"Карт на перерисовку: {len(cards)}")
    for card in sorted(cards, key=lambda card: card["id"]):
        print(f"#{card['id']} — {card['title']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
