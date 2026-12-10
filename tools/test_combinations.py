"""Run with: python -m unittest discover -s tools -p test_combinations.py"""

import importlib.util
import tempfile
import unittest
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
        ]
        for rows in invalid:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    combinations.validate_pairs(rows, self.cards)
        with self.assertRaisesRegex(ValueError, "Expected 5 pairs"):
            combinations.validate_pairs([pair()], self.cards, expected_count=5)

    def test_markdown_contains_local_images_and_literal_idea(self):
        title, pairs = combinations.validate_pairs(
            [pair(idea="Текст | с разделителем\n<script>не разметка</script>")], self.cards,
        )
        directory = Path(tempfile.gettempdir()) / "combinations preview"
        previews = {cid: {"full": directory / f"{cid}.png",
                          "thumbnail": directory / f"{cid}.webp"} for cid in (1, 2)}
        output = combinations.build_markdown(title, pairs, self.cards, previews)
        self.assertIn("| Card 1 | Card 2 | Synergy Idea |", output)
        self.assertEqual(output.count("!["), 2)
        self.assertIn((directory / "1.webp").resolve().as_posix(), output)
        self.assertIn("\\| с разделителем<br>&lt;script&gt;", output)
        self.assertNotIn("<script>", output)
        self.assertNotIn(".html", output)


if __name__ == "__main__":
    unittest.main()
