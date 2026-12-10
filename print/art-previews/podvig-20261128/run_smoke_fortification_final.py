import importlib.util
import json
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(r'C:\ninja_samurai\cardboard')
SCRATCH = Path(__file__).resolve().parent
source = Image.open(SCRATCH / 'podvig-smoke-battlefield-four-options.png').convert('RGB')
w, h = source.size
selected = SCRATCH / 'podvig-selected-smoke-fortification.jpg'
source.crop((4, h // 2 + 4, w // 2 - 4, h - 4)).save(selected, quality=95)
style = (ROOT / 'ref/modernized_sample.md').read_text(encoding='utf-8').split('```text\n')[1].split('\n```')[0].replace('\n', ' ')
prompt = ' '.join([
    'Create ONE single large clean portrait illustration by faithfully upscaling and refining reference 1, the selected Feat of Valor illustration on a smoky battlefield with a distant fortification. Deliver ONE scene only, not a grid. Target size1792x2560 pixels, aspect ratio7:10. Reference1 is the binding composition. Reference2 teaches modern graphic line and flat-colour treatment; reference3 informs background detail treatment only. Preserve the selected scene rather than redesigning it.',
    'KEEP the exact same mature grimacing samurai protector dominating the foreground, broad tall asymmetric horned jade kabuto, visible tense face looking leftward, jade shoulder lamellar armour, deep petrol teal sleeves, bright saffron golden breastplate, pale gold fittings, jade lacing, gold wrist bracers, lowered clenched fist at lower-right and the other lowered arm partly hidden at left, the same bent elbows and torso twist, diagonally sheathed katana across the waist, jade belt and lamellar skirt. KEEP the single enemy arrow coming from left: orange feather fletching at left, one thin dark shaft sloping down-right to the small yellow impact burst at the FRONT chest armour at centre-left. No blood. One arrow only, no extra projectiles. KEEP the same startled younger samurai behind the protectors right shoulder at upper-right, wide eyes and open mouth, ivory crescent horns, jade helmet and dark jade armour. Both faces clearly visible; same relative size, camera, positions, scale, overlap and hand poses as reference1. The hands remain lowered. No grabbing the arrow, no new recoil pose. Preserve the connected silhouette and original upper-body composition.',
    'KEEP the selected background: a pale smoky battlefield with large gray-and-ivory billowing smoke plumes rolling up behind both helmets, warm ivory sky, a low small distant jade-gray earthen rampart and damaged simple wooden watchtower roof visible in the LEFT middle-distance through the smoke, sparse pale ochre ground showing at far left. The fortification is a subordinate silhouette, the smoke dominates the background and gives depth. No bamboo, no bridge, no courtyard. Absolutely NO banners, flags, cloth standards, tall flagpoles, crossbars, ropes or mon emblems anywhere. No other figures, corpses, blood, crowds, scattered tiny debris or new weapons. Retain broad pale fields for print and simpler softer outlines behind the sharp foreground warriors.',
    'Technical headroom for fitting this art into the existing printed card: retain the same composition and scale with only a modest extra margin of naturally continuing pale sky and smoke ABOVE the highest helmet horn. The topmost helmet tip and all meaningful foreground detail must sit BELOW the top12percent of the image, so a later crop of the top9percent cannot cut the horns. Keep this headroom filled by the same pale sky and smoke, never a blank rectangular strip. Keep main heads and chest impact comfortably above the lower quarter; lower armour continues naturally to the edge. Do not zoom way out, do not make small full-body figures, do not invent feet or extra hand poses. The upper-left corner is a quiet pale smoke field suitable for overlay icons, not a dense dark object.',
    'KEEP the jade-and-gold colour key: medium jade teal matching Intervention cards, deep petrol teal, saffron gold, pale straw, natural warm skin, black ink contours, warm ivory sky, light-gray smoke and subdued jade-gray distant fortification. No global dark wash, large pale background field occupies at least one third. Clean engraved armour detail on the main subjects; clear bright edges and stepped midtone planes inside dark armour for print contrast.',
    style,
    'Rendering requirement: perfectly clean flat colour fills with hard crisp black outlines, like a printed vector poster - absolutely no paper grain, canvas texture, speckling, stipple dots, film noise, distressed overlay, scratches, halftone dots or colour mottling inside flat areas; every area of one colour is a single smooth even fill. Keep engraved armour hatching as clean deliberate lines, dense but controlled lamellar lacing, rivets and cloth folds ON main figures. Background remains simpler. Exactly TWO samurai and ONE chest arrow, no extra hands or arms. No gradients or photorealism. No text, letters, numbers, captions, icons, title banner, decorative frame or lower text plate. One final single scene1792x2560. Draw this selected illustration!',
])
variant = {'name': 'cardimg_125_podvig_smoke_fortification_final_20261128', 'prompt': prompt, 'refs': [str(selected), str(ROOT / 'ref/modernized_sample.png'), str(ROOT / 'ref/sheet_scenes.jpg')]}
spec_path = SCRATCH / 'smoke-fortification-final.json'
spec_path.write_text(json.dumps([variant], ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('cardimg_gen4', ROOT / '.agents/skills/cardimg/gen4.py')
gen4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen4)
gen4.IMG_GEN = Path(r'C:\Users\aveic\.Codex\imagegen\img_gen.py')
sys.argv = ['gen4.py', str(spec_path), '--tier', 'final', '--jobs', '1']
gen4.main()
