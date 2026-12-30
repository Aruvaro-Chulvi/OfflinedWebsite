"""
Kit de prensa: src/press/<idioma>.html  ->  dist/<idioma>/<slug>/index.html

Mismo formato que las guías (cabecera --- slug/title/description/nav ---).
Marcadores:
    {{facts}}   tabla de datos clave (versión y fecha salen de la última release)
    {{assets}}  galería de logos, capturas, GIF y vídeo con enlaces de descarga
Las imágenes viven en src/static/press/ (se copian a /press/) y el build crea
/press/offlined-press-kit.zip con todas ellas y la nota de prensa en texto.
"""
import html
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "press"
ASSETS = ROOT / "src" / "static" / "press"

L = {
    "es": {"facts": ["Nombre", "Versión", "Sistema", "Tamaño de la descarga", "Precio", "Idiomas", "Creadores", "Web", "Descarga", "Contacto"],
           "price": "Gratis para uso personal (colegios y empresas, con permiso)", "portable": "Windows 10 y 11 (64 bits), portable",
           "langs": "10: español, inglés, francés, portugués, alemán, italiano, chino, hindi, árabe y ruso",
           "dl": "Descargar", "zip": "Descargar todo el kit (ZIP)", "video": "Vídeo de presentación (YouTube, 2:47)",
           "caps": {"logo": "Logo (300 × 300 px, PNG)", "icon": "Icono (64 × 64 px, PNG)", "gif": "GIF animado (1200 × 800)",
                    "wiki-flight": "Mapas 3D en vuelo sobre Madrid", "home": "Pantalla de inicio", "ai-citations": "La IA cita los artículos de la Wikipedia",
                    "wikipedia": "Wikipedia sin conexión", "wikitrees": "WikiÁrboles: la Wikipedia por temas", "sky": "Planetario",
                    "wikialbum": "Mi WikiÁlbum", "parental-control": "Control parental", "office": "Hoja de cálculo de la oficina",
                    "maps-photos": "Tus fotos en el mapa"}},
    "en": {"facts": ["Name", "Version", "Platform", "Download size", "Price", "Languages", "Creators", "Website", "Download", "Contact"],
           "price": "Free for personal use (schools and companies with permission)", "portable": "Windows 10 and 11 (64-bit), portable",
           "langs": "10: English, Spanish, French, Portuguese, German, Italian, Chinese, Hindi, Arabic and Russian",
           "dl": "Download", "zip": "Download the whole kit (ZIP)", "video": "Introduction video (YouTube, 2:47)",
           "caps": {"logo": "Logo (300 × 300 px, PNG)", "icon": "Icon (64 × 64 px, PNG)", "gif": "Animated GIF (1200 × 800)",
                    "wiki-flight": "3D Map Flight over Madrid", "home": "Home screen", "ai-citations": "The AI cites Wikipedia articles",
                    "wikipedia": "Offline Wikipedia", "wikitrees": "WikiTrees: Wikipedia by topic", "sky": "Planetarium",
                    "wikialbum": "My WikiAlbum", "parental-control": "Parental controls", "office": "Office spreadsheet",
                    "maps-photos": "Your photos on the map"}},
}
SHOTS = ["wiki-flight", "home", "ai-citations", "wikipedia", "wikitrees", "sky", "wikialbum", "parental-control", "office", "maps-photos"]
VIDEO = "https://www.youtube.com/watch?v=pcQRRpMRHMI"


def load(langs, parse):
    pages = {}
    for l in langs:
        f = SRC / f"{l}.html"
        if f.exists():
            pages[l] = parse(f)
    return pages


def _t(lang):
    """Labels for a language: built-in (es, en) or src/press/labels_<lang>.json."""
    if lang not in L:
        f = SRC / f"labels_{lang}.json"
        if f.exists():
            import json
            L[lang] = json.loads(f.read_text(encoding="utf-8"))
    return L.get(lang, L["en"])


IA_MIRROR = "https://archive.org/details/offlined-v4.0.0"  # permanent copy of the current release


def facts_table(lang, latest, release_date):
    t = _t(lang)
    rows = [("Offlined", ""), (f"{latest} ({release_date})", ""), (t["portable"], ""), ("1,1 GB" if lang in ("es", "fr", "pt", "de", "it", "ru") else "1.1 GB", ""), (t["price"], ""),
            (t["langs"], ""), ("Álvaro C. Chulvi, Eric Uguet", ""),
            ("<a href='https://www.offlined.org/'>www.offlined.org</a>", "raw"),
            ("<a href='https://github.com/Aruvaro-Chulvi/OFFLINED/releases/latest'>GitHub Releases</a> · "
             "<a href='https://sourceforge.net/projects/offlined/'>SourceForge</a> · "
             f"<a href='{IA_MIRROR}'>Internet Archive</a>", "raw"),
            ("<a href='mailto:offlined_os@proton.me'>offlined_os@proton.me</a>", "raw")]
    trs = "".join(f"<tr><th>{html.escape(k)}</th><td>{v if raw else html.escape(v)}</td></tr>"
                  for k, (v, raw) in zip(t["facts"], rows))
    return f"<table class='facts'><tbody>{trs}</tbody></table>"


