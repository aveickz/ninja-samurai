import importlib.util
import json
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(r'C:\ninja_samurai\cardboard')
SCRATCH = Path(__file__).resolve().parent
source = Image.open(SCRATCH / 'podvig-four-backgrounds.png').convert('RGB')
w, h = source.size
selected = SCRATCH / 'podvig-selected-bamboo-top-right.jpg'
source.crop((w // 2 + 4, 4, w - 4, h // 2 - 4)).save(selected, quality=95)
style = (ROOT / 'ref/modernized_sample.md').read_text(encoding='utf-8').split('```text\n')[1].split('\n```')[0].replace('\n', ' ')
prompt = ' '.join([
    'Create ONE single large portrait illustration by faithfully upscaling and refining reference 1, the selected Feat of Valor illustration in a bright bamboo grove. Deliver one scene only, not a grid. Target size exactly1792x2560 pixels, aspect ratio7:10. Reference1 is the binding source for the complete composition. Preserve it, adding only clean material detail needed for the larger illustration. Reference2 is for line and flat-colour treatment and reference3 for background treatment only, never copy their unrelated scenes.',
    'KEEP exactly the same diagonal three-quarter camera, the same mature grimacing samurai protector in the foreground at left-centre, his broad tall horned jade kabuto, visibly tense face looking leftward, jade lamellar shoulder plates, deep petrol teal sleeves, brilliant saffron golden breastplate with pale gold fittings and jade lacing, golden wrist bracers, lowered clenched fist at lower-right, the other lowered arm partly hidden at left, same bent elbows and torso twist, diagonal sheathed katana across the waist, dark jade belt and lamellar skirt. Keep precisely the same SINGLE enemy arrow entering from left: orange feather fletching at far left, thin dark wooden shaft sloping down-right to the same small yellow chest impact at centre-left. The arrow has already hit the front breastplate; no blood. The shaft has ONE uninterrupted correct shape and no extra projectiles. KEEP the same startled younger ally behind the protectors right shoulder in upper right, the same wide eyes, open mouth, ivory crescent horns, dark jade helmet and armour. Keep the two faces clearly visible, the exact relative size, position, overlap and hand poses of both warriors. Both hands of the protector remain lowered as in reference1. The body language is the one in reference1, not a new recoil pose.',
    'KEEP the chosen pale BAMBOO GROVE background: three or four large jade bamboo trunks framing the left and right edges, gently arching clusters of bamboo leaves at the top, warm ivory mist filling the large bright middle field, a few very pale sage distant stalks as subdued silhouettes. No castle, banners, bridge or decorative rays. Keep the light separation around the faces and the golden armour. The grove has broad simple colour shapes and only a little deliberate detail. The samurai remain dominant, with their connected silhouette taking over half of the picture. Keep the same scale and crop. All main expressive details, both faces, the chest impact and meaningful hand gesture should sit above the lower quarter where the card interface will later overlap the art. Do not change the pose or zoom out to achieve this; retain the reference framing with the lower armour continuing naturally down to the edge. No separate blank strip.',
    'KEEP the colour key: medium jade teal matching the Intervention category, deep petrol teal, saffron gold, pale straw, warm ivory mist, subdued sage foliage, natural warm skin and black ink contours. No global dark wash. Large pale background field occupies at least a third of the picture. Preserve the attached reference rather than redesigning the helmets, armour, arrow, facial expressions or background.',
    style,
    'Rendering requirement: perfectly clean flat colour fills with hard crisp black outlines, like a printed vector poster - absolutely no paper grain, canvas texture, speckling, stipple dots, film noise, distressed overlay, scratches, halftone dots or colour mottling inside flat areas; every area of one colour is a single smooth even fill. Keep engraved armour hatching as clean deliberate lines, clear light-and-dark material separation within the shadowed armour, dense but controlled lamellar lacing, rivets and cloth folds on main figures, broad quiet backgrounds. Exactly two warriors and ONE arrow, no extra hands, arms, figures, arrows or weapons. No gradients or photorealism. No text, letters, captions, icons, numbers, title banner, decorative frame or lower text plate. Output one final clean illustration with no extra panels, requested resolution1792x2560. Draw this illustration!',
])
variant = {'name': 'cardimg_125_podvig_bamboo_final_20261128', 'prompt': prompt, 'refs': [str(selected), str(ROOT / 'ref/modernized_sample.png'), str(ROOT / 'ref/sheet_scenes.jpg')]}
spec_path = SCRATCH / 'bamboo-final.json'
spec_path.write_text(json.dumps([variant], ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('cardimg_gen4', ROOT / '.agents/skills/cardimg/gen4.py')
gen4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen4)
gen4.IMG_GEN = Path(r'C:\Users\aveic\.Codex\imagegen\img_gen.py')
sys.argv = ['gen4.py', str(spec_path), '--tier', 'final', '--jobs', '1']
gen4.main()
