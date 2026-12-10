import json,subprocess,sys,os
s=json.load(open("ref/modernize-inputs/spec-120-v18.json",encoding="utf-8"))[0]
home=os.path.expanduser("~")
a=[sys.executable,home+"/.Codex/imagegen/archive_modernize.py","run","120","--",s["prompt"],"--name",s["name"],"--size","1792x2560","--model","sol","--effort","high","--timeout","1200"]
for r in s["refs"]: a+=["--ref",os.path.abspath(r)]
r=subprocess.run(a); sys.exit(r.returncode)
