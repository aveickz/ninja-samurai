# -*- coding: utf-8 -*-
"""PDF для типографии. Игровые карты, персонажи и роли получают по паре
файлов — все лица по порядку и одна страница с общей для них рубашкой.

Требования ottisk.com (общие для открыток, листовок и визиток,
https://ottisk.com/knowledgebase/requirement/): PDF, CMYK FOGRA39, 300 ppi,
все слои сведены в один Background, эффекты растрированы, шрифты в кривых,
линии не тоньше 0,2 мм. Типография сама делает спуск на SRA3.
С 16.12.2026 используем белое поле 1,5 мм внутри обрезного формата.
В октябре менеджер рекомендовал 5 мм из-за погрешности резки 1–2 мм.
Узкое поле может выйти неравномерным, возможен срез края тушевой рамки.

  • Каждая страница PDF — ОДНА CMYK-картинка и больше ничего: ни шрифтов,
    ни кривых, ни прозрачности. «Свести в один слой» выполнено буквально.
  • Карта снимается headless-хромом с картотеки (app.html?embed=<id>) в
    печатном режиме — под @media print, как при печати из картотеки:
    шрифты карты заданы в pt, и экранная карта шириной 240 px разложила бы
    текст иначе, чем бумажная.
  • Внутри карты 56 × 87 мм браузер сразу верстает рамку 53 × 84 мм.
    Описания и метки — 11 pt у игровых карт, 10 pt у персонажей.
    Масштаб браузера зависит только от ppi.
  • Рубашка занимает тот же кадр по центру, без дополнительного уменьшения.
  • sRGB → FOGRA39 тем же профилем и интентом (perceptual), что
    CMYK-превью картотеки (tools/bake-cmyk-css.py).

Раскладки (--layout):

  card  (по умолчанию) — под типографию: страница = карта 56 × 87 мм, одна
        карта на странице, с --qty повторы идут подряд; рубашка — файл из
        одной страницы того же размера. TrimBox = MediaBox: поля карты белые,
        вылет не нужен. Без пунктира и меток. Скрипт проверяет кегль,
        физический размер рамки и белое поле каждой карты.
  sheet — для домашней печати: листы A4 по 9 карт, карты с промежутком
        GAP (6 мм), по линии реза лица — точечная рамка (точки 0,35 мм через
        1 мм, 70 % K) со скруглёнными углами R 3 мм, у рубашек рамки нет;
        метки реза и кресты приводки в 100K, подпись листа. Сетка и метки
        симметричны до пикселя, лист рубашек ложится на любой лист лиц при
        перевороте по длинной стороне — скрипт проверяет и это. Страница =
        A4 + 5 мм вылета, TrimBox = A4. --combined кладёт лица и рубашки в
        один PDF вперемежку (лист лиц, лист рубашек, …) — под дуплекс.

    py -3 tools/build-print-sheets.py --deck all --drafts     # шесть PDF, три разных оборота
    py -3 tools/build-print-sheets.py --deck cards --drafts   # только игровые карты, с повторами
    py -3 tools/build-print-chars.py                          # персонажи и их рубашка
    py -3 tools/build-print-roles.py                          # роли и их рубашка
    py -3 tools/build-print-sheets.py                         # тест: EN, по 5 разных названий из группы
    py -3 tools/build-print-sheets.py --lang ru --per-group 0 # вся колода, по карте каждого вида
    py -3 tools/build-print-sheets.py --per-group 0 --qty --drafts  # полный тираж
    py -3 tools/build-print-sheets.py --ids 1 49 57           # конкретные карты
    py -3 tools/build-print-sheets.py --layout sheet          # листы A4 3×3 для домашней печати
    py -3 tools/build-print-roles.py --layout sheet --combined --name roles_home
    py -3 tools/build-print-sheets.py --preview DIR           # + PNG soft-proof
    py -3 tools/build-print-sheets.py --split print/X.pdf     # порезать готовый PDF на части до 20 МБ под почту

Пишет print/<cards|chars|roles>_<lang>[_test<N>]_<дата>_faces.pdf и …_back.pdf
(раскладка sheet — print/sheets_…_faces.pdf и …_backs.pdf, с --combined —
print/<name>.pdf). --safe-mm 0 сохраняет прежний режим 611 × 978 px
при 300 ppi с белым полем около 2,1 мм.
"""
import argparse, datetime, io, math, os, re, sys, zlib

import numpy as np
from PIL import Image, ImageChops, ImageCms, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
ICC = 'profiles/Coated_Fogra39L_VIGC_300.icc'
BACKS = {'cards': 'media/backs/default.png', 'chars': 'media/backs/character.png', 'roles': 'media/backs/role.png'}
LABEL_FONT = r'C:\Windows\Fonts\segoeui.ttf'

META_DECKS = {'character': 'chars', 'role': 'roles'}

# Физические размеры сохраняются при 300 и 600 ppi.
CARD = (611, 978)        # натуральный размер маски для --safe-mm 0
TRIM_MM = (56.0, 87.0)   # размер готовой карты
CUT_SAFE_MM = 1.5        # белое поле внутри линии реза, с каждой стороны
DESC_PT = {'cards': 11, 'chars': 10}  # у ролей только заголовок
BACK_SCALE = 1.0         # доля кадра под рисунок рубашки
# раскладка sheet
COLS, ROWS = 3, 3
A4_MM = (210.0, 297.0)
SAFE_MM = 5.0            # «влёты» листа: ничего ближе к краю A4
MARK_OFF_MM = 2.0        # метка реза — не ближе 2 мм к карте
LINE_MM = 0.2            # минимум ottisk для одноцветной линии
GAP_MM = 6.0             # белый промежуток между картами
RADIUS_MM = 3.0          # скругление углов карты, как у игральных карт
DOT_MM = 0.35            # рамка по линии реза — точки этого диаметра…
DOT_PITCH_MM = 1.0       # …с этим шагом
OUTLINE_K = 0.7          # …серые, 70 % K: точки реже штрихов, светлее — теряются

# Снимаем саму рамку в (0,0). Белое поле добавляет CardGeom.canvas.
PRINT_CSS = """
body.embed-mode { padding: 0 !important; margin: 0 !important; display: block !important; min-height: 0 !important; }
body.embed-mode .card-item:not(.card--hidden) {
  position: fixed !important; left: 0 !important; top: 0 !important; margin: 0 !important;
  width: %.8fmm !important; height: %.8fmm !important; padding: 0 !important; outline: none !important; }
body.embed-mode .card-item .card { width: 100%% !important; height: 100%% !important; box-shadow: none !important; border-radius: 0 !important; }
"""
INIT_JS = ("document.addEventListener('DOMContentLoaded', function () {"
           " var s = document.createElement('style'); s.textContent = %r;"
           " document.head.appendChild(s); });")

READY_JS = """() => document.fonts.status === 'loaded'
  && [...document.images].every(i => i.complete)
  && !!document.querySelector('.card-item:not(.card--hidden) .card')"""


