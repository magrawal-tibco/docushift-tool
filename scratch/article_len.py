"""Article text length of served pages (empty page = about 650 characters of page chrome)."""
import re,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor
def art(u):
    try: h=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"docs-migration-check/1.0"}),timeout=60).read().decode("utf-8","replace")
    except Exception as e: return f"ERR {str(e)[:30]}"
    m=re.search(r'<main[\s\S]*?</main>',h); b=m.group(0) if m else h
    t=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"<(script|style)[\s\S]*?</\1>","",b)))
    i=t.find("Last published"); return len(t)
if __name__=="__main__":
    urls=[l.strip() for l in sys.stdin if l.strip()]
    with ThreadPoolExecutor(3) as ex:
        for u,n in zip(urls,ex.map(art,urls)): print(n,u)
