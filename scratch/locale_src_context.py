"""Show the source HTML around a phrase in a translated WebFOCUS page.
    python scratch/locale_src_context.py <slug> <version> <locale> <html-subpath-glob> "<phrase>" [chars]"""
import glob
import sys

sys.stdout.reconfigure(encoding="utf-8")
slug, ver, loc, sub, phrase = sys.argv[1:6]
n = int(sys.argv[6]) if len(sys.argv) > 6 else 600
pat = f"C:/github/docushift-tool/families/*/extracted/{slug}/{ver}/*/html/{loc}/{sub}"
for f in glob.glob(pat):
    t = open(f, encoding="utf-8", errors="replace").read()
    i = t.find(phrase)
    print("==", f, "at", i)
    if i >= 0:
        print(t[max(0, i - n):i + 250])
