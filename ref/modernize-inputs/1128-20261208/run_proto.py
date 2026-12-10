from pathlib import Path
from PIL import Image
import json
import subprocess
import sys
import shutil

root = Path('C:/ninja_samurai/cardboard')
work = Path(__file__).resolve().parent
original = work / 'original-1128.jpg'
im = Image.open(root / 'cards/card_1128_sashizu.png').convert('RGB')
im.thumbnail((1200, 1200))
im.save(original, quality=90)
style = 'Style: Contemporary inked comic illustration with Japanese printmaking influence. Build each scene around one dominant subject or a tightly connected group, with one gesture, object or posture that makes the card\'s action immediately readable. Use crisp ink contours, broad mostly flat colour shapes and clear stepped shadows. Concentrate fine hatching and patterned detail where they describe the subject\'s materials. Give the main silhouette a broad, quieter field to read against and separate deeper planes by value and scale. Make the strongest colour accent serve the action. Give each card a recognisable silhouette and a colour key suited to its scene. Use the reference sheet for line, colour and detail treatment.'
prompt = ' '.join([
    'One single sheet divided into a 2 by 2 grid of four separate portrait panels of equal size, separated by a thin black gutter. Each panel is a complete 7:10 illustration, not a single scene split across panels. Modernize the original illustration in attached image 1, preserving the recognizable event and key people in ALL FOUR panels: a fierce Japanese samurai with tied black hair, white headband with streaming tails, red lacquered lamellar armour and red sash lunges with a long wooden yari spear gripped in BOTH hands, striking the upper chest of a black-clad masked ninja at right who recoils backwards. A second allied samurai with black hair, dark armour with gold lacing and a red sash stands at the left behind the spearman, watching the attack with his katana angled down. Keep the allied observer subordinate, with the tightly connected spearman and ninja as one dominant readable group. Show a single small stylized red impact splash at the spear point, no exposed wound or gore. No additional people or crowd. Keep all three faces readable. Image 1 supplies the event and identity only; image 2 supplies mandatory modern graphic style; image 3 supplies staging and group silhouette. Vary only camera distance, angle, light and colour key as specified:',
    'TOP-LEFT panel: tight three-quarter waist-up close view of the spearman lunging left to right, his white headband tails sweep left and the ninja recoils into the right edge, allied observer at left shoulder level. Colors: Crimson Sunrise - crimson red, orange, ivory white, warm beige, black, steel gray, gold. A broad ivory sky field behind the figures with an orange rising-sun arc; red armour the strongest accent. Only these colors, no other hues.',
    'TOP-RIGHT panel: slightly high diagonal medium view, the spear slopes gently down to the right into the ninja, allied observer remains clearly visible at left; create a cool blue daylight battlefield and pale ivory clouds. Colors: Iron Fortress - gunmetal gray, steel blue, ivory white, dark brown, black, gold, with the original red lacquer armour retained as the single vivid accent. Only these colors, no other hues. Ivory sky is the majority background, with steel blue distant smoke, no dark wash.',
    'BOTTOM-LEFT panel: lower eye level, main pair almost full length but entirely above the lower 15 percent, a strong broad attack silhouette; allied observer on left behind them, spearman diagonally forward. Colors: Jade Signal - pale jade, ivory white, deep teal, vermillion red, charcoal black, warm beige, pale gold. Only these colors, no other hues. A broad pale jade smoke oval separates red armour and charcoal ninja, ivory sand below; keep green background conspicuous.',
    'BOTTOM-RIGHT panel: over the allied observer\'s left flank without obscuring his face, closer view of the spearman\'s hands and long spear crossing the frame toward the recoiling ninja, intense crossed gazes above the shaft. Colors: Violet Oath - pale lavender, bone white, cobalt blue, crimson red, charcoal black, honey gold, warm beige. Only these colors, no other hues. Broad pale lavender sky and a large flat bone-white disc form the quiet backdrop. Make the lavender and cobalt genuinely visible, not replaced by yellow.',
    style,
    'Each panel: the connected main pair fills at least half the frame, richly detailed lamellar lacing, rivets, hair strands and cloth folds with crisp ink hatching localized to those figures. Surroundings stay simple: one broad flat pale field behind the action, no tiny banners, no tower, no landscape panorama. At least one fifth of each panel remains light and without linework. Keep the upper-left corner quiet for later icons. Every important detail, face, hand, spear tip and foot is in the upper 85 percent of its own panel. The bottom 15 percent is neutral ground continuing the same scene with a few natural sand strokes, no figures or objects, no separate blank band. Rendering requirement: perfectly clean flat colour fills and hard crisp black outlines, no paper grain, no speckling, no stipple, no film noise, no scratches or distressed overlay, no colour mottling; clean deliberate engraved hatching on armour is allowed. No text and no lettering anywhere, no title banner, no frames, no lower text boxes, no icons, no graphic UI. Draw this sheet.'
])
assert '\n' not in prompt and '"' not in prompt
refs = [original, root / 'ref/modernized_sample.png', root / 'ref/sheet_scenes.jpg']
(work / 'proto-spec.json').write_text(json.dumps([dict(name='modernize-1128-four-options-20261208',prompt=prompt,refs=list(map(str,refs)))], ensure_ascii=False, indent=2),encoding='utf-8')
(work / 'prompt.txt').write_text(prompt,encoding='utf-8')
args = [sys.executable, str(Path.home() / '.Codex/imagegen/archive_modernize.py'), 'run', '1128', '--', prompt, '--name', 'modernize-1128-four-options-20261208', '--size', '688x976', '--model', 'sol', '--effort', 'high', '--timeout', '1200']
for ref in refs:
    args += ['--ref', str(ref)]
result = subprocess.run(args, stdout=subprocess.PIPE, text=True, encoding='utf-8')
print(result.stdout, end='', flush=True)
if result.returncode:
    raise SystemExit(result.returncode)
out = Path(result.stdout.strip().splitlines()[-1])
dest = root / 'ref/modernize-previews' / out.name
dest.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(out, dest)
(work / 'result.txt').write_text(str(dest),encoding='utf-8')
print('DELIVERY: ' + str(dest), flush=True)
