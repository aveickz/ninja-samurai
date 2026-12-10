"""Run with: python -m unittest discover -s tools -p test_combinations.py"""

import base64
import importlib.util
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path


SPEC = importlib.util.spec_from_file_location(
    "combinations", Path(__file__).with_name("build-combinations.py")
)
combinations = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(combinations)


def card(cid, group="action", **overrides):
    result = {
        "id": cid, "title": f"Карта {cid}", "group": group, "types": [group],
        "desc": "Возьмите две карты из колоды.", "icons": [], "tags": [],
    }
    result.update(overrides)
    return result


def pair(first=1, second=2, **overrides):
    return {"cards": [first, second], "idea": "Новая связь двух карт.", **overrides}


class CombinationsTests(unittest.TestCase):
    def setUp(self):
        self.cards = {1: card(1), 2: card(2, "stance"), 3: card(3, "intervention")}

    def test_loads_javascript_not_just_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "js").mkdir()
            (root / "js" / "cards.js").write_text(
                '// comments and trailing commas are legal JavaScript\n'
                'const CARDS = [{id: 42, title: "Тест", desc: "{союзник}",},];\n'
                'CARDS.forEach(c => c.tags = []);', encoding="utf-8",
            )
            loaded = combinations.load_cards(root)
            self.assertEqual(loaded[42]["desc"], "{союзник}")
            self.assertEqual(loaded[42]["tags"], [])

    def test_accepted_pair_shapes_and_active_first(self):
        _, rows = combinations.validate_pairs(
            [pair(2, 1), pair(1, 3, kind="counter")], self.cards, expected_count=2,
        )
        self.assertEqual(rows[0]["cards"], [1, 2])
        self.assertEqual(rows[1]["kind"], "counter")

    def test_excluded_types_also_reject_hybrids(self):
        for prohibited in combinations.EXCLUDED_TYPES:
            for field in ("types", "group"):
                with self.subTest(prohibited=prohibited, field=field):
                    changed = {field: ["action", prohibited] if field == "types" else prohibited}
                    cards = {**self.cards, 1: card(1, **changed)}
                    with self.assertRaisesRegex(ValueError, "excluded type"):
                        combinations.validate_pairs([pair()], cards)

    def test_trash_and_standalone_defense_rejected(self):
        for changed in (card(1, tags=["trash", "toPrint"]), card(1, "defense")):
            with self.subTest(card=changed):
                with self.assertRaises(ValueError):
                    combinations.validate_pairs([pair()], {**self.cards, 1: changed})

    def test_context_and_alternatives_rejected(self):
        changes = [{"icons": [icon]} for icon in combinations.CONTEXT_ICONS]
        changes += [
            {"iconsOr": ["dmg1"]},
            {"desc": "Взять карту -ИЛИ- вылечиться."},
            {"desc": "Draw - OR - heal."},
            {"desc": "Если у вас одна жизнь, возьмите карту."},
            {"desc": "В стойке Лотоса возьмите карту."},
            {"desc": "Атакуя сложность 1, вы наносите на 1 рану больше."},
            {"desc": "Возьмите карту за каждый недостающий жетон жизни."},
            {"desc": "Либо возьмите карты, либо получите победное очко."},
            {"desc": "TODO: оформить описание."},
            {"desc": ""},
        ]
        for changed in changes:
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    combinations.validate_pairs([pair()], {**self.cards, 1: card(1, **changed)})

    def test_normal_single_effect_timing_and_complete_draft_allowed(self):
        passive = card(2, "stance", tags=["draft"],
                       desc="Всякий раз, когда вы берёте карты из колоды, берите на одну больше.")
        _, rows = combinations.validate_pairs([pair()], {**self.cards, 2: passive})
        self.assertEqual(len(rows), 1)

    def test_unmarked_reference_blocks_both_endpoints(self):
        cards = {
            1: card(1, title="Рассеивание", desc="Снимите Щит с выбранного игрока."),
            2: card(2, "effect", title="Щит", desc="Метательные атаки по вам не проходят."),
            3: card(3, title="Посылка"),
        }
        registry = combinations.scan_existing_links(cards)
        self.assertEqual(set(registry["linked_card_ids"]), {1, 2})
        self.assertEqual([c["id"] for c in combinations.candidate_catalog(cards)], [3])
        for ids in ((1, 3), (3, 2)):
            with self.assertRaisesRegex(ValueError, "existing named-card"):
                combinations.validate_pairs([pair(*ids)], cards)

    def test_declined_names_and_comparison_references_are_scanned(self):
        cards = {
            1: card(1, title="Кислотный взрыв", desc="Под аурой Бочки зловония отравите врагов."),
            2: card(2, "aura", title="Бочка зловония"),
            3: card(3, "aura", title="Присяга", desc="Примите атаку как Подвиг."),
            4: card(4, "intervention", title="Подвиг"),
            5: card(5, title="Промывание", desc="Избавьтесь от Пыли в глазах."),
            6: card(6, "effect", title="Пыль в глаза"),
            7: card(7, title="Пир", desc="В паре с Травяным сбором вылечите союзников."),
            8: card(8, title="Травяной сбор"),
            9: card(9, title="Прикрытие", desc="Помогите игроку под Беззащитностью."),
            10: card(10, "effect", title="Беззащитность"),
        }
        registry = combinations.scan_existing_links(cards)
        self.assertEqual(set(registry["linked_card_ids"]), set(cards))
        self.assertEqual({(ref["source_id"], tuple(ref["target_ids"]))
                          for ref in registry["references"]},
                         {(1, (2,)), (3, (4,)), (5, (6,)), (7, (8,)), (9, (10,))})

    def test_generic_type_words_do_not_create_named_links(self):
        cards = {
            1: card(1, title="Приказ", desc="Сбросьте карту защиты."),
            2: card(2, "defense", title="Защита"),
        }
        self.assertEqual(combinations.scan_existing_links(cards)["linked_card_ids"], [])
        cards[1]["desc"] = "Сбросьте карту «Защита»."
        self.assertEqual(set(combinations.scan_existing_links(cards)["linked_card_ids"]), {1, 2})

    def test_longest_name_wins_over_embedded_short_name(self):
        cards = {
            1: card(1, "aura", title="Сеть"),
            2: card(2, "aura", title="Подпольная сеть"),
            3: card(3, title="Разрыв", desc="Сбросьте Подпольную сеть."),
        }
        registry = combinations.scan_existing_links(cards)
        self.assertEqual(set(registry["linked_card_ids"]), {2, 3})
        self.assertEqual(len(registry["references"]), 1)

    def test_self_references_trash_and_same_title_variants(self):
        cards = {
            1: card(1, title="Катана", desc="Катана возвращается в руку."),
            2: card(2, title="Катана", desc="Катана возвращается в руку."),
            3: card(3, title="Сборщик", desc="Сбросьте Катану."),
        }
        registry = combinations.scan_existing_links(cards)
        self.assertEqual(set(registry["linked_card_ids"]), {1, 2, 3})
        self.assertEqual(registry["references"][0]["target_ids"], [1, 2])
        cards[3]["tags"] = ["trash"]
        self.assertEqual(combinations.scan_existing_links(cards)["linked_card_ids"], [])

    def test_persistent_hybrid_cannot_make_passive_pair_active(self):
        cards = {**self.cards, 3: card(3, "aura", types=["aura", "intervention"])}
        self.assertEqual(combinations.card_kind(cards[3]), "passive")
        with self.assertRaisesRegex(ValueError, "passive \\+ passive"):
            combinations.validate_pairs([pair(2, 3)], cards)

    def test_ids_cardinality_and_duplicate_validation(self):
        invalid = [
            [pair(1, 1)], [pair(1, 99999)], [pair(True, 2)],
            [{"cards": [1], "idea": "X"}],
            [{"cards": [1, 2, 3], "idea": "X"}],
            [pair(), pair(2, 1)], [pair(idea="  ")], [pair(kind="other")],
            [pair(summary=123)], [pair(summary="  ")],
        ]
        for rows in invalid:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    combinations.validate_pairs(rows, self.cards)
        with self.assertRaisesRegex(ValueError, "Expected 5 pairs"):
            combinations.validate_pairs([pair()], self.cards, expected_count=5)

    def test_markdown_contains_report_link_and_text_only_summary(self):
        _, pairs = combinations.validate_pairs(
            [pair(idea="Полное предложение и длинное объяснение.",
                  summary="Коротко | без картинок.")], self.cards,
        )
        report = Path(tempfile.gettempdir()) / "combinations report" / "index.html"
        output = combinations.build_markdown(pairs, self.cards, report)
        self.assertIn("| Card 1 | Card 2 | Synergy Idea |", output)
        self.assertIn(report.resolve().as_posix(), output)
        self.assertIn("Коротко \\| без картинок.", output)
        self.assertNotIn("![", output)
        self.assertNotIn("<img", output)
        self.assertNotIn("Полное предложение", output)

    def test_summary_is_short_single_line_with_old_input_fallback(self):
        _, pairs = combinations.validate_pairs(
            [pair(idea="Старая идея.\nОбъяснение для HTML.")], self.cards,
        )
        self.assertEqual(pairs[0]["summary"], "Старая идея.")
        _, pairs = combinations.validate_pairs(
            [pair(summary="  Короткая\nсвязь.  " + "длинное объяснение " * 30)], self.cards,
        )
        self.assertLessEqual(len(pairs[0]["summary"]), 160)
        self.assertNotIn("\n", pairs[0]["summary"])
        self.assertTrue(pairs[0]["summary"].endswith("…"))

    def test_html_embeds_images_and_escapes_full_proposals(self):
        class ReportParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.images = []
                self.scripts = 0

            def handle_starttag(self, tag, attrs):
                if tag == "img":
                    self.images.append(dict(attrs)["src"])
                if tag == "script":
                    self.scripts += 1

        title, pairs = combinations.validate_pairs(
            {"title": "Тест <b>заголовка</b>",
             "pairs": [pair(idea="Текст | с разделителем\n<script>не разметка</script>")]}, self.cards,
        )
        pixel = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jwV0AAAAASUVORK5CYII="
        )
        with tempfile.TemporaryDirectory() as directory:
            previews = {}
            for cid in (1, 2):
                previews[cid] = Path(directory) / f"{cid}.png"
                previews[cid].write_bytes(pixel)
            output = combinations.build_html(title, pairs, self.cards, previews)
        parsed = ReportParser()
        parsed.feed(output)
        self.assertEqual(len(parsed.images), 2)
        for source in parsed.images:
            self.assertTrue(source.startswith("data:image/png;base64,"))
            self.assertEqual(base64.b64decode(source.split(",", 1)[1]), pixel)
        self.assertEqual(parsed.scripts, 0)
        self.assertIn("&lt;script&gt;не разметка&lt;/script&gt;", output)
        self.assertIn("&lt;b&gt;заголовка&lt;/b&gt;", output)
        self.assertNotIn('src="http', output)


if __name__ == "__main__":
    unittest.main()
