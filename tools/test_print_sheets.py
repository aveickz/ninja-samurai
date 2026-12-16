"""Run with py -3 -m unittest discover -s tools -p test_print_sheets.py"""

import importlib.util
from pathlib import Path
import tempfile
import unittest

import fitz
from PIL import Image


spec = importlib.util.spec_from_file_location('print_sheets', Path(__file__).with_name('build-print-sheets.py'))
printer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(printer)


def card(cid, group, qty=1, **fields):
    return dict(id=cid, group=group, title=str(cid), qty=qty, **fields)


class PrintDeckTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            card(1, 'weapon', 2), card(2, 'trap', tags=['draft']), card(3, 'action', tags=['trash']),
            card(135, 'character'), card(145, 'character'), card(146, 'character', tags=['trash']),
            card(200, 'role', 4), card(201, 'role', 2, enTitle='Samurai'),
            card(202, 'role', enTitle='Samurai'), card(203, 'role', img='cards/card_todo_white.png'),
        ]

    def pick(self, deck, ids=None, **options):
        rows = printer.select(self.cards, 'en', 0, ids, True, deck=deck, **options)
        return [c['id'] for c in rows]

    def test_decks_and_backs_stay_separate(self):
        self.assertEqual(self.pick('cards'), [1, 1])
        self.assertEqual(self.pick('cards', drafts=True), [1, 1, 2])
        self.assertEqual(self.pick('chars'), [135, 145])
        self.assertEqual(self.pick('roles'), [200] * 4 + [201] * 3 + [202])
        self.assertEqual(self.cards[-3]['qty'], 2)
        self.assertEqual(self.cards[-1]['id'], 203)
        for key, name in [('cards', 'default'), ('chars', 'character'), ('roles', 'role')]:
            self.assertEqual(printer.BACKS[key], f'media/backs/{name}.png')
            self.assertTrue(Path(printer.BACKS[key]).is_file())

    def test_placeholder_substitution_respects_exclusions_and_replacement_art(self):
        self.assertEqual(self.pick('roles', exclude={203}), [200] * 4 + [201] * 2 + [202])
        self.assertEqual(self.pick('roles', exclude={201}), [200] * 4 + [202])
        self.cards[-1]['img'] = 'new_role.png'
        self.assertEqual(self.pick('roles'), [200] * 4 + [201] * 2 + [202, 203])

    def test_explicit_ids_cannot_mix_backs_or_resurrect_trash(self):
        with self.assertRaises(SystemExit):
            self.pick('roles', ids=[135, 200])
        self.assertEqual(self.pick('chars', ids=[146, 145]), [145])

    def test_physical_geometry_and_split(self):
        self.assertEqual(printer.DESC_PT, {'cards': 11, 'chars': 10})
        self.assertEqual(printer.BACK_SCALE, 1)
        for k in (1, 2):
            geom = printer.CardGeom(k)
            self.assertEqual(geom.frame_mm, (53, 84))
            self.assertEqual(geom.margins_mm, (1.5, 1.5))
            self.assertEqual((geom.cw, geom.ch), (626 * k, 992 * k))
            image = Image.new('CMYK', (geom.tw, geom.th))
            image.putpixel((geom.ox, geom.oy), (0, 0, 0, 255))
            self.assertAlmostEqual(printer.check_cut_safe([image], geom, ['sample']), 1.5)
            with tempfile.TemporaryDirectory() as tmp:
                path = str(Path(tmp) / 'sample.pdf')
                printer.write_pdf(path, [image], k, 'sample', page_mm=printer.TRIM_MM, raster_mm=geom.raster_mm)
                for filename in [path, *printer.split_pdf(path, 1)]:
                    with fitz.open(filename) as doc:
                        page = doc[0]
                        self.assertEqual(page.mediabox, page.trimbox)
                        self.assertEqual(page.mediabox, page.bleedbox)
                        rect = fitz.Rect(page.get_image_info()[0]['bbox'])
                        for dim, start, width, offset, px, want in (
                            (page.rect.width, rect.x0, rect.width, geom.ox, geom.tw, 56),
                            (page.rect.height, rect.y0, rect.height, geom.oy, geom.th, 87),
                        ):
                            self.assertAlmostEqual(dim * 25.4 / 72, want, places=4)
                            self.assertAlmostEqual((start + width * offset / px) * 25.4 / 72, 1.5, places=4)
                            self.assertAlmostEqual(2 * start + width, dim, places=3)
            image.putpixel((geom.ox - 1, geom.oy), (0, 0, 0, 255))
            with self.assertRaises(AssertionError):
                printer.check_cut_safe([image], geom, ['sample'])

    def test_explicit_native_mode(self):
        geom = printer.CardGeom(1, 0)
        self.assertEqual((geom.cw, geom.ch), (611, 978))
        self.assertEqual((geom.ox, geom.oy), (25, 25))
        for invalid in (-1, 28, float('nan')):
            with self.assertRaises(ValueError):
                printer.CardGeom(1, invalid)


if __name__ == '__main__':
    unittest.main()
