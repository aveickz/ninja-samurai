import importlib.util
import json
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(r'C:\ninja_samurai\cardboard')
SCRATCH = Path(__file__).resolve().parent
source = Image.open(SCRATCH / 'podvig-modernize-four-options.png').convert('RGB')
w, h = source.size
selected = SCRATCH / 'podvig-selected-top-right.jpg'
source.crop((w // 2 + 4, 4, w - 4, h // 2 - 4)).save(selected, quality=94)
style = (ROOT / 'ref/modernized_sample.md').read_text(encoding='utf-8').split('```text\n')[1].split('\n```')[0].replace('\n', ' ')
prompt = ' '.join([
    'One single sheet divided into a 2 by 2 grid of four separate equal portrait panels, separated by thin black gutters. ALL FOUR panels are recolour variations of reference 1, the selected samurai rescue illustration, adapted to the jade teal category colour of the game Intervention cards: medium jade teal, a green leaning blue teal, RGB 59 132 118. The ONLY difference among panels is how compatible colours and lighting are distributed. Do NOT invent four new camera angles or actions.',
    'KEEP exactly the same diagonal three-quarter camera and upper-body crop as reference 1; the same two tightly connected Japanese samurai; the same mature grimacing protector in the foreground leaning across his ally with a great horned kabuto, layered shoulder armour, lamellar cuirass, long sleeves and one bent right arm with clenched fist at lower right; the same younger wide-eyed ally behind his right shoulder, head tilted back at upper right, looking outward, wearing a smaller horned kabuto; the same single enemy arrow entering from the left with orange fletching at left and its dark shaft sloping down-right to the star-shaped impact on the FRONT of the protectors chest at centre-left; the same sheathed katana diagonally across the protectors waist. Preserve the silhouette, gesture, facial expressions, scale, facing directions and position of each warrior and the arrow in every panel. This is an external enemy attack bravely intercepted, no self inflicted injury, no blood. Use reference 1 for composition; reference 2 for modern style and reference 3 for material details only.',
    'Top-left panel: Jade Ivory. Hero helmet, shoulder armour and sleeves are medium jade teal matching Intervention category; breastplate is warm ivory with jade stepped shadows and small gold fittings; ally is darker deep petrol teal with ivory rim light. Warm ivory background, a few broad pale jade graphic rays. Colors only: medium jade teal, deep petrol teal, warm ivory, pale sage, soft antique gold, ink black, natural light skin. A calm classic balance dominated by jade and ivory.',
    'Top-right panel: Jade Gold. Hero horned kabuto and sleeves are category jade teal; broad lamellar breastplate is bright saffron gold with pale straw highlights and dark teal details; ally is deep petrol teal with ivory edging. Broad bone-white background with a few jade rays. Colors only: medium jade teal, deep petrol teal, saffron gold, pale straw, bone white, ink black, natural light skin. Gold chest catches the incoming arrow, jade unifies both warriors.',
    'Bottom-left panel: Jade Vermilion. Hero horned kabuto and lamellar cuirass are category jade teal with mint and ivory highlights; sleeves and ally are deep petrol teal; narrow lacing, belt and arrow fletching add a small vivid vermilion accent. Broad warm ivory background with a few pale sage rays, no red sky or huge red disc. Colors only: medium jade teal, deep petrol teal, pale sage, warm ivory, vermilion, ink black, natural light skin. Jade is dominant and red stays a restrained complementary accent.',
    'Bottom-right panel: Jade Moonlight. Hero horned kabuto and breastplate are category jade teal with icy mint and ivory lit planes; sleeves and ally deep petrol teal, silver-grey metal edges, tiny pale gold impact spark. Large luminous pale mint and ivory background with sparse jade rays. Colors only: medium jade teal, deep petrol teal, icy mint, ivory white, silver gray, pale gold, ink black, natural light skin. Cool luminous treatment, still recognizably green jade rather than blue cyan.',
    style,
    'Rendering requirement: perfectly clean flat colour fills with hard crisp black outlines, like a printed vector poster - absolutely no paper grain, canvas texture, speckling, stipple dots, film noise, distressed overlay, scratches, halftone dots or colour mottling inside flat areas; every area of one colour is a single smooth even fill. Keep engraved armour hatching as clean deliberate lines. Dense material detail ON the two connected warriors: lamellar lacing, rivets, cloth folds and helmet shapes; broad quiet backgrounds. At most two figures, one arrow and the sheathed katana; no crowds, no rubble, no extra weapons. No gradients or realism. Main group occupies over half of each panel. In every panel broad light background occupies at least a third, and the upper-left corner remains quiet enough for icons. Place faces and chest impact in upper 70 percent. Lower edge is a continuation of the scene with neutral background, no separate strip, no plaque. Do not draw interface colours as swatches, text labels or borders. No text, lettering, numbers, title banner, decorative frame or lower text plate anywhere. Overall sheet aspect ratio 7:10. Draw this sheet!',
])
variant = {'name': 'cardimg_125_podvig_teal_options_20261128', 'prompt': prompt, 'refs': [str(selected), str(ROOT / 'ref/modernized_sample.png'), str(ROOT / 'ref/sheet_figures.jpg')]}
spec_path = SCRATCH / 'teal-proto.json'
spec_path.write_text(json.dumps([variant], ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('cardimg_gen4', ROOT / '.agents/skills/cardimg/gen4.py')
gen4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen4)
gen4.IMG_GEN = Path(r'C:\Users\aveic\.Codex\imagegen\img_gen.py')
sys.argv = ['gen4.py', str(spec_path), '--tier', 'proto', '--jobs', '1']
gen4.main()
