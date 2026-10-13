import re,sys
from pathlib import Path
t=Path(r"C:\Users\a3162\Desktop\비행기\design\airframe_design.html").read_text(encoding="utf-8")
blocks=re.findall(r"<script(?![^>]*src)[^>]*>(.*?)</script>",t,re.S)
body=next(b for b in blocks if "function computeDesign" in b)
Path("cd_lib.js").write_text(body+"\nif(typeof module!=='undefined')module.exports={computeDesign:typeof computeDesign!=='undefined'?computeDesign:null};\n",encoding="utf-8")
print(len(body), "module.exports" in body)
