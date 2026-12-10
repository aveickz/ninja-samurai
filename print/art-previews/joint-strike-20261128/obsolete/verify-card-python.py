from pathlib import Path
import importlib.util
import sys

root = Path(r"C:\ninja_samurai\cardboard")
spec = importlib.util.spec_from_file_location("joint_print_renderer", root / "tools" / "build-print-sheets.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
geom = module.CardGeom(1, safe_mm=0)
rendered = module.render([{"id": 1032}], "ru", geom)[1032]
out = Path(sys.argv[1])
rendered.save(out)
print(f"SAVED {out} {rendered.size[0]}x{rendered.size[1]}")