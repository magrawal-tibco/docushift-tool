"""Untriaged findings in translated verify CSVs, by code (rows with findings but no triage decision).
    python scratch/locale_untriaged.py <csv>... [--samples CODE]"""
import collections, csv, sys
sys.stdout.reconfigure(encoding="utf-8")
args = sys.argv[1:]
sample = args[args.index("--samples") + 1] if "--samples" in args else None
files = [a for a in args if a.endswith(".csv")]
for f in files:
    rows = list(csv.DictReader(open(f, encoding="utf-8-sig")))
    c = collections.Counter()
    for x in rows:
        codes = x["findings"].split()
        if codes and not x["triage"].strip():
            for code in codes:
                c[code] += 1
            if sample and sample in codes:
                print("   ", x["new_path"][:90], "|", x["published_status"], "|", x["missing_sentences"][:150])
    print(f.split("verify/")[-1], dict(c.most_common()))
