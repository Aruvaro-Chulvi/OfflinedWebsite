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

import version as version_mod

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
# Pies de las capturas de la v5 (hechas el 2027-01-02 con promo/capture/prensa5.mjs, datos ficticios)
CAPS_V5 = {
    "es": {'wiki-flight': 'Mapas 3D en vuelo sobre el Taj Mahal', 'flight-start': 'Mapas 3D en vuelo: elige dónde empezar', 'wiki-submarine': 'Wiki Submarino: un pecio en 3D', 'directions': 'Cómo llegar: rutas sin internet', 'browser': 'Navegador transparente, con un periódico inventado', 'data-visualizer': 'Visualizador de Datos', 'my-papers': '«Mis papeles», en la Caja fuerte'},
    "en": {'wiki-flight': '3D Map Flight over the Taj Mahal', 'flight-start': '3D Map Flight: choose where to start', 'wiki-submarine': 'Wiki Submarine: a wreck in 3D', 'directions': 'Directions without internet', 'browser': 'Transparent Browser, with a made-up newspaper', 'data-visualizer': 'Data Visualizer', 'my-papers': '“My papers”, in the Safe'},
    "fr": {'wiki-flight': 'Cartes 3D en vol au-dessus du Taj Mahal', 'flight-start': 'Cartes 3D en vol : choisis ton point de départ', 'wiki-submarine': 'Wiki Submarine : une épave en 3D', 'directions': 'Itinéraires sans internet', 'browser': 'Navigateur transparent, avec un journal fictif', 'data-visualizer': 'Visualiseur de données', 'my-papers': '« Mes papiers », dans le coffre-fort'},
    "pt": {'wiki-flight': 'Mapas 3D em voo sobre o Taj Mahal', 'flight-start': 'Mapas 3D em voo: escolhe onde começar', 'wiki-submarine': 'Wiki Submarino: um naufrágio em 3D', 'directions': 'Como chegar: rotas sem internet', 'browser': 'Navegador transparente, com um jornal inventado', 'data-visualizer': 'Visualizador de Dados', 'my-papers': '«Os meus papéis», no cofre'},
    "de": {'wiki-flight': '3D-Kartenflug über dem Taj Mahal', 'flight-start': '3D-Kartenflug: Wähle deinen Startpunkt', 'wiki-submarine': 'Wiki Submarine: ein Wrack in 3D', 'directions': 'Routen ohne Internet', 'browser': 'Transparenter Browser mit einer erfundenen Zeitung', 'data-visualizer': 'Datenvisualisierung', 'my-papers': '„Meine Papiere“ im Tresor'},
    "it": {'wiki-flight': 'Mappe 3D in volo sopra il Taj Mahal', 'flight-start': 'Mappe 3D in volo: scegli da dove partire', 'wiki-submarine': 'Wiki Submarine: un relitto in 3D', 'directions': 'Percorsi senza internet', 'browser': 'Browser trasparente, con un giornale inventato', 'data-visualizer': 'Visualizzatore di dati', 'my-papers': '«I miei documenti», nella cassaforte'},
    "zh": {'wiki-flight': '3D 地图飞行：飞越泰姬陵', 'flight-start': '3D 地图飞行：选择起点', 'wiki-submarine': 'Wiki Submarine：3D 沉船', 'directions': '无需联网的路线规划', 'browser': '透明浏览器（示例为虚构的报纸）', 'data-visualizer': '数据可视化', 'my-papers': '保险箱中的“我的证件”'},
    "hi": {'wiki-flight': 'ताजमहल के ऊपर 3D मानचित्र उड़ान', 'flight-start': '3D मानचित्र उड़ान: शुरुआत की जगह चुनें', 'wiki-submarine': 'Wiki Submarine: 3D में एक डूबा जहाज़', 'directions': 'बिना इंटरनेट के रास्ते', 'browser': 'पारदर्शी ब्राउज़र, एक काल्पनिक अख़बार के साथ', 'data-visualizer': 'डेटा विज़ुअलाइज़र', 'my-papers': 'तिजोरी में «मेरे कागज़ात»'},
    "ar": {'wiki-flight': 'خرائط ثلاثية الأبعاد من الجو فوق تاج محل', 'flight-start': 'خرائط ثلاثية الأبعاد من الجو: اختر نقطة البداية', 'wiki-submarine': 'Wiki Submarine: حطام سفينة بالأبعاد الثلاثية', 'directions': 'مسارات دون إنترنت', 'browser': 'المتصفح الشفاف مع صحيفة خيالية', 'data-visualizer': 'تصوير البيانات', 'my-papers': '«وثائقي» في الخزنة'},
    "ru": {'wiki-flight': 'Полёт по 3D-картам над Тадж-Махалом', 'flight-start': 'Полёт по 3D-картам: выбор места старта', 'wiki-submarine': 'Wiki Submarine: затонувший корабль в 3D', 'directions': 'Маршруты без интернета', 'browser': 'Прозрачный браузер с вымышленной газетой', 'data-visualizer': 'Визуализатор данных', 'my-papers': '«Мои документы» в сейфе'},
}
SHOTS = ["home", "wikipedia", "ai-citations", "wiki-flight", "flight-start", "wiki-submarine", "directions", "browser",
         "data-visualizer", "office", "my-papers", "maps-photos", "wikitrees", "sky", "parental-control"]
