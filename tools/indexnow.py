"""
Avisa a los buscadores (Bing, Yandex, Seznam, Naver... via IndexNow) de que la web ha cambiado.
Úsalo DESPUÉS de publicar (git push) y de que GitHub Pages haya terminado de desplegar:

    python tools/indexnow.py

La clave es pública por diseño: vive en https://www.offlined.org/911f1d66ff1a52e14eee5a8b9374edb0.txt
"""
import json
import re
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, __import__("os").path.dirname(__file__))
from build import SITE  # noqa: E402

KEY = "911f1d66ff1a52e14eee5a8b9374edb0"


def main():
    sm = (Path(__file__).resolve().parent.parent / "dist" / "sitemap.xml").read_text(encoding="utf-8")
    urls = [f"{SITE}/"] + re.findall(r"<loc>([^<]+)</loc>", sm) + [f"{SITE}/llms.txt"]
    body = json.dumps({"host": "www.offlined.org", "key": KEY,
                       "keyLocation": f"{SITE}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: {r.status} ({len(urls)} URLs avisadas)")
    except urllib.error.HTTPError as e:
        print(f"IndexNow respondió {e.code}: {e.read()[:300]!r}")


if __name__ == "__main__":
    main()
