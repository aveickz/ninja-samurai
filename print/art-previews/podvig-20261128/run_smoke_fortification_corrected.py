import importlib.util
import json
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(r'C:\ninja_samurai\cardboard')
SCRATCH = Path(__file__).resolve().parent
selected = SCRATCH / 'podvig-smoke-fortification-corrected-source.jpg'
Image.open(SCRATCH / 'podvig-smoke-fortification-crop7x10-candidate.png').convert('RGB').save(selected, quality=94)
style = (ROOT / 'ref/modernized_sample.md').read_text(encoding='utf-8').split('```text\n')[1].split('\n```')[0].replace('\n', ' ')
prompt = ' '.join([
    'ONE SINGLE PORTRAIT ILLUSTRATION. Canvas aspect ratio is exactly 7:10, requested output 1792 x 2560 pixels. Faithfully refine reference 1 into a clean, richly drawn Feat of Valor card illustration. Reference 1 is the authoritative composition; reference 2 is the original selected small panel of the same scene for the intended crop and pose; reference 3 is the modern style and material detail treatment; reference 4 teaches subordinate environment detail. One image fills the whole canvas edge to edge. No grid, no letterboxing, no sidebars, no large vertical empty padding. Both samurai stay LARGE as in the references, filling nearly the entire width.',
    'KEEP the same mature grimacing protector in front, the same jade horned kabuto, original angular face and narrowed eyes, broad jade shoulder armour, deep petrol teal sleeves, golden breastplate with jade lacing, gold wrist bracers, lowered clenched fist at lower right, other lowered arm partly hidden at left, same bent elbows and torso twist, diagonally sheathed katana, jade belt and lamellar skirt. Keep the same single enemy arrow: orange feathers at left, thin straight dark shaft running down-right into the front golden chest armour at centre-left, one small clean yellow impact burst. No blood. Keep the same younger startled wide-eyed samurai behind the protectors right shoulder, open mouth and ivory crescent horns on jade helmet, same pose and overlapping shoulder. Keep both faces, the original hand positions, proportions and size. Preserve all figure identities, armour designs and camera angle. Both warriors hands remain lowered. No new action or recoil pose.',
    'KEEP the same smoky battlefield: large rounded gray-and-ivory smoke plumes behind the heads, warm ivory sky, a SMALL low jade-gray earthen rampart and simple distant damaged watchtower roof showing through the smoke at middle-left. Smoke remains a broad bright backdrop behind the large foreground figures. Sparse ochre ground only where seen at left. No other setting or objects, no bamboo, bridge, castle courtyard or scattered props. NO flags, banners, cloth standards, flagpoles, crossbars or emblems.',
    'Fit the existing selected composition to the exact 7:10 canvas. Allow a normal modest head margin so that the very highest horn tip sits about 12 percent below the top edge, surrounded by the existing pale smoke. This is ordinary headroom inside a normal portrait canvas, not a tall blank extension. Keep the foreground warriors large and close; trim only unimportant lowest skirt cloth if needed. Both faces and the chest arrow impact are above the lower quarter. No separate strip or rectangular empty zone at bottom. Upper left stays quiet pale smoke for the card overlay.',
    'Required larger-image material detail: describe the SHADOWED armour as actual layered plates, with crisp lighter jade edges on every overlap, gold rivet heads and tied jade cord stitches breaking up dark shoulder and skirt armour. Add clear intentional short engraved hatching on the shadowed planes of the main helmet and armour only. On the sleeves use distinct light jade crease ridges separating the deep teal cloth folds; keep individual sleeve folds readable inside the dark mass. Gold vambraces have engraved seam edges and small rivets. Use clean midtone-to-light boundaries inside shadowed materials instead of broad uninterrupted near-black areas. Concentrate these purposeful details on armour and sleeves; keep skin clear and background quiet. No random texture, white noise, dot patterns or global grain. Keep the jade-and-gold palette, bright gold breastplate and large ivory/gray smoke fields.',
    style,
    'Rendering requirement: smooth flat colour fills with hard crisp black outlines, clear stepped shadows, clean linework. No paper grain, canvas texture, speckling, stipple dots, film noise, distressed overlay, scratches, halftone dots, gradients, colour mottling or gray veil. Rich deliberate plate lacing and line detail belong to the material shapes only. Exactly two samurai, one chest arrow and one sheathed sword. No extra hands, arms, weapons, corpses, crowds or blood. Large pale areas occupy at least a third of this 7:10 canvas, no global dark wash. No text, letters, numbers, icons, title banner, decorative frame or lower text plate. Output ONE illustration, exactly 1792 x 2560 pixels, aspect ratio 7:10. Draw this corrected final illustration!',
])
variant = {'name': 'cardimg_125_podvig_smoke_corrected_final_20261128', 'prompt': prompt, 'refs': [str(selected), str(SCRATCH / 'podvig-selected-smoke-fortification.jpg'), str(ROOT / 'ref/modernized_sample.png'), str(ROOT / 'ref/sheet_scenes.jpg')]}
spec_path = SCRATCH / 'smoke-corrected-final.json'
spec_path.write_text(json.dumps([variant], ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('cardimg_gen4', ROOT / '.agents/skills/cardimg/gen4.py')
gen4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen4)
gen4.IMG_GEN = Path(r'C:\Users\aveic\.Codex\imagegen\img_gen.py')
sys.argv = ['gen4.py', str(spec_path), '--tier', 'final', '--jobs', '1']
gen4.main()