VIDEO = "https://www.youtube.com/watch?v=pcQRRpMRHMI"  # el de la v4, mientras la nota sea la de la 4.0
VIDEO_V5 = {"es": "https://www.youtube.com/watch?v=LV6NvYJM1iY", "en": "https://www.youtube.com/watch?v=zLaBIJ1OePs"}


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


IA_MIRROR = "https://archive.org/details/offlined-v4.0.0"  # copia permanente; cambiarla cuando la v5 esté subida allí


def facts_table(lang, latest, release_date):
    t = _t(lang)
    rows = [("Offlined", ""), (f"{latest} ({release_date})", ""), (t["portable"], ""), (version_mod.size(lang), ""), (t["price"], ""),
            (t["langs"], ""), ("Álvaro C. Chulvi, Eric Uguet", ""),
            ("<a href='https://www.offlined.org/'>www.offlined.org</a>", "raw"),
            (f"<a href='{version_mod.url()}'>GitHub Releases</a> · "
             "<a href='https://sourceforge.net/projects/offlined/'>SourceForge</a> · "
             f"<a href='{IA_MIRROR}'>Internet Archive</a>", "raw"),
            ("<a href='mailto:offlined_os@proton.me'>offlined_os@proton.me</a>", "raw")]
    trs = "".join(f"<tr><th>{html.escape(k)}</th><td>{v if raw else html.escape(v)}</td></tr>"
                  for k, (v, raw) in zip(t["facts"], rows))
    return f"<table class='facts'><tbody>{trs}</tbody></table>"


def assets_html(lang):
    t = _t(lang)
    video, vtext = VIDEO, t["video"]
    if version_mod.is_v5():
        video, vtext = VIDEO_V5.get(lang, VIDEO_V5["en"]), vtext.replace("2:47", "3:09")
    c = {**t["caps"], **CAPS_V5[lang]}
    cards = [
        f"<figure><a href='/press/offlined-logo-300.png'><img src='/press/offlined-logo-300.png' alt='{c['logo']}' width='150' height='150' loading='lazy' style='background:#fff;border-radius:12px;padding:10px'/></a><figcaption>{c['logo']}</figcaption></figure>",
        f"<figure><a href='/press/offlined-icon-64.png'><img src='/press/offlined-icon-64.png' alt='{c['icon']}' width='64' height='64' loading='lazy'/></a><figcaption>{c['icon']}</figcaption></figure>",
        f"<figure><a href='/press/offlined-demo.gif'><img src='/press/offlined-demo-thumb.jpg' alt='{c['gif']}' width='240' height='160' loading='lazy'/></a><figcaption>{c['gif']}</figcaption></figure>",
    ]
    for s in SHOTS:
        cards.append(f"<figure><a href='/press/offlined-{s}.jpg'><img src='/press/offlined-{s}-thumb.jpg' alt='{html.escape(c[s])}' "
                     f"width='240' height='135' loading='lazy'/></a><figcaption>{html.escape(c[s])}</figcaption></figure>")
    return (f"<p><a class='btn' href='/press/offlined-press-kit.zip'>{t['zip']}</a></p>"
            f"<div class='gallery'>{''.join(cards)}</div>"
            f"<p>🎬 <a href='{video}'>{vtext}</a></p>")


CSS_EXTRA = """
.facts th{width:34%;color:var(--muted);font-weight:600}.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px;margin:16px 0}
.gallery figure{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:10px;text-align:center}
.gallery img{border-radius:8px;max-width:100%;height:auto}.gallery figcaption{font-size:.85rem;color:var(--muted);margin-top:6px}
"""


def press_v5(lang, meta, body):
    """Con la v5 publicada, la nota de prensa (escrita para la 4.0) pasa a ser la de la 5.0."""
    if not version_mod.is_v5():
        return meta, body
    x = version_mod.TEXTS[lang]
    meta = {k: v.replace("4.0", "5.0") for k, v in meta.items()}
    body = body.replace("4.0", "5.0")

    def once(pattern, repl, text, flags=re.S):
        new, n = re.subn(pattern, lambda m: m.group(1) + repl + m.group(2), text, count=1, flags=flags)
        if not n:
            raise SystemExit(f"ERROR: la nota de prensa en {lang} no tiene la forma esperada")
        return new
    body = once(r"(<h2>[^<]*</h2>\s*<p class='note'>[^<]*?[·|]\s*)[^<·|]*(</p>\s*<h3>)", DATE_V5[lang], body)
    body = once(r"(</h3>\s*<p><strong>).*?(</strong></p>)", x["press_sub"], body)
    items = "\n".join(f"<li><strong>{x[f'c{n}t']}.</strong> {x[f'c{n}d']}</li>" for n in range(1, 8))
    return meta, once(r"(<p><strong>[^<]*5\.0[^<]*</strong></p>\s*<ul>\n).*?(\n</ul>)", items, body)


DATE_V5 = {"es": "2 de enero de 2027", "en": "January 2, 2027", "fr": "2 janvier 2027", "pt": "2 de janeiro de 2027",
           "de": "2. Januar 2027", "it": "2 gennaio 2027", "zh": "2027年1月2日", "hi": "2 जनवरी 2027",
           "ar": "2 يناير 2027", "ru": "2 января 2027 года"}


def build_press(dist, ctx, topics_mod, releases):
    pages = load(ctx["langs"], topics_mod.parse)
    if not pages:
        return {}
    pages = {l: press_v5(l, m, b) for l, (m, b) in pages.items()}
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