# ── Геометрия карты ───────────────────────────────────────────────────
class CardGeom:
    """Сначала задаём физический кадр, затем округляем до пикселей.
    Рамка и поля симметричны при любом разрешении."""

    def __init__(self, k, safe_mm=CUT_SAFE_MM):
        if not 0 <= safe_mm < min(TRIM_MM) / 2:
            raise ValueError('--safe-mm должен быть от 0 до 28 мм, не включая 28')
        self.k = k
        self.px_mm = 300 * k / 25.4
        self.safe_mm = safe_mm
        self.frame_mm = (tuple(n - 2 * safe_mm for n in TRIM_MM) if safe_mm
                         else tuple(px * 25.4 / 300 for px in CARD))
        self.margins_mm = tuple((t - f) / 2 for t, f in zip(TRIM_MM, self.frame_mm))
        self.cw, self.ch = (round(n * self.px_mm) for n in self.frame_mm)
        if not self.cw:
            raise ValueError('--safe-mm оставляет меньше пикселя под карту')
        self.ox, self.oy = (round(n * self.px_mm) for n in self.margins_mm)
        self.tw, self.th = self.cw + 2 * self.ox, self.ch + 2 * self.oy
        # 1,5 мм при 300 ppi — 17,72 пикселя. В PDF ставим растр так, чтобы
        # рамка заняла ровно 53 × 84 мм. Округление касается только белого.
        self.raster_mm = (self.tw * self.frame_mm[0] / self.cw,
                          self.th * self.frame_mm[1] / self.ch)

    def canvas(self, content):
        """Рамка cw×ch (RGB) → карта tw×th на белом."""
        assert content.size == (self.cw, self.ch), content.size
        out = Image.new('RGB', (self.tw, self.th), 'white')
        out.paste(content, (self.ox, self.oy))
        return out


# ── Отбор карт ────────────────────────────────────────────────────────
def group_order():
    with open('js/app.js', encoding='utf-8') as f:
        src = f.read()
    return re.findall(r"'(\w+)'", re.search(r'GROUP_ORDER\s*=\s*\[(.*?)\]', src, re.S).group(1))


def deck_for(card):
    return META_DECKS.get(card['group'], 'cards')


def select(cards, lang, per_group, ids, qty, exclude=(), drafts=False, deck='cards'):
    by_id = {c['id']: c for c in cards}
    if ids:
        missing = [i for i in ids if i not in by_id]
        if missing:
            sys.exit(f'нет таких карт: {missing}')
        if any(deck_for(by_id[i]) != deck for i in ids):
            sys.exit(f'--ids: для {deck} нельзя брать карты с другой рубашкой')
        picked = [by_id[i] for i in ids]
    else:
        title = (lambda c: c.get('enTitle') or c['title']) if lang == 'en' else (lambda c: c['title'])
        picked = []
        for g in group_order():
            if META_DECKS.get(g, 'cards') != deck:
                continue
            # в тестовой выборке — разные названия (5 вариантов Катаны тест
            # не украшают); во всей колоде — каждый вид, хоть и тёзка
            seen = set()
            for c in cards:
                tags = c.get('tags') or []
                if c.get('group') != g or 'trash' in tags or ('draft' in tags and not drafts):
                    continue
                if deck == 'cards' and per_group and title(c) in seen:
                    continue
                if deck == 'cards' and per_group and len(seen) >= per_group:
                    break
                seen.add(title(c))
                picked.append(c)
    picked = [c for c in picked if c['id'] not in exclude and 'trash' not in (c.get('tags') or [])]
    if qty:
        picked = [c for c in picked for _ in range(max(1, c.get('qty') or 1))]
    # Только в тираже ролей пустой слот #203 даёт ещё одну копию #201.
    # Подмена после qty, чтобы сохранить ровно одну карту первого игрока.
    if deck == 'roles' and any(c['id'] == 203 and c.get('img') == 'cards/card_todo_white.png' for c in picked):
        samurai = by_id.get(201)
        if not samurai or samurai['group'] != 'role' or 'trash' in (samurai.get('tags') or []):
            sys.exit('нельзя заменить заглушку #203: проверьте роль #201')
        picked = [samurai if c['id'] == 203 else c for c in picked]
        picked = [c for c in picked if c['id'] not in exclude]
        if not ids:
            order = {cid: i for i, cid in enumerate(by_id)}
            picked.sort(key=lambda c: order[c['id']])
    return picked


# ── Рендер карт headless-хромом ──────────────────────────────────────
def render(cards_wanted, lang, geom):
    """{id: RGB Image cw×ch} — снимок печатной вёрстки без масштабирования текста."""
    from playwright.sync_api import sync_playwright
    dsf = 300 / 96 * geom.k
    w_css, h_css = (n * 96 / 25.4 for n in geom.frame_mm)
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        ctx = browser.new_context(viewport={'width': 400, 'height': 500}, device_scale_factor=dsf)
        # Печатать можно и офлайн со старой app.html, где jQuery подключён с CDN.
        ctx.route('https://cdnjs.cloudflare.com/ajax/libs/jquery/3.7.1/jquery.min.js',
                  lambda route: route.fulfill(path='tools/vendor/jquery-3.7.1.min.js', content_type='application/javascript'))
        ctx.add_init_script(INIT_JS % (PRINT_CSS % geom.frame_mm))
        page = ctx.new_page()
        page.emulate_media(media='print')
        for n, (cid, card) in enumerate({c['id']: c for c in cards_wanted}.items(), 1):
            url = f'file:///{ROOT.replace(os.sep, "/")}/app.html?embed={cid}' + ('&lang=en' if lang == 'en' else '')
            page.goto(url, wait_until='load')
            page.wait_for_function(READY_JS, timeout=20000)
            # layoutCardArt досчитывает в requestAnimationFrame — пара кадров тишины
            page.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
            page.wait_for_timeout(150)
            r, sizes, missing = page.evaluate("""() => {
                const card = document.querySelector('.card-item:not(.card--hidden) .card');
                const b = card.getBoundingClientRect();
                const text = card.querySelectorAll('.card-desc, .card-desc-label, .card-desc-part, .card-block-types, .card-block-thrust, .card-desc-prefix');
                return [[b.x, b.y, b.width, b.height],
                        Array.from(text, el => parseFloat(getComputedStyle(el).fontSize) * 72 / 96),
                        [...card.querySelectorAll('img')].filter(el => !el.naturalWidth).map(el => el.src)];
            }""")
            if missing:
                raise RuntimeError(f'карта {cid}: не загрузились изображения {missing}')
            if abs(r[0]) > 1e-3 or abs(r[1]) > 1e-3 or abs(r[2] - w_css) > 0.02 or abs(r[3] - h_css) > 0.02:
                raise RuntimeError(f'карта {cid}: кадр {r}, ждал (0, 0, {w_css:.2f}, {h_css:.2f})')
            expected = DESC_PT.get(deck_for(card))
            if expected and any(abs(pt - expected) > 0.01 for pt in sizes):
                raise RuntimeError(f'карта {cid}: кегль описания {sizes}, нужен {expected} pt')
            # clip Playwright округляет до целых CSS-пикселей, поэтому
            # снимаем весь вьюпорт и режем в device-пикселях от угла
            png = page.screenshot()
            im = Image.open(io.BytesIO(png)).convert('RGB').crop((0, 0, geom.cw, geom.ch))
            out[cid] = im
            print(f'  {n:3d}  #{cid}', flush=True)
        browser.close()
    return out


