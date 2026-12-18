"""Unit tests for sim.py.

Run with:
    py -3 -m unittest simulations/engine/test_sim.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import sim  # noqa: E402
import card_rules as cr  # noqa: E402

CDB = sim.cards_db()

# A few well-known card ids used across tests (verified against
# simulations/data/cards.json — see card_rules.py's header note).
KATANA = 1
ARMOR = 5104
HORSEMAN = 58
PARRY = 48
MAGATAMA = 118
SNAKEBITE = 93
BOKKEN = 4  # complexity1 dmg0 weapon, harmless for setup attacks
SHUKO = 2          # Ushiwaka's favourite weapon: complexity1 dmg2
KANABO = 3         # complexity1 dmg3
NAGINATA = 28      # complexity_any dmg2, not thrown
SHURIKEN = 32      # ranged dmg1 (thrown)
BEAR_TRAP = 43     # trap
KILLERS_MARK = 91  # effect
STITCHES = 107     # action
SEPPUKU = 108      # action
WAKIZASHI = 8      # weapon, may modify a Katana attack only
SHIELD = cr.SHIELD_EFFECT_ID
SHIELDBREAKER = cr.SHIELDBREAKER_INTERVENTION_ID


class SimTestCase(unittest.TestCase):
    def setUp(self):
        fd, path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        os.unlink(path)  # sqlite creates it fresh
        self.db_path = path
        self.conn = sim.connect(self.db_path)

    def tearDown(self):
        self.conn.close()
        try:
            os.unlink(self.db_path)
        except OSError:
            pass

    # -- helpers -------------------------------------------------------

    def new_game(self, seed=1, players=4, max_turns=10, include_drafts=False):
        cur = self.conn.execute("INSERT INTO games (created_at, state_json) VALUES (?, ?)", (sim.now_iso(), "{}"))
        gid = cur.lastrowid
        self.conn.commit()
        state = sim.new_game_state(seed, players, max_turns, include_drafts, CDB)
        state["game_id"] = gid
        ctx = sim.Ctx(state, CDB)
        ctx.log("game_start", f"Game {gid} starts", data={"seed": seed, "players_n": players, "max_turns": max_turns})
        ctx.log("turn_start", f"Turn 1: {sim.player_label(state, 0)}", actor=0)
        sim.check_consistency(state)
        sim.save_game(self.conn, state, ctx.events, ctx.messages)
        return gid

    def strip_reactivity(self, state, seats, keep=()):
        """Remove intervention/defense-capable cards from the given seats'
        hands, for deterministic reactor pruning in tests."""
        keep = set(keep)
        for seat in seats:
            p = sim.find_player(state, seat)
            for uid in list(p["hand"]):
                if uid in keep:
                    continue
                c = sim.card_of(CDB, uid)
                if ("intervention" in c["types"] or "defense" in c["types"]
                        or "as an Intervention" in (c.get("text") or "")
                        or "{Polearm}" in (c.get("text") or "")):
                    sim.move_uid(state, uid, "discard")

    def avoid_hanzo(self, state, seat):
        """Hanzo can always block with any weapon in hand, so a 'nothing to
        defend with' test must not land on him."""
        p = sim.find_player(state, seat)
        if p["character"] == cr.HANZO_CHARACTER_ID:
            safe = CDB.get(cr.MANASE_CHARACTER_ID)
            p["character"] = safe["id"]
            p["hp"] = safe["hp"]
            p["max_hp"] = safe["hp"]

    def avoid_reactive_characters(self, state):
        """Hanzo (blocks with any weapon) and Norio (blocks with a Polearm)
        can become reactors purely from their character text; swap them out
        table-wide for a fully deterministic 'nobody can react' test."""
        for p in state["players"]:
            if p["character"] in (cr.HANZO_CHARACTER_ID, cr.NORIO_CHARACTER_ID):
                safe = CDB.get(cr.MANASE_CHARACTER_ID)
                p["character"] = safe["id"]
                p["hp"] = safe["hp"]
                p["max_hp"] = safe["hp"]

    def load(self, gid):
        return sim.load_game(self.conn, gid)

    def give(self, state, seat, card_id):
        """Force a copy of `card_id` into seat's hand, from wherever it is."""
        uid = None
        for u in state["deck"]:
            if sim.card_id_of(u) == card_id:
                uid = u
                break
        if uid is None:
            for u in state["_all_uids"]:
                if sim.card_id_of(u) == card_id:
                    uid = u
                    break
        self.assertIsNotNone(uid, f"no card with id {card_id} exists")
        sim.move_uid(state, uid, "hand", seat=seat)
        return uid

    def ctx(self, state):
        return sim.Ctx(state, CDB)

    def save(self, ctx):
        sim.check_consistency(ctx.state)
        sim.save_game(self.conn, ctx.state, ctx.events, ctx.messages)

    # -- game creation ---------------------------------------------------

    def test_new_game_deals_and_stats(self):
        gid = self.new_game(seed=1, players=4, max_turns=10)
        state = self.load(gid)
        self.assertEqual(state["players_n"], 4)
        self.assertEqual(len(state["players"]), 4)
        for p in state["players"]:
            self.assertEqual(len(p["hand"]), sim.STARTING_HAND)
            self.assertEqual(p["vp"], sim.STARTING_VP)
            char = CDB.get(p["character"])
            self.assertEqual(p["hp"], char["hp"])
            self.assertEqual(p["max_hp"], char["hp"])
        self.assertEqual(state["players"][0]["faction"], "samurai")
        self.assertEqual(state["players"][1]["faction"], "ninja")
        self.assertTrue(state["players"][0]["first"])

        deck_eligible = 0
        for c in CDB.by_id.values():
            if c["group"] in ("role", "character"):
                continue
            tags = c.get("tags") or []
            if "trash" in tags or "draft" in tags:
                continue
            deck_eligible += c["qty"]
        self.assertEqual(len(state["deck"]), deck_eligible - 4 * sim.STARTING_HAND)

    def test_same_seed_identical_deck_order(self):
        s1 = sim.new_game_state(42, 4, 10, False, CDB)
        s2 = sim.new_game_state(42, 4, 10, False, CDB)
        self.assertEqual(s1["deck"], s2["deck"])
        self.assertEqual([p["character"] for p in s1["players"]], [p["character"] for p in s2["players"]])
        self.assertEqual([p["hand"] for p in s1["players"]], [p["hand"] for p in s2["players"]])

    def test_clan_warrior_has_eight_weapons_per_faction(self):
        state = sim.new_game_state(42, 4, 10, True, CDB)
        cards = [sim.card_of(CDB, uid) for uid in state["_all_uids"]]
        for faction, names in (("Samurai", ("Katana", "Wakizashi")),
                               ("Ninja", ("Kunai", "Shuriken"))):
            with self.subTest(faction=faction):
                matches = [c for c in cards if c["group"] == "weapon" and c["name"] in names]
                self.assertEqual(len(matches), 8)

    def test_plain_and_poisoned_weapon_counts(self):
        state = sim.new_game_state(42, 4, 10, False, CDB)
        cards = [sim.card_of(CDB, uid) for uid in state["_all_uids"]]
        counts = {
            "War Fan": (2, 1), "Sai": (2, 0), "Yari": (2, 1),
            "Shuriken": (3, 2), "Daikyu": (2, 1), "Kunai": (2, 1),
        }
        for name, (plain, poisoned) in counts.items():
            with self.subTest(weapon=name):
                copies = [c for c in cards if c["name"] == name]
                self.assertEqual(len(copies), plain + poisoned)
                self.assertEqual(sum("poison" in c["tags"] for c in copies), poisoned)
                for card in copies:
                    for icons in (card["icons"], card["icons_or"]):
                        if icons:
                            self.assertEqual("poison" in icons, "poison" in card["tags"])

    # -- plan validation ---------------------------------------------------

    def test_validate_rejects_card_not_in_hand(self):
        gid = self.new_game(seed=2)
        state = self.load(gid)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": "c9999-1", "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_validate_rejects_attack_on_dead_or_self(self):
        gid = self.new_game(seed=3)
        state = self.load(gid)
        uid = self.give(state, 0, KATANA)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": uid, "target": 0}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

        state["players"][1]["alive"] = False
        plan2 = {"steps": [{"do": "attack", "mode": "main", "card": uid, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan2)

    def test_sai_defends_and_has_one_unpoisoned_attack_mode(self):
        state = self.load(self.new_game(seed=4))
        self.avoid_hanzo(state, 0)
        self.strip_reactivity(state, [0])
        self.assertFalse(sim.can_defend(CDB, state, 0))
        sai = self.give(state, 0, 18)
        self.assertTrue(sim.can_defend(CDB, state, 0))
        attack = sim.compute_baseline(CDB, state, 0, 1, sai, "main", None)
        self.assertEqual(attack["handles"], 1)
        self.assertEqual(attack["dmg_base"], 2)
        self.assertFalse(attack["thrown"])
        self.assertFalse(attack["poisoned"])
        alternate = {"do": "attack", "mode": "or", "card": sai, "target": 1}
        with self.assertRaisesRegex(sim.ValidationError, "has no 'or' mode"):
            sim.validate_plan(CDB, state, 0, {"steps": [alternate]})

    def test_saihai_cannot_be_used_as_a_direct_attack(self):
        state = self.load(self.new_game(seed=4))
        weapon = self.give(state, 0, 321)
        modifier = self.give(state, 0, cr.HACHIMAKI_MODIFIER_ID)
        for attached_modifier in (None, modifier):
            with self.subTest(modifier=attached_modifier):
                attack = {"do": "attack", "mode": "main", "card": weapon, "target": 1}
                if attached_modifier:
                    attack["modifier"] = attached_modifier
                with self.assertRaisesRegex(sim.ValidationError, "no direct attack"):
                    sim.validate_plan(CDB, state, 0, {"steps": [attack]})
                with self.assertRaisesRegex(sim.ValidationError, "no direct attack"):
                    sim.compute_baseline(CDB, state, 0, 1, weapon, "main", attached_modifier)

    def test_traitors_dagger_requires_a_ninja(self):
        state = self.load(self.new_game(seed=4))
        dagger = self.give(state, 0, cr.TRAITORS_DAGGER_WEAPON_ID)
        plan = {"steps": [{"do": "attack", "card": dagger, "target": 1}]}
        with self.assertRaisesRegex(sim.ValidationError, "only Ninja"):
            sim.validate_plan(CDB, state, 0, plan)

        sim.find_player(state, 0)["faction"] = "ninja"
        self.assertTrue(sim.validate_plan(CDB, state, 0, plan))
        attack = sim.compute_baseline(CDB, state, 0, 1, dagger, "main", None)
        self.assertTrue(attack["undefendable"])
        self.assertTrue(attack["ignores_traps"])

    def test_kaburaya_boosts_each_attack_while_on_target(self):
        state = self.load(self.new_game(seed=4))
        weapon = self.give(state, 0, NAGINATA)
        kaburaya = self.give(state, 0, cr.KABURAYA_EFFECT_ID)

        def attack_power():
            return sim.compute_baseline(CDB, state, 0, 1, weapon, "main", None)["power"]

        base = attack_power()
        sim.move_uid(state, kaburaya, "effects", seat=1)
        self.assertEqual(attack_power(), base + 1)

        sim.find_player(state, 0)["character"] = cr.HANZO_CHARACTER_ID
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [{"do": "attack", "mode": "bare", "target": 1}]})
        self.assertEqual(ctx.state["pending"]["baseline"]["power"], 2)
        self.assertIn(kaburaya, sim.find_player(state, 1)["effects"])

        sim.move_uid(state, kaburaya, "discard")
        self.assertEqual(attack_power(), base)

    def test_horseman_bonus_uses_printed_weapon_complexity(self):
        state = self.load(self.new_game(seed=4))
        stance = self.give(state, 0, cr.HORSEMAN_STANCE_ID)
        first = self.give(state, 0, BOKKEN)
        second = self.give(state, 0, cr.TRAITORS_DAGGER_WEAPON_ID)
        sim.move_uid(state, stance, "stance", seat=0)
        low = sim.compute_baseline(CDB, state, 0, 1, first, "main", None)
        high = sim.compute_baseline(CDB, state, 0, 1, second, "main", None)
        self.assertEqual(low["power"], low["dmg_base"])
        self.assertEqual(high["power"], high["dmg_base"] + 1)
        self.assertEqual(high["handles"], 3)

    def test_tanegashima_spends_two_attempts_and_excludes_ally_defense(self):
        state = self.load(self.new_game(seed=4))
        gun = self.give(state, 0, cr.TANEGASHIMA_WEAPON_ID)
        parry = self.give(state, 1, PARRY)
        block = self.give(state, 3, 56)
        shooter = sim.find_player(state, 0)
        plan = {"steps": [{"do": "attack", "card": gun, "target": 1}]}

        shooter["attacks_used"] = sim.player_attacks_max(CDB, state, 0) - 1
        with self.assertRaisesRegex(sim.ValidationError, "this costs 2"):
            sim.validate_plan(CDB, state, 0, plan)
        shooter["attacks_used"] = 0

        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, plan)
        with self.assertRaisesRegex(sim.ValidationError, "cannot defend against Tanegashima"):
            sim.validate_reaction(CDB, ctx.state, 3, {"action": "intervene", "cards": [block]})
        sim.apply_reaction(ctx, 1, {"action": "defend", "cards": [parry]})
        hints = sim.build_pending_view(CDB, ctx.state)["referee_hints"]
        self.assertTrue(any("still takes 1 wound" in hint for hint in hints))
        for seat in list(ctx.state["pending"]["reactors_pending"]):
            sim.apply_reaction(ctx, seat, {"action": "pass"})
        sim.apply_resolve(ctx, [{"op": "damage", "seat": 1, "n": 1, "source": "attack", "by": 0}])
        self.assertEqual(sim.find_player(ctx.state, 0)["attacks_used"], 2)

    def test_validate_rejects_third_attack(self):
        gid = self.new_game(seed=4)
        state = self.load(gid)
        plan = {"steps": [
            {"do": "attack", "mode": "bare", "target": 1},
            {"do": "attack", "mode": "bare", "target": 2},
            {"do": "attack", "mode": "bare", "target": 3},
        ]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_validate_rejects_complexity_mismatch(self):
        gid = self.new_game(seed=5)
        state = self.load(gid)
        uid = self.give(state, 0, KATANA)  # complexity1
        armor_uid = self.give(state, 1, ARMOR)
        state["players"][1]["effects"].append(armor_uid)
        # target complexity is now 2; Katana only handles 1
        plan = {"steps": [{"do": "attack", "mode": "main", "card": uid, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_shoguns_wrath_requires_a_samurai_and_katana(self):
        state = self.load(self.new_game(seed=5, include_drafts=True))
        katana = self.give(state, 0, KATANA)
        other_weapon = self.give(state, 0, BOKKEN)
        modifier = self.give(state, 0, cr.SHOGUN_WRATH_MODIFIER_ID)
        attack = {"do": "attack", "mode": "main", "target": 1, "modifier": modifier}

        with self.assertRaisesRegex(sim.ValidationError, "requires a Katana attack"):
            sim.validate_plan(CDB, state, 0, {"steps": [{**attack, "card": other_weapon}]})

        state["players"][0]["faction"] = "ninja"
        with self.assertRaisesRegex(sim.ValidationError, "requires a Samurai"):
            sim.validate_plan(CDB, state, 0, {"steps": [{**attack, "card": katana}]})

    def test_shoguns_wrath_kills_without_a_reaction(self):
        state = self.load(self.new_game(seed=5, include_drafts=True))
        weapon = self.give(state, 0, KATANA)
        modifier = self.give(state, 0, cr.SHOGUN_WRATH_MODIFIER_ID)
        armor = self.give(state, 1, ARMOR)
        trap = self.give(state, 1, BEAR_TRAP)
        sim.move_uid(state, armor, "effects", seat=1)
        sim.move_uid(state, trap, "trap", seat=1)
        self.give(state, 1, PARRY)
        self.give(state, 3, 1029)  # Shattered Steel would usually let this player intervene.
        vp_before = state["players"][0]["vp"]

        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [
            {"do": "attack", "mode": "main", "card": weapon, "modifier": modifier, "target": 1},
            {"do": "replan"},
        ]})
        pending = sim.build_pending_view(CDB, ctx.state)
        self.assertGreater(pending["attack"]["complexity"], 1)
        self.assertEqual(pending["reactors_all"], [])
        self.assertFalse(pending["attack"]["trap_may_fire"])
        self.assertTrue(pending["what_happens_if_undefended"]["lethal"])
        with self.assertRaisesRegex(sim.ValidationError, "must kill the target"):
            sim.apply_resolve(ctx, [{"op": "reject", "reason": "intervened"}])
        self.assertTrue(ctx.state["players"][1]["alive"])

        sim.apply_resolve(ctx, [{"op": "kill", "seat": 1, "by": 0}], uses_attack=False)
        self.assertFalse(ctx.state["players"][1]["alive"])
        self.assertEqual(ctx.state["players"][0]["vp"], vp_before + 1)
        self.assertEqual(ctx.state["players"][0]["attacks_used"], 1)
        self.assertIn(weapon, ctx.state["discard"])
        self.assertIn(modifier, ctx.state["discard"])

    # -- full attack loop --------------------------------------------------

    def test_full_attack_loop_with_defense_and_draws(self):
        gid = self.new_game(seed=6, players=4, max_turns=10)
        state = self.load(gid)
        weapon = self.give(state, 0, KATANA)
        parry_uid = self.give(state, 1, PARRY)
        self.strip_reactivity(state, [1], keep=[parry_uid])
        self.strip_reactivity(state, [2, 3])
        hand_before = {p["seat"]: len(p["hand"]) for p in state["players"]}

        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        st = sim.build_status(ctx.state)
        self.assertEqual(st["phase"], "react")
        self.assertIn(1, st["reactors"])

        sim.apply_reaction(ctx, 1, {"action": "defend", "cards": [parry_uid], "trap": None})
        st = sim.build_status(ctx.state)
        self.assertEqual(st["phase"], "resolve")

        sim.apply_resolve(ctx, [{"op": "note", "text": "blocked"}], uses_attack=True)
        st = sim.build_status(ctx.state)
        self.assertEqual(st["phase"], "plan")
        self.assertEqual(st["seat"], 1)
        self.assertEqual(ctx.state["turn"], 2)

        p0 = sim.find_player(ctx.state, 0)
        self.assertEqual(p0["attacks_used"], 1)
        # active player (seat 0) drew 3, opposing team (seats 1, 3) drew 1 each
        self.assertEqual(len(p0["hand"]), hand_before[0] - 1 + 3)
        p1 = sim.find_player(ctx.state, 1)
        p3 = sim.find_player(ctx.state, 3)
        self.assertEqual(len(p1["hand"]), hand_before[1] - 1 + 1)  # -Parry (blocked, discarded) +1 opposing draw
        self.assertEqual(len(p3["hand"]), hand_before[3] + 1)
        self.save(ctx)

    def test_auto_take_when_defender_has_nothing(self):
        gid = self.new_game(seed=7)
        state = self.load(gid)
        weapon = self.give(state, 0, BOKKEN)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        st = sim.build_status(ctx.state)
        self.assertEqual(st["phase"], "resolve")
        self.assertEqual(ctx.state["pending"]["reactions"]["1"]["action"], "take")

    # -- death / VP ----------------------------------------------------

    def test_death_vp_transfer_to_enemy_killer(self):
        gid = self.new_game(seed=8)
        state = self.load(gid)
        state["players"][1]["hp"] = 1
        ctx = self.ctx(state)
        sim.apply_op(ctx, {"op": "damage", "seat": 1, "n": 5, "source": "attack", "by": 0})
        p0 = sim.find_player(ctx.state, 0)
        p1 = sim.find_player(ctx.state, 1)
        self.assertFalse(p1["alive"])
        self.assertEqual(p1["vp"], sim.STARTING_VP - 1)
        self.assertEqual(p0["vp"], sim.STARTING_VP + 1)

    def test_death_ally_kill_goes_to_discard(self):
        gid = self.new_game(seed=9)
        state = self.load(gid)
        state["players"][1]["hp"] = 1
        ctx = self.ctx(state)
        # seat 3 is on the same faction as seat 1 (ninja) with 4 players (0,2 samurai / 1,3 ninja)
        sim.apply_op(ctx, {"op": "damage", "seat": 1, "n": 5, "source": "attack", "by": 3})
        p1 = sim.find_player(ctx.state, 1)
        p3 = sim.find_player(ctx.state, 3)
        self.assertFalse(p1["alive"])
        self.assertEqual(p1["vp"], sim.STARTING_VP - 1)
        self.assertEqual(p3["vp"], sim.STARTING_VP)  # no point for an ally kill

    def test_death_by_poison_goes_to_discard(self):
        gid = self.new_game(seed=10)
        state = self.load(gid)
        state["players"][1]["hp"] = 1
        ctx = self.ctx(state)
        sim.apply_op(ctx, {"op": "damage", "seat": 1, "n": 5, "source": "poison", "by": 0})
        p0 = sim.find_player(ctx.state, 0)
        p1 = sim.find_player(ctx.state, 1)
        self.assertFalse(p1["alive"])
        self.assertTrue(p1["poison_death"])
        self.assertFalse(p1["needs_recovery"])
        self.assertEqual(p0["vp"], sim.STARTING_VP)  # poison never awards a point

    def test_ninja_assassin_direct_kill_of_marked_enemy_transfers_two_vp(self):
        gid = self.new_game(seed=200)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        state["active"] = 1
        state["players"][0]["hp"] = 1
        stance = self.give(state, 1, cr.ASSASSIN_STANCE_ID)
        sim.move_uid(state, stance, "stance", seat=1)
        mark = self.give(state, 0, KILLERS_MARK)
        sim.move_uid(state, mark, "effects", seat=0)
        weapon = self.give(state, 1, KATANA)
        self.strip_reactivity(state, [0, 2, 3])
        ctx = self.ctx(state)
        sim.start_plan(ctx, 1, {"steps": [{"do": "attack", "card": weapon, "target": 0}]})
        sim.apply_resolve(ctx, [{"op": "damage", "seat": 0, "n": 5, "source": "attack", "by": 1}])
        self.assertEqual(state["players"][0]["vp"], sim.STARTING_VP - 2)
        self.assertEqual(state["players"][1]["vp"], sim.STARTING_VP + 2)
        self.assertIn(mark, state["discard"])
        death = next(event for event in ctx.events if event["kind"] == "death")
        self.assertEqual(death["data"]["vp_transferred"], 2)

    def test_marked_kill_bonus_does_not_apply_without_all_conditions(self):
        cases = [
            {"case": "samurai", "killer": 0, "target": 1},
            {"case": "no_assassin", "stance": False},
            {"case": "unmarked", "mark": False},
            {"case": "thrust", "source": "thrust"},
            {"case": "trap", "source": "trap"},
            {"case": "other_damage", "source": "other"},
            {"case": "poison", "source": "poison", "gain": 0},
            {"case": "ally", "target": 3, "gain": 0},
        ]
        for index, case in enumerate(cases):
            with self.subTest(case=case["case"]):
                state = self.load(self.new_game(seed=210 + index))
                killer = case.get("killer", 1)
                target = case.get("target", 0)
                state["players"][target]["hp"] = 1
                if case.get("stance", True):
                    uid = self.give(state, killer, cr.ASSASSIN_STANCE_ID)
                    sim.move_uid(state, uid, "stance", seat=killer)
                if case.get("mark", True):
                    uid = self.give(state, target, KILLERS_MARK)
                    sim.move_uid(state, uid, "effects", seat=target)
                ctx = self.ctx(state)
                sim.apply_op(ctx, {"op": "damage", "seat": target, "n": 5,
                                   "source": case.get("source", "attack"), "by": killer})
                self.assertEqual(state["players"][target]["vp"], sim.STARTING_VP - 1)
                self.assertEqual(state["players"][killer]["vp"], sim.STARTING_VP + case.get("gain", 1))

    def test_group_damage_does_not_award_the_marked_kill_bonus(self):
        for card_id, source in ((cr.STORM_OF_FIRE_GROUP_ID, "thrust"), (86, "attack")):
            with self.subTest(card=card_id, source=source):
                state = self.load(self.new_game(seed=220, include_drafts=True))
                state["active"] = 1
                state["players"][0]["hp"] = 1
                stance = self.give(state, 1, cr.ASSASSIN_STANCE_ID)
                sim.move_uid(state, stance, "stance", seat=1)
                mark = self.give(state, 0, KILLERS_MARK)
                sim.move_uid(state, mark, "effects", seat=0)
                group = self.give(state, 1, card_id)
                ctx = self.ctx(state)
                sim.start_plan(ctx, 1, {"steps": [{"do": "play", "card": group}]})
                sim.apply_op(ctx, {"op": "damage", "seat": 0, "n": 5, "source": source, "by": 1})
                self.assertEqual(state["players"][0]["vp"], sim.STARTING_VP - 1)
                self.assertEqual(state["players"][1]["vp"], sim.STARTING_VP + 1)

    def test_marked_kill_transfers_only_the_victims_remaining_vp(self):
        state = self.load(self.new_game(seed=221))
        state["players"][0]["hp"] = 1
        state["players"][0]["vp"] = 1
        stance = self.give(state, 1, cr.ASSASSIN_STANCE_ID)
        sim.move_uid(state, stance, "stance", seat=1)
        mark = self.give(state, 0, KILLERS_MARK)
        sim.move_uid(state, mark, "effects", seat=0)
        ctx = self.ctx(state)
        sim.apply_op(ctx, {"op": "damage", "seat": 0, "n": 5, "source": "attack", "by": 1})
        self.assertEqual(state["players"][0]["vp"], 0)
        self.assertEqual(state["players"][1]["vp"], sim.STARTING_VP + 1)
        self.assertEqual(state["status"], "over")

    # -- Shield -----------------------------------------------------------

    def test_shield_blocks_ranged_attacks_including_poison_and_throw(self):
        cases = [(SHURIKEN, "main", None), (39, "main", None),
                 (KANABO, "main", cr.THROW_MODIFIER_ID), (35, "main", None),
                 (31, "or", None)]  # Kunai is thrown by default, poisoned Yari in its alternate mode.
        for index, (weapon_id, mode, modifier_id) in enumerate(cases):
            with self.subTest(weapon=weapon_id, mode=mode):
                state = self.load(self.new_game(seed=300 + index, include_drafts=True))
                self.avoid_reactive_characters(state)
                shield = self.give(state, 1, SHIELD)
                sim.move_uid(state, shield, "effects", seat=1)
                state["players"][1]["hp"] = 1
                weapon = self.give(state, 0, weapon_id)
                step = {"do": "attack", "card": weapon, "mode": mode, "target": 1}
                if modifier_id:
                    step["modifier"] = self.give(state, 0, modifier_id)
                self.strip_reactivity(state, [1, 2, 3])
                ctx = self.ctx(state)
                sim.start_plan(ctx, 0, {"steps": [step, {"do": "replan"}]})
                pending = sim.build_pending_view(CDB, state)
                self.assertTrue(pending["attack"]["thrown"])
                self.assertTrue(pending["attack"]["blocked_by_shield"])
                self.assertEqual(pending["what_happens_if_undefended"]["damage"], 0)
                self.assertFalse(pending["what_happens_if_undefended"]["lethal"])
                sim.apply_resolve(ctx, [
                    {"op": "damage", "seat": 1, "n": 5, "source": "attack", "by": 0},
                    {"op": "poison", "seat": 1, "value": True, "source": "attack"},
                ])
                self.assertEqual(state["players"][1]["hp"], 1)
                self.assertTrue(state["players"][1]["alive"])
                self.assertFalse(state["players"][1]["poisoned"])
                self.assertIn(shield, state["players"][1]["effects"])
                self.assertEqual(state["players"][0]["attacks_used"], 1)

    def test_shield_allows_melee_thrusts_and_independent_poison(self):
        state = self.load(self.new_game(seed=310, include_drafts=True))
        self.avoid_reactive_characters(state)
        shield = self.give(state, 1, SHIELD)
        sim.move_uid(state, shield, "effects", seat=1)
        weapon = self.give(state, 0, KANABO)
        self.strip_reactivity(state, [1, 2, 3])
        hp_before = state["players"][1]["hp"]
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [{"do": "attack", "card": weapon, "target": 1}, {"do": "replan"}]})
        sim.apply_resolve(ctx, [
            {"op": "damage", "seat": 1, "n": 1, "source": "attack", "by": 0},
            {"op": "damage", "seat": 1, "n": 1, "source": "thrust", "by": 0},
            {"op": "poison", "seat": 1, "value": True, "source": "other"},
        ])
        self.assertEqual(state["players"][1]["hp"], hp_before - 2)
        self.assertTrue(state["players"][1]["poisoned"])

    def test_shield_requires_explicit_ranged_metadata_for_group_damage(self):
        for mixed in (False, True):
            for source, ranged, blocked in (("attack", None, False), ("attack", True, True),
                                             ("attack", False, False), ("thrust", True, False)):
                with self.subTest(mixed=mixed, source=source, ranged=ranged):
                    state = self.load(self.new_game(seed=311 + mixed, include_drafts=True))
                    shield = self.give(state, 1, SHIELD)
                    sim.move_uid(state, shield, "effects", seat=1)
                    storm = self.give(state, 0, cr.STORM_OF_FIRE_GROUP_ID)
                    steps = [{"do": "play", "card": storm, "reactors": []}]
                    if mixed:
                        whirlwind = self.give(state, 0, 86)
                        steps.append({"do": "play", "card": whirlwind, "reactors": []})
                    steps.append({"do": "replan"})
                    hp_before = state["players"][1]["hp"]
                    ctx = self.ctx(state)
                    sim.start_plan(ctx, 0, {"steps": steps})
                    damage = {"op": "damage", "seat": 1, "n": 1, "source": source, "by": 0}
                    if ranged is not None:
                        damage["ranged"] = ranged
                    sim.apply_resolve(ctx, [damage])
                    self.assertEqual(state["players"][1]["hp"], hp_before - int(not blocked))

    def test_storm_of_fire_weapon_interventions_deal_thrust_through_shield(self):
        state = self.load(self.new_game(seed=313, include_drafts=True))
        shield = self.give(state, 1, SHIELD)
        sim.move_uid(state, shield, "effects", seat=1)
        trap = self.give(state, 1, BEAR_TRAP)
        sim.move_uid(state, trap, "trap", seat=1)
        target = state["players"][1]
        safe = CDB.get(cr.MANASE_CHARACTER_ID)
        target["character"] = safe["id"]
        target["hp"] = target["max_hp"] = safe["hp"]
        storm = self.give(state, 0, cr.STORM_OF_FIRE_GROUP_ID)
        stance = self.give(state, 0, 61)
        own_weapon = self.give(state, 0, SHURIKEN)
        ally_weapons = [self.give(state, 2, 35), self.give(state, 2, 6)]
        for uid in list(state["players"][0]["hand"]):
            if uid not in {storm, stance, own_weapon}:
                sim.move_uid(state, uid, "discard")
        hp_before = target["hp"]
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [
            {"do": "stance", "card": stance},
            {"do": "play", "card": storm, "reactors": [2],
             "choice": f"Contribute {own_weapon}; assign all three thrusts to P1"},
            {"do": "replan"},
        ]})
        sim.apply_reaction(ctx, 2, {"action": "intervene", "cards": ally_weapons})
        sim.apply_resolve(ctx, [
            {"op": "discard", "seat": 0, "uids": [own_weapon]},
            {"op": "damage", "seat": 1, "n": 3, "source": "thrust", "by": 0},
        ], uses_attack=False)
        self.assertEqual(state["players"][1]["hp"], hp_before - 3)
        self.assertFalse(state["players"][1]["poisoned"])
        self.assertEqual(state["players"][0]["attacks_used"], 0)
        self.assertIn(shield, state["players"][1]["effects"])
        self.assertEqual(state["players"][1]["trap"]["uid"], trap)
        self.assertFalse(state["players"][1]["trap"]["face_up"])
        for uid in [storm, own_weapon, *ally_weapons]:
            self.assertIn(uid, state["discard"])

    def test_kanabo_attack_removes_shield_before_normal_damage(self):
        state = self.load(self.new_game(seed=320, include_drafts=True))
        self.avoid_reactive_characters(state)
        shield = self.give(state, 1, SHIELD)
        sim.move_uid(state, shield, "effects", seat=1)
        weapon = self.give(state, 0, KANABO)
        self.strip_reactivity(state, [1, 2, 3])
        hp_before = state["players"][1]["hp"]
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [
            {"do": "attack", "card": weapon, "target": 1},
            {"do": "replan"},
        ]})
        self.assertIn(shield, state["discard"])
        self.assertEqual(state["players"][1]["hp"], hp_before)
        self.assertTrue(any(event["kind"] == "attack_declared" for event in ctx.events))
        sim.apply_resolve(ctx, [{"op": "damage", "seat": 1, "n": 1, "source": "attack", "by": 0}])
        self.assertIn(weapon, state["discard"])
        self.assertEqual(state["players"][0]["attacks_used"], 1)
        self.assertEqual(state["players"][1]["hp"], hp_before - 1)

    def test_shieldbreaker_removes_shield_without_using_an_attempt(self):
        state = self.load(self.new_game(seed=321, include_drafts=True))
        shield = self.give(state, 1, SHIELD)
        sim.move_uid(state, shield, "effects", seat=1)
        breaker = self.give(state, 0, SHIELDBREAKER)
        state["players"][0]["attacks_used"] = sim.player_attacks_max(CDB, state, 0)
        attempts_before = state["players"][0]["attacks_used"]
        hp_before = state["players"][1]["hp"]
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [
            {"do": "play", "card": breaker, "choice": "remove_shield", "target": 1},
            {"do": "replan"},
        ]})
        self.assertIn(breaker, state["discard"])
        self.assertIn(shield, state["discard"])
        self.assertEqual(state["players"][0]["attacks_used"], attempts_before)
        self.assertEqual(state["players"][1]["hp"], hp_before)

    def test_shieldbreaker_intervention_removes_shield_before_the_hit(self):
        state = self.load(self.new_game(seed=322, include_drafts=True))
        self.avoid_reactive_characters(state)
        shield = self.give(state, 1, SHIELD)
        sim.move_uid(state, shield, "effects", seat=1)
        weapon = self.give(state, 0, SHURIKEN)
        breaker = self.give(state, 2, SHIELDBREAKER)
        self.strip_reactivity(state, [1, 2, 3], keep=[breaker])
        hp_before = state["players"][1]["hp"]
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [{"do": "attack", "card": weapon, "target": 1}, {"do": "replan"}]})
        sim.apply_reaction(ctx, 2, {"action": "intervene", "cards": [breaker], "target": 1})
        sim.apply_resolve(ctx, [
            {"op": "move", "uid": shield, "to": "discard"},
            {"op": "damage", "seat": 1, "n": 1, "source": "attack", "by": 0},
            {"op": "poison", "seat": 1, "value": True, "source": "attack"},
        ])
        self.assertEqual(state["players"][1]["hp"], hp_before - 1)
        self.assertTrue(state["players"][1]["poisoned"])
        self.assertIn(breaker, state["discard"])
        self.assertEqual(state["players"][2]["attacks_used"], 0)

    def test_kanabo_shield_removal_requires_a_legal_attack(self):
        for case in ("play", "dead", "shadow", "spent", "third_action", "disarmed", "armor"):
            with self.subTest(case=case):
                state = self.load(self.new_game(seed=330, include_drafts=True))
                state["players"][0]["character"] = cr.MANASE_CHARACTER_ID
                shield = self.give(state, 1, SHIELD)
                sim.move_uid(state, shield, "effects", seat=1)
                weapon = self.give(state, 0, KANABO)
                if case == "dead":
                    state["players"][1]["alive"] = False
                elif case == "shadow":
                    shadow = self.give(state, 1, cr.SHADOW_STANCE_ID)
                    sim.move_uid(state, shadow, "stance", seat=1)
                elif case == "spent":
                    state["players"][0]["attacks_used"] = sim.player_attacks_max(CDB, state, 0)
                elif case == "third_action":
                    state["players"][0]["attacks_used"] = sim.player_attacks_max(CDB, state, 0) - 1
                elif case == "disarmed":
                    disarm = self.give(state, 0, cr.DISARM_EFFECT_ID)
                    sim.move_uid(state, disarm, "effects", seat=0)
                elif case == "armor":
                    armor = self.give(state, 1, ARMOR)
                    sim.move_uid(state, armor, "effects", seat=1)
                steps = [{"do": "attack", "card": weapon, "target": 1}]
                if case == "play":
                    steps = [{"do": "play", "card": weapon, "choice": "remove_shield", "target": 1}]
                if case == "third_action":
                    attack = self.give(state, 0, KATANA)
                    steps.append({"do": "attack", "card": attack, "target": 1})
                with self.assertRaises(sim.ValidationError):
                    sim.validate_plan(CDB, state, 0, {"steps": steps})

    def test_retired_cards_are_not_dealt_even_with_drafts(self):
        state = self.load(self.new_game(seed=340, include_drafts=True))
        dealt_ids = {sim.card_id_of(uid) for uid in state["_all_uids"]}
        for card_id in (1130, 10):  # Treatise, Tonfa
            with self.subTest(card_id=card_id):
                self.assertIn("trash", CDB.get(card_id)["tags"])
                self.assertNotIn(card_id, dealt_ids)

    # -- poison tick / revival --------------------------------------------

    def test_poison_tick_at_end_of_turn(self):
        # Deck size affects the character shuffle. Cover immunity explicitly.
        for character, loss in ((cr.SAIGO_CHARACTER_ID, cr.POISON_TICK_BASE),
                                (cr.MINAMOTO_CHARACTER_ID, 0)):
            with self.subTest(character=character):
                state = self.load(self.new_game(seed=11))
                player = state["players"][0]
                hp = CDB.get(character)["hp"]
                player.update(character=character, hp=hp, max_hp=hp, poisoned=True)
                ctx = self.ctx(state)
                sim.end_of_turn(ctx)
                self.assertEqual(player["hp"], hp - loss)
                kinds = [e["kind"] for e in ctx.events]
                self.assertEqual(kinds.count("end_turn_poison"), 1 if loss else 0)
                self.assertNotIn("poison", kinds)

    def test_revival_at_next_turn(self):
        gid = self.new_game(seed=12)
        state = self.load(gid)
        state["players"][1]["hp"] = 1
        ctx = self.ctx(state)
        sim.apply_op(ctx, {"op": "damage", "seat": 1, "n": 5, "source": "attack", "by": 0})
        p1 = sim.find_player(ctx.state, 1)
        self.assertFalse(p1["alive"])
        died_turn = p1["died_turn"]
        # advance turns until seat 1's died_turn < current turn and a turn boundary is crossed
        ctx.state["active"] = 0
        sim.advance_turn(ctx)  # -> seat 1 becomes active; died_turn(1) < turn(2) so they should revive
        p1 = sim.find_player(ctx.state, 1)
        self.assertTrue(p1["alive"])
        self.assertEqual(p1["hp"], p1["max_hp"])
        self.assertTrue(p1["needs_recovery"])

    # -- deck exhaustion / max turns ---------------------------------------

    def test_deck_exhaustion_sets_final_turn_and_ends_game(self):
        gid = self.new_game(seed=13, max_turns=999)
        state = self.load(gid)
        state["deck"] = state["deck"][:1]  # only one card left
        ctx = self.ctx(state)
        sim.end_of_turn(ctx)
        self.assertEqual(ctx.state["final_turn"], 1)
        self.assertEqual(ctx.state["status"], "over")
        self.assertEqual(ctx.state["result"]["reason"], "deck_empty")

    def test_max_turns_end_with_magatama_scoring(self):
        gid = self.new_game(seed=14, max_turns=1)
        state = self.load(gid)
        # Isolate the scoring card from the initial deal and final draw.
        for uid in state["_all_uids"]:
            if sim.card_id_of(uid) == MAGATAMA:
                sim.move_uid(state, uid, "discard")
        self.give(state, 0, MAGATAMA)
        ctx = self.ctx(state)
        sim.end_of_turn(ctx)
        self.assertEqual(ctx.state["status"], "over")
        self.assertEqual(ctx.state["result"]["reason"], "turn_cap")
        expected_samurai = sim.STARTING_VP * 2 + 1  # seats 0 and 2, +1 Magatama in seat 0's hand
        self.assertEqual(ctx.state["result"]["score"]["samurai"], expected_samurai)

    # -- reject --------------------------------------------------------

    def test_reject_returns_cards_and_leaves_attacks_used(self):
        gid = self.new_game(seed=15)
        state = self.load(gid)
        weapon = self.give(state, 0, BOKKEN)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        self.assertEqual(sim.build_status(ctx.state)["phase"], "resolve")
        sim.apply_resolve(ctx, [{"op": "reject", "reason": "misdeclared target"}])
        p0 = sim.find_player(ctx.state, 0)
        self.assertIn(weapon, p0["hand"])
        self.assertEqual(p0["attacks_used"], 0)

    # -- ops all-or-nothing --------------------------------------------

    def test_ops_all_or_nothing(self):
        gid = self.new_game(seed=16)
        state = self.load(gid)
        weapon = self.give(state, 0, BOKKEN)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        hp_before = sim.find_player(ctx.state, 1)["hp"]
        bad_ops = [
            {"op": "damage", "seat": 1, "n": 1, "source": "attack", "by": 0},
            {"op": "move", "uid": weapon, "to": "charges", "seat": 1},  # seat 1 has no aura -> raises at apply time
        ]
        with self.assertRaises(sim.ValidationError):
            sim.apply_resolve(ctx, bad_ops)
        self.assertEqual(sim.find_player(ctx.state, 1)["hp"], hp_before)
        self.assertEqual(sim.build_status(ctx.state)["phase"], "resolve")

    # -- export ----------------------------------------------------------

    def test_export_produces_valid_history_with_state_snapshots(self):
        gid = self.new_game(seed=17)
        out_dir = tempfile.mkdtemp()
        result = sim.cmd_export(self.conn, CDB, game_id=gid, out_dir=out_dir)
        self.assertTrue(result["ok"])
        path = Path(out_dir) / f"game_{gid}.json"
        self.assertTrue(path.exists())
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
        self.assertIn("game", doc)
        self.assertIn("cards", doc)
        self.assertIn("events", doc)
        self.assertGreater(len(doc["events"]), 0)
        for e in doc["events"]:
            self.assertIn("state", e)
            self.assertIsInstance(e["state"], dict)
            self.assertIn("players", e["state"])

    # -- code review fixes ------------------------------------------------

    def test_replan_after_batch_discards_remaining_steps(self):
        gid = self.new_game(seed=101)
        state = self.load(gid)
        c1 = self.give(state, 0, PARRY)
        c2 = self.give(state, 0, PARRY)
        ctx = self.ctx(state)
        plan = {"steps": [
            {"do": "ability", "source": "character", "choice": "draw 2 cards", "target": None},
            {"do": "replan"},
            {"do": "trade", "discard": [c1, c2]},
        ]}
        sim.start_plan(ctx, 0, plan)
        st = sim.build_status(ctx.state)
        self.assertEqual(st["phase"], "resolve")  # the ability step's batch awaits the referee

        sim.apply_resolve(ctx, [{"op": "draw", "seat": 0, "n": 2}], uses_attack=False)
        st = sim.build_status(ctx.state)
        self.assertEqual(st["phase"], "plan")
        self.assertEqual(st["seat"], 0)
        self.assertTrue(st.get("continuing"))
        p0 = sim.find_player(ctx.state, 0)
        # the trade step (after `replan`) must never have executed
        self.assertIn(c1, p0["hand"])
        self.assertIn(c2, p0["hand"])

    def test_ketsuban_reaction_eligibility_checks_targets_stance(self):
        gid = self.new_game(seed=102)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [0, 1, 2, 3])
        # seats: 0,2 samurai; 1,3 ninja; attacker=0, target=1, target's ally=3.
        self.assertEqual(sim.eligible_interveners(CDB, state, 0, 1), [])

        # Ketsuban on the wrong holder (the ally, not the target) changes nothing.
        state["players"][3]["stance"] = "c1164-1"
        self.assertEqual(sim.eligible_interveners(CDB, state, 0, 1), [])
        state["players"][3]["stance"] = None

        # Ketsuban on the target makes their living ally eligible to share wounds.
        state["players"][1]["stance"] = "c1164-1"
        self.assertEqual(sim.eligible_interveners(CDB, state, 0, 1), [3])

    def test_hanzo_can_react_with_a_weapon_to_defend_an_ally(self):
        gid = self.new_game(seed=102)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        hanzo = sim.find_player(state, 0)
        hanzo["character"] = cr.HANZO_CHARACTER_ID
        hanzo["hp"] = 1
        for uid in list(hanzo["hand"]):
            sim.move_uid(state, uid, "discard")
        weapon = self.give(state, 0, KATANA)

        self.assertIn(0, sim.eligible_interveners(CDB, state, 1, 2))
        self.assertNotIn(0, sim.eligible_interveners(CDB, state, 1, 2, undefendable=True))
        self.assertNotIn(0, sim.eligible_interveners(CDB, state, 2, 3))

        sim.move_uid(state, weapon, "discard")
        self.assertNotIn(0, sim.eligible_interveners(CDB, state, 1, 2))

    def test_hanzo_can_turn_only_one_weapon_into_ally_defense_per_attack(self):
        gid = self.new_game(seed=102)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        hanzo = sim.find_player(state, 3)
        hanzo["character"] = cr.HANZO_CHARACTER_ID
        hanzo["hp"] = 2
        attack_weapon = self.give(state, 0, KATANA)
        weapon = self.give(state, 3, BOKKEN)
        second_weapon = self.give(state, 3, SHUKO)
        sai = self.give(state, 3, 18)  # Sai is already a Defense card.
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [{
            "do": "attack", "mode": "main", "card": attack_weapon, "target": 1,
        }]})

        with self.assertRaisesRegex(sim.ValidationError, "only once per attack"):
            sim.apply_reaction(ctx, 3, {"action": "intervene", "cards": [weapon, second_weapon]})
        self.assertIn(3, ctx.state["pending"]["reactors_pending"])
        self.assertEqual(hanzo["hp"], 2)

        sim.apply_reaction(ctx, 3, {"action": "intervene", "cards": [weapon, sai]})
        self.assertEqual(ctx.state["pending"]["reactions"]["3"]["cards"], [weapon, sai])

    def test_reaction_enabling_auras_require_targets_team(self):
        gid = self.new_game(seed=103)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [0, 1, 2, 3])
        # attacker=0 (samurai), target=1 (ninja); seat 2 is the ATTACKER's own
        # teammate, unrelated to the target -> must not become eligible.
        state["players"][2]["aura"] = {"uid": "c1207-1", "charges": [], "in_front_of": 2}
        self.assertEqual(sim.eligible_interveners(CDB, state, 0, 1), [])
        state["players"][2]["aura"] = None

        # Oath on the TARGET's own team (seat 3, target's ally) does make them eligible.
        state["players"][3]["aura"] = {"uid": "c1207-1", "charges": [], "in_front_of": 3}
        self.assertEqual(sim.eligible_interveners(CDB, state, 0, 1), [3])

    def test_bare_hand_attack_always_costs_two_attempts(self):
        gid = self.new_game(seed=104)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "bare", "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        self.assertEqual(sim.build_status(ctx.state)["phase"], "resolve")
        sim.apply_resolve(ctx, [{"op": "note", "text": "whiff"}], result="miss", uses_attack=False)
        p0 = sim.find_player(ctx.state, 0)
        self.assertEqual(p0["attacks_used"], 2)

    def test_dust_in_the_eyes_blocks_thrown_and_high_complexity(self):
        gid = self.new_game(seed=105)
        state = self.load(gid)
        dust_uid = self.give(state, 0, cr.DUST_IN_EYES_EFFECT_ID)
        state["players"][0]["hand"].remove(dust_uid)
        state["players"][0]["effects"].append(dust_uid)

        shuriken = self.give(state, 0, SHURIKEN)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": shuriken, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

        # a non-thrown weapon that handles ANY complexity would otherwise be
        # legal against a complexity-2 target; Dust in the Eyes still forbids it.
        naginata = self.give(state, 0, NAGINATA)
        armor_uid = self.give(state, 1, ARMOR)
        state["players"][1]["effects"].append(armor_uid)
        plan2 = {"steps": [{"do": "attack", "mode": "main", "card": naginata, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan2)

    def test_smoke_veil_and_sentry_block_ranged_attacks(self):
        gid = self.new_game(seed=106)
        state = self.load(gid)
        shuriken = self.give(state, 0, SHURIKEN)

        state["players"][1]["aura"] = {"uid": "c1206-1", "charges": [], "in_front_of": 1}
        plan = {"steps": [{"do": "attack", "mode": "main", "card": shuriken, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)
        state["players"][1]["aura"] = None

        state["players"][0]["aura"] = {"uid": "c1209-1", "charges": [], "in_front_of": 0}
        plan2 = {"steps": [{"do": "attack", "mode": "main", "card": shuriken, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan2)

    def test_transaction_closed_event_logged(self):
        gid = self.new_game(seed=107)
        state = self.load(gid)
        weapon = self.give(state, 0, BOKKEN)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        sim.apply_resolve(ctx, [{"op": "note", "text": "whiff"}])
        kinds = [e["kind"] for e in ctx.events]
        self.assertIn("transaction_closed", kinds)

    def test_second_attack_on_dead_target_is_skipped(self):
        gid = self.new_game(seed=109)
        state = self.load(gid)
        w1 = self.give(state, 0, KATANA)
        w2 = self.give(state, 0, BOKKEN)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        state["players"][1]["hp"] = 1
        ctx = self.ctx(state)
        plan = {"steps": [
            {"do": "attack", "mode": "main", "card": w1, "target": 1},
            {"do": "attack", "mode": "main", "card": w2, "target": 1},
        ]}
        sim.start_plan(ctx, 0, plan)
        self.assertEqual(sim.build_status(ctx.state)["phase"], "resolve")
        sim.apply_resolve(ctx, [{"op": "damage", "seat": 1, "n": 5, "source": "attack", "by": 0}])
        kinds = [e["kind"] for e in ctx.events]
        self.assertIn("death", kinds)     # the first attack did kill them
        self.assertIn("step_skipped", kinds)  # the second attack step was skipped, not executed
        # only ONE attack transaction ever opened (never a second one against the corpse)
        self.assertEqual(kinds.count("attack_declared"), 1)
        # no transaction left dangling
        self.assertIsNone(ctx.state.get("pending"))

    def test_undefendable_attack_offers_no_defend_reaction(self):
        gid = self.new_game(seed=110)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        state["players"][0]["character"] = cr.USHIWAKA_CHARACTER_ID
        ushiwaka = CDB.get(cr.USHIWAKA_CHARACTER_ID)
        state["players"][0]["hp"] = ushiwaka["hp"]
        state["players"][0]["max_hp"] = ushiwaka["hp"]
        shuko = self.give(state, 0, SHUKO)  # Ushiwaka's favourite weapon -> undefendable
        self.strip_reactivity(state, [1, 2, 3])
        self.give(state, 1, PARRY)          # target holds a Defense card
        self.give(state, 3, PARRY)          # target's teammate too (partial-absorption path)
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": shuko, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        self.assertEqual(ctx.state["pending"]["baseline"]["dmg_base"], 2)
        self.assertEqual(ctx.state["pending"]["reactions"]["1"]["action"], "take")
        self.assertNotIn(1, ctx.state["pending"]["reactors_all"])
        self.assertNotIn(3, ctx.state["pending"]["reactors_all"])

    def test_lotus_heals_on_play(self):
        gid = self.new_game(seed=111)
        state = self.load(gid)
        state["players"][0]["max_hp"] = 10
        state["players"][0]["hp"] = 2
        lotus_uid = self.give(state, 0, sim.LOTUS_STANCE_ID)
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [{"do": "stance", "card": lotus_uid}]})
        p0 = sim.find_player(ctx.state, 0)
        self.assertEqual(p0["hp"], 4)

    def test_barrel_of_stench_poisons_bearer_on_play(self):
        gid = self.new_game(seed=112)
        state = self.load(gid)
        state["players"][0]["hp"] = state["players"][0]["max_hp"]
        aura_uid = self.give(state, 0, cr.BARREL_OF_STENCH_AURA_ID)
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": [{"do": "aura", "card": aura_uid}]})
        p0 = sim.find_player(ctx.state, 0)
        self.assertTrue(p0["poisoned"])

    def test_shadow_can_only_be_played_by_a_ninja_other_than_saigo(self):
        gid = self.new_game(seed=113)
        state = self.load(gid)
        uid = self.give(state, 0, cr.SHADOW_STANCE_ID)
        player = sim.find_player(state, 0)
        plan = {"steps": [{"do": "stance", "card": uid}]}

        player["faction"] = "ninja"
        player["character"] = cr.SAIGO_CHARACTER_ID
        with self.assertRaisesRegex(sim.ValidationError, "Ninja other than Saigo"):
            sim.validate_plan(CDB, state, 0, plan)

        player["character"] = cr.HANZO_CHARACTER_ID
        self.assertTrue(sim.validate_plan(CDB, state, 0, plan))
        player["faction"] = "samurai"
        with self.assertRaisesRegex(sim.ValidationError, "Ninja other than Saigo"):
            sim.validate_plan(CDB, state, 0, plan)

    def test_effect_step_rejects_shadow_target(self):
        gid = self.new_game(seed=113)
        state = self.load(gid)
        shadow_uid = self.give(state, 1, cr.SHADOW_STANCE_ID)
        state["players"][1]["hand"].remove(shadow_uid)
        state["players"][1]["stance"] = shadow_uid
        killers_mark = self.give(state, 0, KILLERS_MARK)
        plan = {"steps": [{"do": "effect", "card": killers_mark, "target": 1}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_trade_rejects_two_unrelated_action_cards(self):
        gid = self.new_game(seed=114)
        state = self.load(gid)
        stitches = self.give(state, 0, STITCHES)
        seppuku = self.give(state, 0, SEPPUKU)
        plan = {"steps": [{"do": "trade", "discard": [stitches, seppuku]}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_wakizashi_modifier_requires_katana(self):
        gid = self.new_game(seed=115)
        state = self.load(gid)
        kanabo = self.give(state, 0, KANABO)
        wakizashi = self.give(state, 0, WAKIZASHI)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": kanabo, "target": 1, "modifier": wakizashi}]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_recovery_declined_when_omitted_closes_window(self):
        gid = self.new_game(seed=116)
        state = self.load(gid)
        state["players"][0]["needs_recovery"] = True
        ctx = self.ctx(state)
        sim.start_plan(ctx, 0, {"steps": []})
        p0 = sim.find_player(ctx.state, 0)
        self.assertFalse(p0["needs_recovery"])

    def test_validate_plan_rejects_duplicate_effect_in_same_plan(self):
        gid = self.new_game(seed=117)
        state = self.load(gid)
        km1 = self.give(state, 0, KILLERS_MARK)
        km2 = self.give(state, 0, KILLERS_MARK)
        plan = {"steps": [
            {"do": "effect", "card": km1, "target": 1},
            {"do": "effect", "card": km2, "target": 1},
        ]}
        with self.assertRaises(sim.ValidationError):
            sim.validate_plan(CDB, state, 0, plan)

    def test_move_op_onto_occupied_slot_raises_validation_error(self):
        gid = self.new_game(seed=118)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        # seat 2 already has a trap set, but is NOT this attack's target (seat 3
        # is) — so it stays an uninvolved bystander and the attack goes
        # straight to resolve, letting us hit the referee's `move` op directly.
        old_trap_uid = self.give(state, 2, BEAR_TRAP)
        state["players"][2]["hand"].remove(old_trap_uid)
        state["players"][2]["trap"] = {"uid": old_trap_uid, "face_up": False}
        new_uid = self.give(state, 2, BOKKEN)  # a harmless card, not defense/intervention
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "bare", "target": 3}]}
        sim.start_plan(ctx, 0, plan)
        self.assertEqual(sim.build_status(ctx.state)["phase"], "resolve")
        with self.assertRaises(sim.ValidationError):
            sim.apply_resolve(ctx, [{"op": "move", "uid": new_uid, "to": "trap", "seat": 2, "face_up": False}])
        # no corruption: the old trap is still intact, nothing was rolled half-way
        self.assertEqual(sim.find_player(ctx.state, 2)["trap"]["uid"], old_trap_uid)

    def test_ops_after_game_over_are_skipped(self):
        gid = self.new_game(seed=119)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        state["players"][1]["vp"] = 4
        p2 = sim.find_player(state, 2)
        p2["hp"] = max(1, p2["max_hp"] - 3)
        hp_before = p2["hp"]
        weapon = self.give(state, 0, BOKKEN)
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        sim.apply_resolve(ctx, [
            {"op": "vp", "seat": 1, "delta": -4},
            {"op": "heal", "seat": 2, "n": 3},
        ])
        self.assertEqual(ctx.state["status"], "over")
        self.assertEqual(sim.find_player(ctx.state, 2)["hp"], hp_before)

    def test_resolve_rejected_while_reactors_still_pending(self):
        gid = self.new_game(seed=124)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        weapon = self.give(state, 0, BOKKEN)
        parry_uid = self.give(state, 1, PARRY)
        self.strip_reactivity(state, [1], keep=[parry_uid])
        # do NOT strip seat 3: leave them a real, undecided intervener.
        self.give(state, 3, PARRY)
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        pend = ctx.state["pending"]
        self.assertEqual(sim.build_status(ctx.state)["phase"], "react")
        self.assertTrue(pend["reactors_pending"])  # someone still owes a reaction

        hp_before = sim.find_player(ctx.state, 1)["hp"]
        with self.assertRaises(sim.ValidationError):
            sim.apply_resolve(ctx, [{"op": "damage", "seat": 1, "n": 2, "source": "attack", "by": 0}])
        # no state change: still react phase, hp untouched, pending intact
        self.assertEqual(sim.build_status(ctx.state)["phase"], "react")
        self.assertEqual(sim.find_player(ctx.state, 1)["hp"], hp_before)

    def test_read_payload_reports_bad_input_as_validation_error(self):
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not valid json")
            with self.assertRaises(sim.ValidationError):
                sim.read_payload(path)
        finally:
            os.unlink(path)

        missing = os.path.join(tempfile.gettempdir(), "definitely_missing_file_xyz.json")
        with self.assertRaises(sim.ValidationError):
            sim.read_payload(missing)

    def test_negative_heal_rejected(self):
        gid = self.new_game(seed=120)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [1, 2, 3])
        weapon = self.give(state, 0, BOKKEN)
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        hp_before = sim.find_player(ctx.state, 0)["hp"]
        with self.assertRaises(sim.ValidationError):
            sim.apply_resolve(ctx, [{"op": "heal", "seat": 0, "n": -50}])
        self.assertEqual(sim.find_player(ctx.state, 0)["hp"], hp_before)

    def test_set_hp_logs_correct_kind_and_clamps(self):
        gid = self.new_game(seed=121)
        state = self.load(gid)
        p1 = sim.find_player(state, 1)
        p1["hp"] = 5
        ctx = self.ctx(state)
        sim.apply_op(ctx, {"op": "set_hp", "seat": 1, "hp": 1})
        self.assertEqual(ctx.events[-1]["kind"], "damage")
        self.assertEqual(sim.find_player(ctx.state, 1)["hp"], 1)

        p2 = sim.find_player(ctx.state, 2)
        over = p2["max_hp"] + 500
        sim.apply_op(ctx, {"op": "set_hp", "seat": 2, "hp": over})
        self.assertEqual(sim.find_player(ctx.state, 2)["hp"], p2["max_hp"])

    def test_kill_op_zeroes_hp(self):
        gid = self.new_game(seed=122)
        state = self.load(gid)
        ctx = self.ctx(state)
        sim.apply_op(ctx, {"op": "kill", "seat": 1, "by": 0})
        p1 = sim.find_player(ctx.state, 1)
        self.assertFalse(p1["alive"])
        self.assertEqual(p1["hp"], 0)

    def test_dead_seat_cannot_react(self):
        gid = self.new_game(seed=123)
        state = self.load(gid)
        self.avoid_reactive_characters(state)
        self.strip_reactivity(state, [2, 3])
        weapon = self.give(state, 0, BOKKEN)
        self.give(state, 1, PARRY)
        ctx = self.ctx(state)
        plan = {"steps": [{"do": "attack", "mode": "main", "card": weapon, "target": 1}]}
        sim.start_plan(ctx, 0, plan)
        pend = ctx.state["pending"]
        self.assertIn(1, pend["reactors_pending"])
        sim.find_player(ctx.state, 1)["alive"] = False
        with self.assertRaises(sim.ValidationError):
            sim.apply_reaction(ctx, 1, {"action": "take"})


if __name__ == "__main__":
    unittest.main()
