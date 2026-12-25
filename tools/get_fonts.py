"""
Descarga las fuentes de la web a src/static/fonts/ para servirlas desde offlined.org,
sin que el navegador del visitante hable con Google. Solo hay que volver a ejecutarlo
si se cambia de fuente o de pesos.

  base.css               Inter, Space Grotesk y JetBrains Mono (todos los idiomas)
  zh.css, hi.css, ar.css Noto Sans de cada escritura (solo en las páginas de ese idioma)

Uso:  python tools/get_fonts.py
"""
import hashlib
import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "static" / "fonts"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"}
SETS = {
    "base": "family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600;700",
    "zh": "family=Noto+Sans+SC:wght@400;500;700",
    "hi": "family=Noto+Sans+Devanagari:wght@400;500;700",
    "ar": "family=Noto+Sans+Arabic:wght@400;500;700",
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("*.woff2")) + list(OUT.glob("*.css")):
        old.unlink()
    for name, q in SETS.items():
        css = get(f"https://fonts.googleapis.com/css2?{q}&display=swap").decode("utf-8")
        # Son fuentes variables: varios pesos comparten archivo, así que se juntan en un solo @font-face
        faces = {}
        for block in re.findall(r"@font-face\s*\{(.*?)\}", css, re.S):
            p = {k.strip(): v.strip() for k, v in (x.split(":", 1) for x in block.split(";") if ":" in x)}
            url = re.search(r"url\((https://[^)]+)\)", block).group(1)
            f = faces.setdefault(url, {"fam": p["font-family"], "range": p.get("unicode-range"), "w": []})
            f["w"].append(int(p["font-weight"]))
        out, total = [], 0
        for url, f in faces.items():
            data = get(url)
            if data[:4] != b"wOF2":
                raise SystemExit(f"ERROR: {url} no es una fuente woff2")
            fname = f["fam"].strip("'").lower().replace(" ", "-") + "-" + hashlib.sha1(data).hexdigest()[:8] + ".woff2"
            (OUT / fname).write_bytes(data)
            total += len(data)
            w = f"{min(f['w'])} {max(f['w'])}" if len(f["w"]) > 1 else str(f["w"][0])
            rng = f";unicode-range:{f['range']}" if f["range"] else ""
            out.append(f"@font-face{{font-family:{f['fam']};font-style:normal;font-weight:{w};font-display:swap;"
                       f"src:url(/fonts/{fname}) format('woff2'){rng}}}")
        (OUT / f"{name}.css").write_text("\n".join(out) + "\n", encoding="utf-8")
        print(f"{name}: {len(faces)} archivos, {total // 1024} KB")


if __name__ == "__main__":
    main()