def assets_html(lang):
    t = _t(lang)
    c = t["caps"]
    cards = [
        f"<figure><a href='/press/offlined-logo-300.png'><img src='/press/offlined-logo-300.png' alt='{c['logo']}' width='150' height='150' loading='lazy' style='background:#fff;border-radius:12px;padding:10px'/></a><figcaption>{c['logo']}</figcaption></figure>",
        f"<figure><a href='/press/offlined-icon-64.png'><img src='/press/offlined-icon-64.png' alt='{c['icon']}' width='64' height='64' loading='lazy'/></a><figcaption>{c['icon']}</figcaption></figure>",
        f"<figure><a href='/press/offlined-demo.gif'><img src='/press/offlined-wiki-flight-thumb.jpg' alt='{c['gif']}' width='240' height='160' loading='lazy'/></a><figcaption>{c['gif']}</figcaption></figure>",
    ]
    for s in SHOTS:
        cards.append(f"<figure><a href='/press/offlined-{s}.jpg'><img src='/press/offlined-{s}-thumb.jpg' alt='{html.escape(c[s])}' "
                     f"width='240' height='135' loading='lazy'/></a><figcaption>{html.escape(c[s])}</figcaption></figure>")
    return (f"<p><a class='btn' href='/press/offlined-press-kit.zip'>{t['zip']}</a></p>"
            f"<div class='gallery'>{''.join(cards)}</div>"
            f"<p>🎬 <a href='{VIDEO}'>{t['video']}</a></p>")


CSS_EXTRA = """
.facts th{width:34%;color:var(--muted);font-weight:600}.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px;margin:16px 0}
.gallery figure{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:10px;text-align:center}
.gallery img{border-radius:8px;max-width:100%;height:auto}.gallery figcaption{font-size:.85rem;color:var(--muted);margin-top:6px}
"""


def build_press(dist, ctx, topics_mod, releases):
    pages = load(ctx["langs"], topics_mod.parse)
    if not pages:
        return {}
    latest = releases[0]["tag"] if releases else "v4.0.0"
    rdate = releases[0]["date"] if releases else "2026-12-11"
    site, group = ctx["site"], {}
    slugs = {l: m["slug"] for l, (m, b) in pages.items()}
    ctx["press_slugs"] = slugs
    if CSS_EXTRA.strip() not in topics_mod.CSS:
        topics_mod.CSS += CSS_EXTRA
    for lang, (meta, body) in pages.items():
        body = body.replace("{{facts}}", facts_table(lang, latest, rdate)).replace("{{assets}}", assets_html(lang))
        url = f"{site}/{lang}/{meta['slug']}/"
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": meta["title"], "description": meta["description"], "inLanguage": lang, "url": url,
             "about": {"@id": f"{site}/#app"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Offlined", "item": f"{site}/{lang}/"},
                {"@type": "ListItem", "position": 2, "name": meta["nav"], "item": url}]}]}
        page = topics_mod.page_shell(lang, meta["title"], meta["description"], url, slugs, body, ld, ctx,
                                     crumb=meta["nav"], og_type="website")
        out = dist / lang / meta["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
        group[lang] = url
    # ZIP con todas las imágenes y la nota en texto plano de cada idioma
    zpath = dist / "press" / "offlined-press-kit.zip"
    zpath.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(ASSETS.iterdir()):
            if f.is_file() and "-thumb" not in f.name:
                z.write(f, f"offlined-press-kit/{f.name}")
        for lang, (meta, body) in pages.items():
            m = re.search(r"<h2>[^<]*</h2>\s*<p class='note'>.*?(?=<h2>)", body.split("{{facts}}", 1)[-1], re.S)
            if m:
                txt = re.sub(r"<li>", "- ", m.group(0))
                txt = re.sub(r"</(p|li|h3|blockquote|ul)>", "\n", txt)
                txt = html.unescape(re.sub(r"<[^>]+>", "", txt))
                txt = re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"
                z.writestr(f"offlined-press-kit/press-release-{lang}.txt", txt)
    return group
