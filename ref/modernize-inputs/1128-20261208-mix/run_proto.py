from pathlib import Path
from PIL import Image
import ast
import json
import subprocess
import sys
import shutil

root = Path('C:/ninja_samurai/cardboard')
work = Path(__file__).resolve().parent
source = root / 'ref/modernize-previews/20261208_003359_modernize-1128-four-options-20261208.png'
im = Image.open(source).convert('RGB')
w, h = im.size
left = work / 'selected-top-left.jpg'
right = work / 'selected-top-right.jpg'
im.crop((4, 4, w//2-3, h//2-3)).save(left, quality=92)
im.crop((w//2+3, 4, w-4, h//2-3)).save(right, quality=92)
previous = ast.parse((root / 'ref/modernize-inputs/1128-20261208/run_proto.py').read_text(encoding='utf-8'))
style = next(ast.literal_eval(n.value) for n in previous.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='style' for t in n.targets))
prompt = ' '.join([
    'One single sheet divided into a 2 by 2 grid of four separate equal portrait panels with a thin black gutter, each panel a self-contained 7:10 illustration. USER REQUEST: mix the two selected versions in references 1 and 2, making FOUR distinct hybrids. Reference 1 is the close vivid red-armour version with an orange sun and rays; reference 2 is the more open steel-blue-cloud battlefield version. These are the SAME three characters performing the SAME action. Preserve their identities and the original spear strike in every panel. Blend the expressive large faces, rich crimson armour and fiery orange graphic accent of reference 1 with the airy ivory and steel-blue sky, spatial clarity and complete action of reference 2. Do not add any new character, weapon, architecture, symbol, power, landscape or different event. References 3 and 4 guide line quality, material detail and clear figure staging only.',
    'KEEP in ALL FOUR panels: the red-armoured Japanese spearman with tied black hair and white streaming headband at centre-left lunging right, gripping one long wooden yari in both hands; the masked black ninja at right recoils from the spear at his upper chest, with only one small stylized red impact flash; the allied samurai behind at left, black-and-gold armour with red sash and katana angled down. Exactly these three figures; faces readable and expressive, allied observer subordinate. No exposed wound or graphic gore. Preserve the shaft continuity, the two hands gripping it and the spear point touching the ninja rather than missing him. Avoid the arm tangles of a confused group. Give the ninja deep steel-blue planes and pale blue edge highlights inside the black silhouette, not a solid black mass.',
    'TOP-LEFT hybrid: medium close view, halfway between the two selected reference framings, lead samurai from mid-thigh up with the two companions at his sides. The large orange semicircle and a FEW broad ivory sun rays sit behind the lead samurai\'s upper body, surrounded by expansive pale steel-blue sky and soft ivory clouds. Faces and spear carry the drama, orange graphic accent occupies about one quarter of the background, blue sky remains plainly visible. A gentle low camera angle and nearly horizontal spear.',
    'TOP-RIGHT hybrid: expanded version of the close reference, showing the dynamic bent-knee stance of reference 2 while making the main spearman larger than in reference 2. Three-quarter full figure staging with all feet ending above the bottom 18 percent; slightly high eye level. Ivory sky with steel-blue smoke curls, a clean orange rising sun partly behind a cloud at upper right; no long radiating rays. The red armour, streaming headband and shaft make one strong sweeping diagonal left to right.',
    'BOTTOM-LEFT hybrid: the most intimate of these four, large expressive faces and clearly separated hands at the spear, the same strong foreshortened red shoulder from reference 1. Give the three figures the layered depth and cool blue atmosphere of reference 2. Orange is restricted to a slim sun arc behind the central samurai and small warm highlights on the armour, while the background is predominantly light ivory with broad steel-blue cloud shapes. Camera at face height, ninja face at upper right, lead face at upper centre-left; long headband tails sweep sideways rather than into upper-left icon area.',
    'BOTTOM-RIGHT hybrid: medium action view, the red spearman and black ninja equally large and forming one connected diagonal silhouette, ally visible behind left. Lower camera angle brings the red armour forward but retains the airy ground and sky of reference 2. Large orange sun peeks through one broad steel-blue cloud; two or three wide orange rays travel behind the figures towards the upper right. Cooler blue secondary shadows, strong red focal figure, sparse graphic background.',
    'ALL FOUR share the same limited hybrid palette: lacquer crimson red, vivid orange, ivory white, steel blue, charcoal black, warm skin beige and pale gold. Only these colours, no other hues. Do not make a green or purple variant. Keep each variant visibly a mix of BOTH references, never simply copy one source. At least 30 percent of each panel is a bright light value with no hatching. Cool sky, bright ivory open ground and cloth are large light shapes; red armour remains saturated. No dark global wash.',
    style,
    'Composition for EVERY panel: stage the spear contact, all faces and hands well above the lower quarter. Set the group higher on the panel so the eye line is near the upper third, not the middle. All meaningful anatomy and weapon tips must clear the lower 18 percent; the lower 18 percent is continuous neutral sandy ground with the SAME ground colour and sparse natural strokes as immediately above it, not a separate blank strip or graphic rectangle. In medium close framings the group can exit through the side edges above that safe zone, rather than filling the entire bottom edge. Keep a calm pale open field in the top-left corner. The connected central pair fills at least half of the useful upper frame; detail belongs to their lamellar lacing, rivets, fingers, hair and cloth folds, never a busy background. No extra props, no tiny figures or battlefield crowds. Rendering: clean flat fills, crisp ink contours, broad stepped shadows with alternating cool highlights and dark folds; engraved clean line hatching only on the main figures. Absolutely no paper grain, no film noise, no stipple or distressed texture. No text anywhere, no title, no letters or numbers, no icons, no banner or lower box, no card UI. Draw this four-panel hybrid sheet.'
])
assert '\n' not in prompt and '"' not in prompt
refs = [left, right, root / 'ref/modernized_sample.png', root / 'ref/sheet_figures.jpg']
(work / 'proto-spec.json').write_text(json.dumps([dict(name='modernize-1128-mix-top-four-20261208',prompt=prompt,refs=list(map(str,refs)))], ensure_ascii=False, indent=2),encoding='utf-8')
(work / 'prompt.txt').write_text(prompt,encoding='utf-8')
args = [sys.executable, str(Path.home() / '.Codex/imagegen/archive_modernize.py'), 'run', '1128', '--', prompt, '--name', 'modernize-1128-mix-top-four-20261208', '--size', '688x976', '--model', 'sol', '--effort', 'high', '--timeout', '1200']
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
