"""
Versión que ofrece la web: la última release de GitHub que YA tiene su .zip.

Los textos de src/ llevan marcas en vez de números fijos, y aquí se rellenan:
    {{ver}} v5.0.0   {{num}} 5.0.0   {{gbc}} 1,1   {{gbd}} 1.1
    {{zip}} enlace al .zip   {{zipname}} su nombre   {{release}} página de esa versión
    {{#pre5}}...{{/pre5}}   solo mientras la descarga sea anterior a la v5
    {{#v5}}...{{/v5}}       solo cuando la descarga ya sea la v5
Así, mientras la v5 no tenga su .zip en GitHub, la web descarga la anterior y lo avisa;
al subirlo y volver a generar la web, todo cambia solo.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTS = json.loads((ROOT / "src" / "v5" / "textos.json").read_text(encoding="utf-8"))
ADDONS_CACHE = ROOT / "src" / "addons-catalog.json"
ADDONS_URL = "https://raw.githubusercontent.com/Aruvaro-Chulvi/OfflinedAddons/main/catalog.json"

_vals, _is5 = {}, False


def num(tag):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag or "")
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def choose(releases):
    """Quita las releases más nuevas que aún no tienen .zip y fija la versión de la web."""
    global _is5
    withzip = [r for r in releases if r.get("zip")]
    if not withzip:
        raise SystemExit("ERROR: ninguna release de GitHub tiene .zip (¿sin conexión y sin copia?)")
    cur = max(withzip, key=lambda r: num(r["tag"]))
    if not cur.get("size"):
        raise SystemExit(f"ERROR: no sé cuánto pesa el .zip de {cur['tag']}")
    gb = f"{cur['size'] / 1e9:.1f}"
    _is5 = num(cur["tag"]) >= (5, 0, 0)
    n = ".".join(map(str, num(cur["tag"])))
    _vals.update(ver="v" + n, num=n, gbd=gb, gbc=gb.replace(".", ","), zip=cur["zip"],
                 zipname=cur["zip"].rsplit("/", 1)[-1], release=cur["url"])
    return [r for r in releases if num(r["tag"]) <= num(cur["tag"])]


def is_v5():
    return _is5


def url():
    return _vals["release"]


def size(lang):
    dec = "gbc" if lang in ("es", "fr", "pt", "de", "it", "ru") else "gbd"
    return _vals[dec] + {"fr": " Go", "ru": " ГБ"}.get(lang, " GB")


def soon(lang):
    """Aviso de que la descarga aún es la versión anterior (vacío cuando ya está la v5)."""
    return "" if _is5 else TEXTS[lang]["soon"].replace("{v}", _vals["ver"])


def render(text, lang=None):
    keep, drop = ("v5", "pre5") if _is5 else ("pre5", "v5")
    text = re.sub(r"\{\{#%s\}\}.*?\{\{/%s\}\}" % (drop, drop), "", text, flags=re.S)
    text = text.replace("{{#%s}}" % keep, "").replace("{{/%s}}" % keep, "")
    if lang:
        s = soon(lang)
        text = text.replace("{{soon}}", f"<p class='note soon'>{s}</p>" if s else "")
    for k, v in _vals.items():
        text = text.replace("{{%s}}" % k, v)
    return text


def addon_versions(text):
    """Pone en cada tarjeta de add-on la versión publicada en el catálogo."""
    try:
        with urllib.request.urlopen(ADDONS_URL, timeout=30) as r:
            cat = json.loads(r.read().decode("utf-8"))
        vers = {a["id"]: a["version"] for a in cat["addons"]}
        ADDONS_CACHE.write_text(json.dumps(vers, indent=1), encoding="utf-8")
    except Exception as e:
        print(f"  sin conexión con el catálogo de add-ons ({e}); uso la copia")
        vers = json.loads(ADDONS_CACHE.read_text(encoding="utf-8"))

    def fix(m):
        if m.group(1) not in vers:
            raise SystemExit(f"ERROR: el add-on {m.group(1)} tiene tarjeta en la web pero no está publicado")
        return "v" + vers[m.group(1)]
    return re.sub(r"\{\{addon:([\w-]+)\}\}", fix, text)


def simulated():
    """Para probar: OFL_SIM_RELEASES=archivo.json usa esas releases sin tocar la copia."""
    f = os.environ.get("OFL_SIM_RELEASES")
    return json.loads(Path(f).read_text(encoding="utf-8")) if f else None
