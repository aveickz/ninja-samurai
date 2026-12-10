import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image

ROOT = Path(r'C:\ninja_samurai\cardboard')
SCRATCH = Path(__file__).resolve().parent
original = SCRATCH / 'podvig_original.jpg'
im = Image.open(ROOT / 'cards/card_124_podvig.png').convert('RGB')
im.thumbnail((1200, 1200))
im.save(original, quality=91)
style = (ROOT / 'ref/modernized_sample.md').read_text(encoding='utf-8').split('```text\n')[1].split('\n```')[0].replace('\n', ' ')
prompt = ' '.join([
    'One single sheet divided into a 2 by 2 grid of four separate equal portrait panels, separated by thin black gutters. Each panel is a different modernized rendition of reference 1, the same heroic Japanese battle event: a mature samurai wearing an orange-red horned kabuto, green sleeves and a gold lamellar breastplate has just stepped in front of his younger blue-armoured samurai ally to intercept an enemy arrow. One single arrow enters from the left side of the picture and strikes the FRONT gold breastplate, its fletching at the left and its point against the chest. The hero winces with determination, the rescued ally behind his right shoulder looks startled. Preserve both recognizable warriors, the horned helmets, gold armour and the clearly readable diagonal arrow strike, no stabbing, no suicide, no gore. Their tightly overlapping torsos form one dominant connected silhouette. The mature hero is largest and his face is clearly visible. Preserve the protective action in ALL four panels. Reference 1 is ONLY for the event and identifiable costumes, not its old paper texture or visual treatment. Reference 2 is the mandatory modern graphic style; reference 3 informs figures and close-up material details. Do not copy unrelated scenes from the reference sheets.',
    'Top-left panel: tight frontal medium close-up of the hero taking the arrow, blue ally offset behind right shoulder, gold chest impact at centre, pale ivory sun disc behind the two heads. Colors: Crimson Sunrise - crimson red, orange, ivory white, warm beige, black, steel gray, gold. Only these colors, no other hues; the ally is steel gray in this palette. Bright ivory background dominates.',
    'Top-right panel: three-quarter view, protector lunging sideways across his younger ally to catch the arrow on his golden cuirass, shoulder-to-shoulder diagonal group, upper bodies and bent arms visible, a few straight graphic rays behind. Colors: Storm Lantern - navy blue, electric cyan, silver gray, ivory white, black, moon yellow. Only these colors, no other hues; orange-red helmet becomes electric cyan, gold chest moon yellow. Large bright cold ivory field, blue shadows, moon-yellow impact accent.',
    'Bottom-left panel: medium shot with the mature samurai broad in the foreground and younger ally recoiling behind his shoulder; eye-level action, emerald sleeves and vermilion kabuto, ivory disk and three broad rust-red rays. Colors: Bronze Oath - vermilion, emerald green, burnished gold, ink black, warm ivory, steel gray. Only these colors, no other hues. Dominant warm ivory background and brilliant red helmet.',
    'Bottom-right panel: low three-quarter angle closer to the diagonal arrow and golden breastplate, faces clearly visible above, protective hero shields the blue-armoured companion with his shoulder and one bent arm; large quiet pale cyan sky field and a muted coral disk. Colors: Dawn Shield - cobalt blue, coral red, saffron gold, ink black, pale cyan, bone white. Only these colors, no other hues. Large light pale cyan and bone white fields, coral-red helmet as strongest accent.',
    style,
    'Rendering requirement: perfectly clean flat colour fills with hard crisp black outlines, like a printed vector poster - absolutely no paper grain, canvas texture, speckling, stipple dots, film noise, distressed overlay, scratches, halftone dots or colour mottling inside flat areas; every area of one colour is a single smooth even fill. Keep armour hatching as clean deliberate lines, not texture. Dense material detail ON the two connected warriors: lamellar lacing, rivets, cloth folds and helmet shapes; keep backgrounds simple and broad. At most two figures, one arrow and their sheathed swords; no crowds, no rubble, no landscapes, no extra weapons. No gradients or realism. Main group occupies over half of each panel. In every panel a broad light background occupies at least a third, and the upper left corner remains quiet enough for icons. Place the faces, hands, chest impact and all meaningful objects in the upper 75 to 80 percent of each panel. Bottom 15 percent is neutral background continuing the same scene, no important objects, no feet or arrow tips, no separate rectangular strip. No text, no lettering, no numbers, no title banner, no border ornaments, no lower text plate anywhere. Overall sheet aspect ratio 7:10. Draw this sheet!',
])
refs = [str(original), str(ROOT / 'ref/modernized_sample.png'), str(ROOT / 'ref/sheet_figures.jpg')]
variant = {'name': 'cardimg_125_podvig_modernize_proto_20261128', 'prompt': prompt, 'refs': refs}
spec_path = SCRATCH / 'proto.json'
spec_path.write_text(json.dumps([variant], ensure_ascii=False, indent=2), encoding='utf-8')
spec = importlib.util.spec_from_file_location('cardimg_gen4', ROOT / '.agents/skills/cardimg/gen4.py')
gen4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen4)
gen4.IMG_GEN = Path(r'C:\Users\aveic\.Codex\imagegen\img_gen.py')
sys.argv = ['gen4.py', str(spec_path), '--tier', 'proto', '--jobs', '1']
gen4.main()
