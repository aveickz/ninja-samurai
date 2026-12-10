import importlib.util
import json
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(r'C:\ninja_samurai\cardboard')
SCRATCH = Path(__file__).resolve().parent
source = Image.open(SCRATCH / 'podvig-intervention-four-options.png').convert('RGB')
w, h = source.size
selected = SCRATCH / 'podvig-selected-jade-gold.jpg'
source.crop((w // 2 + 4, 4, w - 4, h // 2 - 4)).save(selected, quality=94)
style = (ROOT / 'ref/modernized_sample.md').read_text(encoding='utf-8').split('```text\n')[1].split('\n```')[0].replace('\n', ' ')
prompt = ' '.join([
    'Edit reference 1 into ONE single full-size portrait illustration, not a grid. Reference 1 is the selected jade-and-gold Feat of Valor illustration. KEEP the same diagonal three-quarter camera, the same two tightly connected Japanese samurai and their identities, the same mature determined protector in the foreground, his tall horned jade kabuto, jade shoulder lamellar armour, dark petrol teal sleeves, brilliant golden lamellar breastplate and golden vambraces, the same younger startled wide-eyed ally behind his right shoulder at upper right with ivory horns and dark jade armour, the same ivory background and graphic jade rays, the same diagonally sheathed sword at the waist. Keep both faces visible and the ally protected behind the foreground warrior. KEEP the colours: Intervention category jade teal, deep petrol teal, saffron gold, pale straw, bone white, ink black and natural warm skin. Crisp silhouette and readable layered armour. Keep one single enemy arrow from the left: orange feathers at its far LEFT end, thin dark wooden shaft running down-right into the FRONT golden breastplate at centre-left, with a small clean yellow impact star. The arrow has already HIT the breastplate; it is not being fired by the hero. No injury detail or blood.',
    'Exactly TWO things change and nothing else. CHANGE ONE: replace BOTH of the protectors old lowered hand positions. His TWO hands are now gripping TWO SEPARATE PARTS of the SAME single slender arrow shaft IN FRONT OF HIS CHEST. One hand closes around the outer exposed shaft nearer the feathers on the left, the other closes around the shaft closer to the chest impact point. Both hands are clearly visible, anatomically normal, with fingers wrapping around this ONE thin arrow shaft, thumbs opposing the fingers. A visible small section of arrow shaft connects the two clenched gripping hands. Both forearms rise toward the chest from their original respective shoulders with naturally bent elbows. Keep only TWO arms and TWO hands for the protector, remove the old lowered fists completely. His arrow remains thin like an archery arrow, never a spear, staff or large pole. The young ally does not grip the arrow and has no hands near it. This is an involuntary protective reaction to the enemy arrow impact, not pulling the arrow out.',
    'CHANGE TWO: show a forceful backward recoil from this LEFT-to-RIGHT incoming arrow impact. His shoulders and upper torso are visibly rocked BACK toward picture-right, his chest arches away from the incoming shaft, chin lifts slightly, elbows brace the arrow, waist twists and one hip shifts backward to absorb the blow. Give the body a credible off-balance stagger with the centre of mass pushed backward and a supporting stance implied below the crop. Keep the original upper-body framing and do not zoom out into a tiny full-body figure. The younger ally remains shielded and reacts to the protectors sudden backward movement. A few clean short directional motion strokes behind the right shoulder reinforce the recoil, no ghost limbs, no duplicated silhouettes or diffuse blur. The grimacing face conveys the shock of impact.',
    style,
    'Rendering requirement: perfectly clean flat colour fills with hard crisp black outlines, like a printed vector poster - absolutely no paper grain, canvas texture, speckling, stipple dots, film noise, distressed overlay, scratches, halftone dots or colour mottling inside flat areas; every area of one colour is a single smooth even fill. Keep armour hatching as clean deliberate lines, dense lamellar lacing, rivets and cloth folds on main figures, no hatching on background. Exactly two warriors and ONE arrow, no extra hands, arms, arrows or weapons. One large pale ivory background with jade rays remains bright and simple, at least one third of the image light. No text, no letters, no labels, no numbers, no title banner, no icons, no ornamental border, no lower text plate. No separate empty strip at bottom: the illustration continues naturally to the lower edge. Keep faces, the two gripping hands and chest impact well above the bottom quarter, which will be overlaid with card text. One single portrait scene, aspect ratio 7:10, requested dimensions 1792x2560. Draw this edited illustration!',
])
variant = {'name': 'cardimg_125_podvig_gold_bothhands_recoil_final_20261128', 'prompt': prompt, 'refs': [str(selected), str(ROOT / 'ref/modernized_sample.png'), str(ROOT / 'ref/sheet_figures.jpg')]}
spec_path = SCRATCH / 'gold-recoil-final.json'
spec_path.write_text(json.dumps([variant], ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('cardimg_gen4', ROOT / '.agents/skills/cardimg/gen4.py')
gen4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen4)
gen4.IMG_GEN = Path(r'C:\Users\aveic\.Codex\imagegen\img_gen.py')
sys.argv = ['gen4.py', str(spec_path), '--tier', 'final', '--jobs', '1']
gen4.main()