def back_box(geom, scale):
    """Прямоугольник рисунка рубашки внутри рамки cw×ch: (x, y, w, h).
    Остатки чётные — рисунок ровно по центру."""
    def fit(n):
        v = round(n * scale)
        return v - (n - v) % 2
    w, h = fit(geom.cw), fit(geom.ch)
    return (geom.cw - w) // 2, (geom.ch - h) // 2, w, h


def back_image(geom, scale, path=BACKS['cards']):
    """Рубашка в рамке cw×ch: рисунок из media/backs уменьшен до scale и
    стоит по центру, вокруг — белое. Вырез из исходника — в пропорции
    рисунка, так что уменьшение изотропное."""
    im = Image.open(path).convert('RGB')
    # Фон рисунка — 252–254, а не 255: после профиля это 1–2 % краски
    # сплошным прямоугольником с жёстким краем вокруг рисунка. Это бумага,
    # а не тон, поэтому белая точка поднимается до 250.
    im = im.point(lambda v: min(255, round(v * 255 / 250)))
    x, y, w, h = back_box(geom, scale)
    cw = round(im.height * w / h)                      # центр исходника в пропорции рисунка
    x0 = (im.width - cw) // 2
    art = im.crop((x0, 0, x0 + cw, im.height)).resize((w, h), Image.LANCZOS)
    out = Image.new('RGB', (geom.cw, geom.ch), 'white')
    out.paste(art, (x, y))
    return out


# ── Раскладка sheet: лист A4 3×3 ─────────────────────────────────────
class Sheet:
    """Лист: страница W×H px, сетка ячеек COLS×ROWS по центру. Ячейка —
    карта (обрезной формат tw×th) плюс по полпромежутка g2 со всех сторон,
    так что ячейки стоят встык, а карты — с промежутком 2·g2. Метки,
    кресты и подпись — только снаружи сетки ячеек."""

    def __init__(self, geom, sheet_bleed_mm, gap_mm=GAP_MM, radius_mm=RADIUS_MM):
        self.k = geom.k
        self.px_mm = geom.px_mm
        self.radius_mm = radius_mm
        self.tw, self.th = geom.tw, geom.th
        self.g2 = round(self.mm(gap_mm) / 2)
        self.cw, self.ch = self.tw + 2 * self.g2, self.th + 2 * self.g2
        gw, gh = self.cw * COLS, self.ch * ROWS

        def fit(mm, grid):   # целые пиксели листа с чётным остатком — сетка встаёт ровно по центру
            n = round(mm * self.px_mm)
            if (n - grid) % 2:
                n += 1 if mm * self.px_mm > n else -1
            return n
        self.W = fit(A4_MM[0] + 2 * sheet_bleed_mm, gw)
        self.H = fit(A4_MM[1] + 2 * sheet_bleed_mm, gh)
        self.gx, self.gy = (self.W - gw) // 2, (self.H - gh) // 2
        assert 2 * self.gx + gw == self.W and 2 * self.gy + gh == self.H
        # край A4 внутри страницы (дробный: страница в целых пикселях)
        self.tx = (self.W - A4_MM[0] * self.px_mm) / 2
        self.ty = (self.H - A4_MM[1] * self.px_mm) / 2
        # полосы полей под метки: от «влёта» до сетки (и не ближе MARK_OFF к карте)
        off = self.mm(MARK_OFF_MM)
        self.band_y = (self.ty + self.mm(SAFE_MM), min(self.gy, self.gy + self.g2 - off))
        self.band_x = (self.tx + self.mm(SAFE_MM), min(self.gx, self.gx + self.g2 - off))
        if min(self.band_y[1] - self.band_y[0], self.band_x[1] - self.band_x[0]) < self.mm(2):
            sys.exit(f'на метки реза не осталось поля: промежуток {gap_mm} мм слишком велик')
        self._outline = None

    def cell(self, i):
        r, c = divmod(i, COLS)
        return self.gx + c * self.cw, self.gy + r * self.ch

    def mm(self, v):
        return v * self.px_mm

    def compose(self, canvases):
        """canvases: до 9 RGB-карт tw×th → RGB-лист, белое вокруг."""
        sheet = Image.new('RGB', (self.W, self.H), 'white')
        for i, im in enumerate(canvases):
            x, y = self.cell(i)
            sheet.paste(im, (x + self.g2, y + self.g2))
        return sheet

    def outline(self):
        """L-маска одной ячейки: точечная рамка по линии реза со
        скруглёнными углами. Центры точек — на границе обрезного формата;
        первая точка — в середине левого верхнего угла, шаг подогнан, чтобы
        контур замкнулся ровно. Рисуется в 4× и ужимается — края сглажены."""
        if self._outline is not None:
            return self._outline
        ss = 4
        s = self.px_mm * ss
        x0 = y0 = self.g2 * ss
        x1, y1 = (self.g2 + self.tw) * ss, (self.g2 + self.th) * ss
        R = self.radius_mm * s

        def arc(cx, cy, a0):
            n = max(8, int(R * math.pi / 2))
            return [(cx + R * math.cos(math.radians(a0 + 90 * t / n)),
                     cy + R * math.sin(math.radians(a0 + 90 * t / n))) for t in range(n + 1)]

        def seg(p, q):
            n = max(1, int(math.dist(p, q)))
            return [(p[0] + (q[0] - p[0]) * t / n, p[1] + (q[1] - p[1]) * t / n) for t in range(1, n)]
        corners = [arc(x0 + R, y0 + R, 180), arc(x1 - R, y0 + R, 270),
                   arc(x1 - R, y1 - R, 0), arc(x0 + R, y1 - R, 90)]
        path = []
        for i, c in enumerate(corners):
            path += c + seg(c[-1], corners[(i + 1) % 4][0])
        pts = np.array(path + path[:1])                    # замкнуть контур
        cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        per = cum[-1]
        n = max(16, round(per / (DOT_PITCH_MM * s)))
        start = R * math.pi / 4                              # первая точка — середина левого верхнего угла
        m = Image.new('L', (self.cw * ss, self.ch * ss), 0)
        d = ImageDraw.Draw(m)
        r = DOT_MM * s / 2
        for j in range(n):
            t = (start + j * per / n) % per
            x, y = np.interp(t, cum, pts[:, 0]), np.interp(t, cum, pts[:, 1])
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        self._outline = m.resize((self.cw, self.ch), Image.BOX)
        return self._outline

    def outlines(self, n):
        """Пунктиры первых n ячеек листа, L-маска листа."""
        m = Image.new('L', (self.W, self.H), 0)
        for i in range(n):
            m.paste(self.outline(), self.cell(i))
        return m

    def marks(self):
        """Метки реза и кресты приводки, маска L. Рисуется левая половина
        и центральная ось, правая получается зеркалом: симметрия по
        построению, при любой толщине линии."""
        m = Image.new('L', (self.W, self.H), 0)
        d = ImageDraw.Draw(m)
        lw = max(2, round(self.mm(LINE_MM) + 0.5))
        lw += lw % 2                                   # чётная — линия встаёт ровно на границу пикселей
        h = lw // 2
        # полосы — полуоткрытые [от, до): последняя строка перед сеткой — до − 1
        (by0, by1), (bx0, bx1) = self.band_y, self.band_x
        ty0, ty1 = math.ceil(by0), math.floor(by1) - 1          # верхнее поле, включительно
        yb0, yb1 = self.H - 1 - ty1, self.H - 1 - ty0           # нижнее — зеркало верхнего
        # вертикальные линии реза: левый и правый край каждой карты; метки сверху и снизу
        for c in range(COLS):
            for x in (self.gx + c * self.cw + self.g2, self.gx + c * self.cw + self.g2 + self.tw):
                if 2 * x > self.W:
                    continue
                for y0, y1 in ((ty0, ty1), (yb0, yb1)):
                    d.rectangle((x - h, y0, x + h - 1, y1), fill=255)
        # горизонтальные линии реза — метки в левом поле
        for r in range(ROWS):
            for y in (self.gy + r * self.ch + self.g2, self.gy + r * self.ch + self.g2 + self.th):
                d.rectangle((math.ceil(bx0), y - h, math.floor(bx1) - 1, y + h - 1), fill=255)

        # кресты приводки: по центру верхнего и нижнего поля, середина левого
        def cross(x, y, band):
            arm = min(self.mm(3.5), band / 2 - lw)
            rad = arm * 0.57
            x, y = round(x * 2) / 2, round(y * 2) / 2
            d.ellipse((x - rad, y - rad, x + rad, y + rad), outline=255, width=lw)
            d.rectangle((x - arm, y - h + 0.5, x + arm, y + h - 0.5), fill=255)
            d.rectangle((x - h + 0.5, y - arm, x + h - 0.5, y + arm), fill=255)
        cx, cy = (self.W - 1) / 2, (by0 + by1) / 2
        cross(cx, cy, by1 - by0)
        cross(cx, self.H - 1 - cy, by1 - by0)
        cross((bx0 + bx1) / 2, (self.H - 1) / 2, bx1 - bx0)
        return ImageChops.lighter(m, m.transpose(Image.FLIP_LEFT_RIGHT))

    def label_box(self):
        """Место подписи: нижнее поле под первой картой — между метками её
        левого и правого края, от «влёта» до сетки."""
        x0 = round(self.gx + self.g2 + self.mm(2))
        x1 = round(self.gx + self.g2 + self.tw - self.mm(2))
        y0 = self.H - math.floor(self.band_y[1])
        y1 = self.H - 1 - math.ceil(self.band_y[0])
        return x0, y0, x1, y1


