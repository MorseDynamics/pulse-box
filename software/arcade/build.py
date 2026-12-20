"""Builds the single-file Pulse Arcade (docs/index.html) from shell.html + the JS parts."""
import os
here = os.path.dirname(os.path.abspath(__file__))
js = "\n".join(open(os.path.join(here, f), encoding="utf-8").read() for f in ("core.js", "menus.js", "games.js"))
html = open(os.path.join(here, "shell.html"), encoding="utf-8").read().replace("/*@JS*/", js)
out = os.path.join(here, "..", "..", "docs", "index.html")
open(out, "w", encoding="utf-8").write(html)
print("wrote", os.path.normpath(out), len(html), "bytes")