def to_cmyk(rgb, transform):
    return ImageCms.applyTransform(rgb, transform)


def burn_k(cmyk, mask):
    """Маску — в канал K на 100%, CMY под ней обнулить (белые поля и так 0)."""
    c, m, y, kk = cmyk.split()
    zero = Image.new('L', cmyk.size, 0)
    c, m, y = (Image.composite(zero, ch, mask) for ch in (c, m, y))
    kk = ImageChops.lighter(kk, mask)
    return Image.merge('CMYK', (c, m, y, kk))


def burn_gray(cmyk, mask, level=OUTLINE_K):
    """Маску — в K долей level (серый пунктир); CMY не трогаются."""
    c, m, y, kk = cmyk.split()
    return Image.merge('CMYK', (c, m, y, ImageChops.lighter(kk, mask.point(lambda v: round(v * level)))))


def draw_label(sheet, text):
    x0, y0, x1, y1 = sheet.label_box()
    for pt in (7, 6.5, 6):                             # 6 pt — минимум ottisk
        m = Image.new('L', (sheet.W, sheet.H), 0)
        font = ImageFont.truetype(LABEL_FONT, round(pt / 72 * 300 * sheet.k))
        ImageDraw.Draw(m).text((x0, y1), text, font=font, fill=255, anchor='ls')
        bbox = m.getbbox()
        if bbox and bbox[2] <= x1 and bbox[1] >= y0:
            return m
    raise RuntimeError(f'подпись не влезла в поле: {bbox} vs {(x0, y0, x1, y1)}')


# ── PDF: одна CMYK-картинка на страницу ───────────────────────────────
def pdf_str(s):
    return '(' + s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)') + ')'


def write_pdf(path, pages, k, title, trim_mm=None, page_mm=None, raster_mm=None):
    """pages: CMYK Image страницы, одинаковые объекты кладутся в файл
    один раз. trim_mm — обрезной формат по центру страницы (лист A4);
    None — TrimBox = вся страница (карта в размер). page_mm задаёт страницу,
    raster_mm — размер растра по центру страницы. По умолчанию растр
    занимает всю страницу, размер страницы определяется по пикселям."""
    cache, raw = {}, []
    s = 72 / (300 * k)
    for im in pages:
        if id(im) not in cache:
            assert im.mode == 'CMYK'
            cache[id(im)] = zlib.compress(im.tobytes(), 6)
        w, h = im.size
        wpt, hpt = (page_mm[0] / 25.4 * 72, page_mm[1] / 25.4 * 72) if page_mm else (w * s, h * s)
        if trim_mm:
            tw, th = trim_mm[0] / 25.4 * 72, trim_mm[1] / 25.4 * 72
            trim = ((wpt - tw) / 2, (hpt - th) / 2, (wpt + tw) / 2, (hpt + th) / 2)
        else:
            trim = (0, 0, wpt, hpt)
        rw, rh = (tuple(n * 72 / 25.4 for n in raster_mm) if raster_mm else (wpt, hpt))
        raw.append(dict(data=cache[id(im)], w=w, h=h, media=(0, 0, wpt, hpt), trim=trim,
                        matrix=(rw, 0, 0, rh, (wpt - rw) / 2, (hpt - rh) / 2)))
    write_pdf_raw(path, raw, title)


def write_pdf_raw(path, pages, title):
    """pages: dict(data — Flate-поток CMYK-картинки, w, h — её пиксели,
    media, trim — прямоугольники в pt, matrix — размещение растра). Одинаковые data (один объект)
    кладутся в файл один раз. OutputIntent — зарегистрированное условие
    FOGRA39 без вшитого профиля (8 МБ): для DeviceCMYK этого достаточно,
    профиль у типографии свой."""
    num = lambda v: f'{v:.4f}'.rstrip('0').rstrip('.')
    arr = lambda r: '[' + ' '.join(num(v) for v in r) + ']'
    objs = [None] * 4    # 1 catalog, 2 pages, 3 output intent, 4 info

    def add(body):
        objs.append(body)
        return len(objs)

    def stream(dict_body, data):
        return f'<< {dict_body} /Length {len(data)} >>\nstream\n'.encode() + data + b'\nendstream'

    img_ref, kids = {}, []
    for pg in pages:
        if id(pg['data']) not in img_ref:
            img_ref[id(pg['data'])] = add(stream(
                f'/Type /XObject /Subtype /Image /Width {pg["w"]} /Height {pg["h"]} '
                f'/ColorSpace /DeviceCMYK /BitsPerComponent 8 /Filter /FlateDecode', pg['data']))
        matrix = ' '.join(num(v) for v in pg['matrix'])
        content = add(stream('', f'q {matrix} cm /Im0 Do Q'.encode()))
        kids.append(add(f'<< /Type /Page /Parent 2 0 R /MediaBox {arr(pg["media"])} /BleedBox {arr(pg["media"])} '
                        f'/TrimBox {arr(pg["trim"])} '
                        f'/Resources << /XObject << /Im0 {img_ref[id(pg["data"])]} 0 R >> >> '
                        f'/Contents {content} 0 R >>'.encode()))
    objs[0] = b'<< /Type /Catalog /Pages 2 0 R /OutputIntents [3 0 R] >>'
    objs[1] = f'<< /Type /Pages /Kids [{" ".join(f"{i} 0 R" for i in kids)}] /Count {len(kids)} >>'.encode()
    objs[2] = (b'<< /Type /OutputIntent /S /GTS_PDFX /OutputConditionIdentifier (FOGRA39) '
               b'/OutputCondition (Coated FOGRA39 \\(ISO 12647-2:2004\\)) '
               b'/RegistryName (http://www.color.org) /Info (Coated FOGRA39) >>')
    now = datetime.datetime.now().strftime('D:%Y%m%d%H%M%S')
    objs[3] = (f'<< /Title {pdf_str(title)} /Producer (tools/build-print-sheets.py) '
               f'/CreationDate ({now}) /ModDate ({now}) /Trapped /False >>').encode()

    out = io.BytesIO()
    out.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f'{i} 0 obj\n'.encode() + body + b'\nendobj\n')
    xref = out.tell()
    out.write(f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n'.encode())
    for o in offsets:
        out.write(f'{o:010d} 00000 n \n'.encode())
    fid = os.urandom(16).hex()
    out.write(f'trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info 4 0 R /ID [<{fid}> <{fid}>] >>\n'
              f'startxref\n{xref}\n%%EOF\n'.encode())
    with open(path, 'wb') as f:
        f.write(out.getvalue())


def split_pdf(path, limit_mb):
    """Режет готовый PDF на части не больше limit_mb (вложения почты: у
    Gmail 25 МБ на письмо). Порядок страниц сохраняется, страница не
    дробится; поток картинки, размеры и TrimBox копируются байт в байт,
    после записи каждая часть сверяется с исходником."""
    import fitz
    src = fitz.open(path)
    nums = lambda key, x: tuple(float(v) for v in src.xref_get_key(x, key)[1].strip('[]').split())
    pages, streams = [], {}
    for p in src:
        x = p.get_images(full=True)[0][0]
        if x not in streams:                               # повторы карт — один поток, как в исходнике
            streams[x] = src.xref_stream_raw(x)
        # Сохраняем размещение картинки, включая дробную поправку белых полей.
        rect = fitz.Rect(p.get_image_info()[0]['bbox']) * ~p.transformation_matrix
        pages.append(dict(data=streams[x], w=int(src.xref_get_key(x, 'Width')[1]),
                          h=int(src.xref_get_key(x, 'Height')[1]),
                          matrix=(rect.width, 0, 0, rect.height, rect.x0, rect.y0),
                          media=nums('MediaBox', p.xref), trim=nums('TrimBox', p.xref)))
    title = src.metadata.get('title') or ''
    limit = limit_mb * 1e6 - 100_000                      # запас на обвязку PDF
    groups, cur, size, held = [], [], 0, set()
    for i, pg in enumerate(pages):
        add = 0 if id(pg['data']) in held else len(pg['data'])
        if cur and size + add > limit:
            groups.append(cur)
            cur, size, held = [], 0, set()
            add = len(pg['data'])
        cur.append(i)
        held.add(id(pg['data']))
        size += add
    groups.append(cur)
    base = os.path.splitext(path)[0]
    out = []
    for n, g in enumerate(groups, 1):
        part = f'{base}_part{n:02d}of{len(groups):02d}.pdf'
        write_pdf_raw(part, [pages[i] for i in g], f'{title} — part {n}/{len(groups)}')
        d = fitz.open(part)
        assert len(d) == len(g), part
        for pp, i in zip(d, g):
            x = pp.get_images(full=True)[0][0]
            assert d.xref_stream_raw(x) == pages[i]['data'], f'{part}: стр. {i + 1} не совпала с исходником'
            assert abs(pp.trimbox.width - src[i].trimbox.width) < 0.01, f'{part}: TrimBox стр. {i + 1}'
            rect = fitz.Rect(pp.get_image_info()[0]['bbox'])
            assert abs(rect - fitz.Rect(src[i].get_image_info()[0]['bbox'])) < 0.01, f'{part}: размещение стр. {i + 1}'
        d.close()
        mb = os.path.getsize(part) / 1e6
        assert mb <= limit_mb or len(g) == 1, f'{part}: {mb:.1f} МБ'
        out.append(part)
        print(f'  {os.path.basename(part)}: стр. {g[0] + 1}–{g[-1] + 1}, {mb:.1f} МБ')
    return out


# ── Самопроверка ──────────────────────────────────────────────────────
def check_pdf(path, rasters, k, trim_mm=None, page_mm=None, raster_mm=None):
    """Перечитывает PDF: размер страницы (page_mm, если задан), TrimBox
    (trim_mm по центру или вся страница), на странице ровно одна
    CMYK-картинка 300·k ppi (при page_mm — в пределах 0,5 %), ни шрифтов,
    ни текста, ни векторов, и пиксели картинки совпадают с собранной
    страницей байт в байт."""
    import fitz
    doc = fitz.open(path)
    assert len(doc) == len(rasters), f'{path}: {len(doc)} стр., ждал {len(rasters)}'
    decoded, wanted = {}, {}
    for n, (page, im) in enumerate(zip(doc, rasters), 1):
        where = f'{os.path.basename(path)} стр. {n}'
        tb, pr = page.trimbox, page.rect
        tw, th = (trim_mm[0] / 25.4 * 72, trim_mm[1] / 25.4 * 72) if trim_mm else (pr.width, pr.height)
        assert abs(tb.width - tw) < 0.01 and abs(tb.height - th) < 0.01, f'{where}: TrimBox {tb}'
        assert abs((tb.x0 + tb.x1) - pr.width) < 0.01, f'{where}: TrimBox не по центру'
        imgs = page.get_images(full=True)
        assert len(imgs) == 1, f'{where}: картинок {len(imgs)}'
        assert not page.get_fonts(), f'{where}: шрифты {page.get_fonts()}'
        assert not page.get_text().strip(), f'{where}: есть текст'
        assert not page.get_drawings(), f'{where}: есть векторы'
        if page_mm:
            assert abs(pr.width - page_mm[0] / 25.4 * 72) < 0.01 and abs(pr.height - page_mm[1] / 25.4 * 72) < 0.01, \
                f'{where}: страница {pr.width / 72 * 25.4:.2f}×{pr.height / 72 * 25.4:.2f} мм, ждал {page_mm}'
        xref, _, w, h, bpc, cs = imgs[0][:6]
        assert cs == 'DeviceCMYK' and bpc == 8 and (w, h) == im.size, f'{where}: {cs} {bpc} {w}×{h}'
        rect = fitz.Rect(page.get_image_info()[0]['bbox'])
        if raster_mm:
            rw, rh = (n * 72 / 25.4 for n in raster_mm)
            assert abs(rect.width - rw) < 0.001 and abs(rect.height - rh) < 0.001, f'{where}: размер растра {rect}'
            assert abs(rect.x0 + rect.x1 - pr.width) < 0.001 and abs(rect.y0 + rect.y1 - pr.height) < 0.001, \
                f'{where}: растр не по центру {rect}'
        for ppi in (w / (rect.width / 72), h / (rect.height / 72)):
            tol = 300 * k * 0.005 if page_mm else 0.01
            assert abs(ppi - 300 * k) < tol, f'{where}: {ppi:.2f} ppi'
        if xref not in decoded:
            pix = fitz.Pixmap(doc, xref)
            assert pix.n == 4, where
            decoded[xref] = pix.samples
        if id(im) not in wanted:
            wanted[id(im)] = im.tobytes()
        assert decoded[xref] == wanted[id(im)], f'{where}: пиксели в PDF не совпали со страницей'
    doc.close()


def check_cut_safe(pages, geom, names):
    """Ни у одной карты краска не подходит к резу ближе geom.safe_mm.
    Возвращает наименьшее поле в мм."""
    mx, my = geom.margins_mm
    dx, dy = geom.frame_mm[0] / geom.cw, geom.frame_mm[1] / geom.ch
    worst = None
    for im, name in zip(pages, names):
        a = np.array(im).max(axis=2) > 0
        ys, xs = np.nonzero(a)
        x = min(xs.min(), geom.tw - 1 - xs.max()) - geom.ox
        y = min(ys.min(), geom.th - 1 - ys.max()) - geom.oy
        m = min(mx + x * dx, my + y * dy)
        assert m >= geom.safe_mm - 1e-6, f'{name}: краска в {m:.2f} мм от реза, нужно не меньше {geom.safe_mm:g}'
        worst = m if worst is None else min(worst, m)
    return worst


def check_back_white(back_canvas_cmyk, geom, scale):
    """Фон рисунка рубашки белый, а не бледная плашка: кайма прямоугольника
    рисунка шириной 2 px почти вся без краски."""
    x, y, w, h = back_box(geom, scale)
    x, y = x + geom.ox, y + geom.oy
    fr = np.array(back_canvas_cmyk)[y:y + h, x:x + w].max(axis=2) > 0
    ring = np.concatenate([fr[:2].ravel(), fr[-2:].ravel(), fr[:, :2].ravel(), fr[:, -2:].ravel()])
    assert ring.mean() < 0.1, f'фон рубашки не белый: {ring.mean():.0%} каймы рисунка в краске'


def check_registration(faces, back, sheet, marks, face_cards, back_card, transform):
    """Раскладка sheet: лицо ↔ рубашка при перевороте по длинной стороне.
    1) ячейки зеркальны: ячейка (r, c) лица и (r, COLS-1-c) рубашки
       занимают на листе одно и то же место;
    2) в каждой ячейке каждого листа стоит ровно своя карта и ровно на своём
       месте — пиксель в пиксель с отдельно переведённой в CMYK картой;
       сдвиг на 1 px (0,08 мм) не пройдёт;
    3) метки и кресты на каждом листе зеркальны сами себе и одинаковы на
       лицах и рубашке (подпись из сравнения вырезается);
    4) вне сетки нет никакой краски, кроме меток и подписи."""
    for i in range(COLS * ROWS):
        r, c = divmod(i, COLS)
        (xf, yf), (xb, yb) = sheet.cell(i), sheet.cell(r * COLS + COLS - 1 - c)
        assert (xf, yf) == (sheet.W - xb - sheet.cw, yb), f'ячейка {i + 1}: лицо и рубашка разъехались'

    cache = {}

    def expected(canvas, outlined):
        if (id(canvas), outlined) not in cache:
            cell = Image.new('RGB', (sheet.cw, sheet.ch), 'white')
            cell.paste(canvas, (sheet.g2, sheet.g2))
            cell = to_cmyk(cell, transform)
            cache[id(canvas), outlined] = np.array(burn_gray(cell, sheet.outline()) if outlined else cell)
        return cache[id(canvas), outlined]
    blank = np.zeros((sheet.ch, sheet.cw, 4), np.uint8)
    sheets = [('рубашки', back, [back_card] * (COLS * ROWS), False)]
    sheets += [(f'лица {n}', f, cards, True) for n, (f, cards) in enumerate(zip(faces, face_cards), 1)]
    for name, im, cards, outlined in sheets:
        a = np.array(im)
        for i in range(COLS * ROWS):
            x, y = sheet.cell(i)
            want = expected(cards[i], outlined) if i < len(cards) else blank
            assert np.array_equal(a[y:y + sheet.ch, x:x + sheet.cw], want), \
                f'{name}, ячейка {i + 1}: карта не на своём месте или не та'

    x0, y0, x1, y1 = sheet.label_box()
    keep = np.ones((sheet.H, sheet.W), bool)
    keep[sheet.gy:sheet.H - sheet.gy, sheet.gx:sheet.W - sheet.gx] = False
    keep[y0 - sheet.k * 10:y1 + sheet.k * 10, x0:x1] = False
    k_marks = np.array(marks) > 0
    for name, im, _, _ in sheets:
        a = np.array(im)
        kch = (a[..., 3] > 0) & keep
        assert np.array_equal(kch, k_marks & keep), f'{name}: метки не совпали с эталоном'
        assert np.array_equal(kch, np.fliplr(kch)), f'{name}: метки несимметричны'
        assert not ((a.max(axis=2) > 0) & keep & ~k_marks).any(), f'{name}: краска вне сетки и меток'


_proof = []

def soft_proof(cmyk, width_px):
    if not _proof:
        _proof.append(ImageCms.buildTransform(ImageCms.getOpenProfile(ICC), ImageCms.createProfile('sRGB'),
                                              'CMYK', 'RGB', renderingIntent=ImageCms.Intent.PERCEPTUAL))
    rgb = ImageCms.applyTransform(cmyk, _proof[0])
    return rgb.resize((width_px, round(rgb.height * width_px / rgb.width)), Image.LANCZOS)


def contact_sheet(cards, thumb_w, cols):
    """Обзор карт сеткой на сером: soft-proof, край карты = линия реза."""
    thumbs = [soft_proof(c, thumb_w) for c in cards]
    th = thumbs[0].height
    rows = -(-len(thumbs) // cols)
    gap = 8
    out = Image.new('RGB', (cols * (thumb_w + gap) + gap, rows * (th + gap) + gap), '#9a9a9a')
    for i, t in enumerate(thumbs):
        out.paste(t, (gap + (i % cols) * (thumb_w + gap), gap + (i // cols) * (th + gap)))
    return out


# ── main ──────────────────────────────────────────────────────────────
def main(default_deck=None):
    ap = argparse.ArgumentParser(description='Печать карт. Каждая колода получает отдельные PDF лиц и рубашки.')
    if default_deck:
        ap.set_defaults(deck=default_deck)
    else:
        ap.add_argument('--deck', choices=(*BACKS, 'all'),
                        help='cards — игровые карты, chars — персонажи, roles — роли, all — все три пары. '
                             'С этим ключом печатается полный тираж по qty. Без ключа — проба игровых карт.')
    ap.add_argument('--lang', choices=('en', 'ru'), default='en')
    ap.add_argument('--layout', choices=('card', 'sheet'), default='card',
                    help='card — страница = карта 56×87 (типография делает спуск сама); sheet — листы A4 3×3')
    ap.add_argument('--per-group', type=int, help='разных названий из группы игровых карт (проба — 5, 0 — все)')
    ap.add_argument('--ids', type=int, nargs='+', help='конкретные ID вместо отбора по группам')
    ap.add_argument('--qty', action='store_true', help='каждую карту — в количестве qty')
    ap.add_argument('--exclude', type=int, nargs='+', default=[], help='ID, которые в этот раз не печатать')
    ap.add_argument('--drafts', action='store_true', help='печатать и черновики (тег draft)')
    ap.add_argument('--dpi', type=int, choices=(300, 600), default=300)
    ap.add_argument('--back-scale', type=float, default=BACK_SCALE, help='доля кадра под рисунок рубашки (по умолчанию 1)')
    ap.add_argument('--back', help='своя рубашка для одной колоды (по умолчанию выбирается по группе)')
    ap.add_argument('--safe-mm', type=float, default=CUT_SAFE_MM,
                    help='белое поле внутри реза с каждой стороны, мм (по умолчанию %(default)g, рамка 53×84 мм). '
                         '0 — натуральная маска 611×978 при 300 ppi с полем около 2,1 мм')
    ap.add_argument('--combined', action='store_true', help='sheet: лица и рубашки в одном PDF вперемежку')
    ap.add_argument('--sheet-bleed', type=float, default=5.0, help='sheet: белый вылет листа, мм (ottisk: 5)')
    ap.add_argument('--gap', type=float, default=GAP_MM, help='sheet: промежуток между картами, мм')
    ap.add_argument('--radius', type=float, default=RADIUS_MM, help='sheet: радиус скругления углов пунктира, мм')
    ap.add_argument('--out', default='print', help='папка для PDF')
    ap.add_argument('--name', help='база имени файлов для одной колоды вместо <колода>_<язык>_<дата>')
    ap.add_argument('--preview', help='папка для PNG soft-proof')
    ap.add_argument('--split', metavar='PDF', help='не собирать, а порезать готовый PDF на части под почту')
    ap.add_argument('--split-mb', type=float, default=20, help='предел части для --split, МБ (Gmail — 25 на письмо)')
    a = ap.parse_args()
    k = a.dpi // 300
    if a.split:
        print(f'{a.split} -> части до {a.split_mb:g} МБ')
        split_pdf(a.split, a.split_mb)
        return

    if a.deck == 'all' and (a.layout != 'card' or a.ids or a.per_group or a.back or a.name):
        ap.error('--deck all собирает три полных пары с собственными рубашками и именами. Для выборки укажите одну колоду.')
    if a.combined and a.layout != 'sheet':
        ap.error('--combined — только для --layout sheet')
    if not 0 < a.back_scale <= 1:
        ap.error('--back-scale должен быть больше 0 и не больше 1')
    try:
        geom = CardGeom(k, a.safe_mm)
    except ValueError as e:
        ap.error(str(e))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:   # колода — из самой картотеки, как её видит браузер
        b = p.chromium.launch(executable_path=CHROME)
        pg = b.new_page()
        pg.add_script_tag(path='js/cards.js')
        cards = pg.evaluate('() => CARDS')
        b.close()
    if a.ids and not a.deck:
        decks = {deck_for(c) for c in cards if c['id'] in a.ids}
        if len(decks) > 1:
            ap.error('--ids: карты с разными рубашками нужно печатать отдельно')
        a.deck = next(iter(decks), 'cards')
    if a.per_group is None:
        a.per_group = 0 if a.deck else 5
    if a.deck and not a.ids:
        a.qty = True
    today = datetime.date.today().isoformat()
    for deck in (BACKS if a.deck == 'all' else [a.deck or 'cards']):
        picked = select(cards, a.lang, a.per_group, a.ids, a.qty, set(a.exclude), a.drafts, deck)
        build_deck(a, geom, deck, picked, today)


def build_deck(a, geom, deck, picked, today):
    k = geom.k
    if not picked:
        sys.exit(f'{deck}: нечего печатать')
    back_path = a.back or BACKS[deck]
    print(f'{deck} — {back_path}', flush=True)
    shown = (lambda c: c.get('enDesc') or c.get('desc') or '') if a.lang == 'en' else (lambda c: c.get('desc') or '')
    todo = [c['id'] for c in {c['id']: c for c in picked}.values() if 'TODO' in shown(c)]
    if todo:
        print('внимание: в тексте карт есть «TODO», он уйдёт в печать — ' + ', '.join(f'#{i}' for i in todo))
    prefix = deck if a.layout == 'card' else ('sheets' if deck == 'cards' else f'sheets_{deck}')
    sample = f'_test{a.per_group}' if deck == 'cards' and a.per_group and not a.ids else ''
    name = a.name or f'{prefix}_{a.lang}{sample}_{today}'
    kinds = len({c['id'] for c in picked})
    if a.layout == 'card':
        print(f'{len(picked)} карт ({kinds} видов) -> {len(picked)} стр. 56×87 мм, {a.dpi} ppi, {a.lang.upper()}')
    else:
        print(f'{len(picked)} карт -> {-(-len(picked) // (COLS * ROWS))} лист(ов) A4, {a.dpi} ppi, {a.lang.upper()}')

    shots = render(picked, a.lang, geom)
    to_cmyk_t = ImageCms.buildTransform(ImageCms.createProfile('sRGB'), ImageCms.getOpenProfile(ICC),
                                        'RGB', 'CMYK', renderingIntent=ImageCms.Intent.PERCEPTUAL)
    canvases = {cid: geom.canvas(im) for cid, im in shots.items()}
    back_canvas = geom.canvas(back_image(geom, a.back_scale, back_path))
    os.makedirs(a.out, exist_ok=True)
    f_pdf = os.path.join(a.out, f'{name}_faces.pdf')

    if a.layout == 'card':
        cmyk = {cid: to_cmyk(c, to_cmyk_t) for cid, c in canvases.items()}
        faces = [cmyk[c['id']] for c in picked]           # повторы — тот же объект, в PDF один поток
        back = to_cmyk(back_canvas, to_cmyk_t)
        b_pdf = os.path.join(a.out, f'{name}_back.pdf')
        sizes = dict(page_mm=TRIM_MM, raster_mm=geom.raster_mm)
        write_pdf(f_pdf, faces, k, f'Samurai vs Ninja - {deck} - faces ({a.lang.upper()})', **sizes)
        write_pdf(b_pdf, [back], k, f'Samurai vs Ninja - {deck} - back', **sizes)
        check_pdf(f_pdf, faces, k, **sizes)
        check_pdf(b_pdf, [back], k, **sizes)
        check_back_white(back, geom, a.back_scale)
        least = check_cut_safe(list(cmyk.values()) + [back], geom, [f'#{cid}' for cid in cmyk] + ['рубашка'])
        desc = f', описания {DESC_PT[deck]} pt' if deck in DESC_PT else ''
        print(f'страница = карта {TRIM_MM[0]:g} x {TRIM_MM[1]:g} мм ({geom.tw} x {geom.th} px), TrimBox = страница; '
              f'рамка {geom.frame_mm[0]:g} x {geom.frame_mm[1]:g} мм, '
              f'поля {geom.margins_mm[0]:.2f} / {geom.margins_mm[1]:.2f} мм{desc}')
        print(f'проверка: одна CMYK-картинка на страницу, ни шрифтов, ни векторов; '
              f'краска не ближе {least:.2f} мм к резу (нужно {geom.safe_mm:g}) — OK')
        if a.preview:
            os.makedirs(a.preview, exist_ok=True)
            if deck == 'cards':
                overview = contact_sheet(list(cmyk.values()), 220, min(9, kinds))
            else:
                overview = contact_sheet(faces, 370, 3 if deck == 'chars' else 4)
            overview.save(os.path.join(a.preview, f'{name}_faces.png'))
            soft_proof(back, geom.tw).save(os.path.join(a.preview, f'{name}_back.png'))
            soft_proof(faces[0], geom.tw).save(os.path.join(a.preview, f'{name}_card1_actual.png'))
    else:
        sheet = Sheet(geom, a.sheet_bleed, a.gap, a.radius)
        marks = sheet.marks()
        per = COLS * ROWS
        chunks = [picked[i:i + per] for i in range(0, len(picked), per)]
        faces, face_cards = [], []
        for n, chunk in enumerate(chunks, 1):
            face_cards.append([canvases[c['id']] for c in chunk])
            cmyk = burn_k(to_cmyk(sheet.compose(face_cards[-1]), to_cmyk_t), marks)
            cmyk = burn_gray(cmyk, sheet.outlines(len(chunk)))
            label = f'Samurai vs Ninja · {a.lang.upper()} · {a.name or "faces"} {n}/{len(chunks)} · {today}'
            faces.append(burn_k(cmyk, draw_label(sheet, label)))
        back = burn_k(to_cmyk(sheet.compose([back_canvas] * per), to_cmyk_t), marks)
        if a.combined:                                     # лист лиц, лист рубашек, … — под дуплекс
            f_pdf = b_pdf = os.path.join(a.out, f'{name}.pdf')
            pages = [pg for f in faces for pg in (f, back)]
            write_pdf(f_pdf, pages, k, f'Samurai vs Ninja — {name} ({a.lang.upper()})', trim_mm=A4_MM)
            check_pdf(f_pdf, pages, k, A4_MM)
        else:
            b_pdf = os.path.join(a.out, f'{name}_backs.pdf')
            write_pdf(f_pdf, faces, k, f'Samurai vs Ninja — faces ({a.lang.upper()})', trim_mm=A4_MM)
            write_pdf(b_pdf, [back], k, 'Samurai vs Ninja — backs', trim_mm=A4_MM)
            check_pdf(f_pdf, faces, k, A4_MM)
            check_pdf(b_pdf, [back], k, A4_MM)
        check_registration(faces, back, sheet, marks, face_cards, back_canvas, to_cmyk_t)
        check_back_white(to_cmyk(back_canvas, to_cmyk_t), geom, a.back_scale)
        mm = lambda v: v / sheet.px_mm
        print(f'страница {mm(sheet.W):.2f} x {mm(sheet.H):.2f} мм, TrimBox A4; '
              f'карта {mm(sheet.tw):.2f} x {mm(sheet.th):.2f} мм, углы R {sheet.radius_mm:g}, '
              f'промежуток {mm(2 * sheet.g2):.2f} мм; от края A4 до карт '
              f'{mm(sheet.gx + sheet.g2 - sheet.tx):.2f} мм слева/справа, {mm(sheet.gy + sheet.g2 - sheet.ty):.2f} мм сверху/снизу')
        print('проверка: одна CMYK-картинка на страницу, ни шрифтов, ни векторов; '
              'метки и сетка зеркальны, рубашка ложится на каждое лицо — OK')
        if a.preview:
            os.makedirs(a.preview, exist_ok=True)
            for n, f in enumerate(faces, 1):
                soft_proof(f, 1600).save(os.path.join(a.preview, f'{name}_faces_{n}.png'))
            soft_proof(back, 1600).save(os.path.join(a.preview, f'{name}_backs.png'))
            # «на просвет»: лицо 1 и отражённая рубашка, перемножены
            light = ImageChops.multiply(soft_proof(faces[0], 1600),
                                        soft_proof(back, 1600).transpose(Image.FLIP_LEFT_RIGHT))
            light.save(os.path.join(a.preview, f'{name}_registration.png'))

    print(f_pdf)
    if b_pdf != f_pdf:
        print(b_pdf)


if __name__ == '__main__':
    main()
