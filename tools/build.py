"""
Offlined website - static build.

Turns the Blogger theme (src/index.blogger.html) into a static site in dist/:
  dist/es/index.html, dist/en/index.html ... one real page per language
  dist/index.html    language chooser (x-default) that also redirects old ?lang=xx links
  dist/404.html      sends old Blogger URLs (/p/....html) to the home page
  dist/img/          images copied from Blogger's CDN (cached in src/img/)
  dist/sitemap.xml, robots.txt, llms.txt, CNAME, .nojekyll

Then (unless --no-prerender) it opens every language page in Microsoft Edge
(Playwright) and writes the translated texts into the HTML itself, so search
engines and AI crawlers that don't run JavaScript see each language too.

Usage:  python tools/build.py            (full build)
        python tools/build.py --no-prerender
"""
import base64
import html
import json
import os
import re
import shutil
import sys
import threading
import urllib.request
from datetime import date
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import version as version_mod  # noqa: E402
import topics as topics_mod  # noqa: E402
import news as news_mod  # noqa: E402
import press as press_mod  # noqa: E402
import ecosystem as eco_mod  # noqa: E402
import guides as guides_mod  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "index.blogger.html"
IMG_CACHE = ROOT / "src" / "img"
STATIC = ROOT / "src" / "static"          # files copied as-is to dist/ (llms.txt...)
DIST = Path(os.environ.get("OFL_DIST") or ROOT / "dist")   # OFL_DIST: para probar sin tocar dist/

SITE = "https://www.offlined.org"
LANGS = ["es", "en", "fr", "pt", "de", "it", "zh", "hi", "ar", "ru"]
LANG_NAMES = {"es": "Español", "en": "English", "fr": "Français", "pt": "Português",
              "de": "Deutsch", "it": "Italiano", "zh": "中文", "hi": "हिन्दी",
              "ar": "العربية", "ru": "Русский"}

# ---------------------------------------------------------------- structured data (schema.org)
# Official profiles of Offlined: Google and AI assistants join them into one entity.
# Add the Wikidata item (https://www.wikidata.org/wiki/Q...) and the AlternativeTo page
# (https://alternativeto.net/software/offlined/about/) here once they exist and are approved.
ORG_SAME_AS = [
    "https://x.com/Offlined_org",
    "https://www.youtube.com/@Offlined_org",
    "https://www.reddit.com/r/Offlined/",
    "https://github.com/Aruvaro-Chulvi/OFFLINED",
    "https://sourceforge.net/projects/offlined/",
    "https://archive.org/details/offlined-v4.0.0",
]
APP_SAME_AS = [
    "https://github.com/Aruvaro-Chulvi/OFFLINED",
    "https://sourceforge.net/projects/offlined/",
    "https://archive.org/details/offlined-v4.0.0",
]
LOGO_URL = f"{SITE}/press/offlined-logo-300.png"
PEOPLE = [
    {"@type": "Person", "@id": f"{SITE}/#alvaro", "name": "Álvaro C. Chulvi",
     "sameAs": ["https://github.com/Aruvaro-Chulvi", "https://alternativeto.net/user/alvaro-c-chulvi/"]},
    {"@type": "Person", "@id": f"{SITE}/#eric", "name": "Eric Uguet"},
]


def page_url(lang):
    return f"{SITE}/{lang}/"


def fail(msg):
    sys.exit(f"ERROR: {msg}")


def must_sub(pattern, repl, text, what, count=0, flags=0):
    new, n = re.subn(pattern, repl, text, count=count, flags=flags)
    if n == 0:
        fail(f"no encuentro {what} en la plantilla")
    return new


# ---------------------------------------------------------------- Blogger -> HTML
def split_head_blocks(src):
    """Returns (before, {lang: head_block}, after) from the b:if chain in <head>."""
    start = src.index("<b:if cond='data:blog.url contains")
    end_marker = "<!-- Idiomas para los buscadores"
    end = src.index(end_marker)
    chain = src[start:end]
    blocks = {}
    parts = re.split(r"<b:if cond='data:blog\.url contains &quot;lang=([a-z]{2})&quot;'>", chain)
    # parts: ['', 'en', block, 'fr', block, ...]; each block ends at its <b:else/>
    for i in range(1, len(parts), 2):
        lang, body = parts[i], parts[i + 1]
        blocks[lang] = body.split("<b:else/>")[0].strip()
    missing = [l for l in LANGS if l not in blocks]
    if missing:
        fail(f"faltan bloques de cabecera para {missing}")
    after = src[end:]
    # drop the old ?lang=xx hreflang list (regenerated below)
    after = re.sub(r"<!-- Idiomas para los buscadores.*?hreflang='x-default' rel='alternate'/>\s*",
                   "", after, count=1, flags=re.S)
    return src[:start], blocks, after


def unescape_xml_blocks(text):
    """In Blogger's XML, <script>/<style> without CDATA have their text escaped
    (&#39; &quot; &amp;...). HTML reads them raw, so decode them."""
    def fix(m):
        open_tag, body, close_tag = m.group(1), m.group(2), m.group(3)
        if "<![CDATA[" in body:
            return m.group(0)
        return open_tag + html.unescape(body) + close_tag
    return re.sub(r"(<(?:script|style)\b[^>]*>)(.*?)(</(?:script|style)>)", fix, text, flags=re.S)


# HTML elements that are NOT void: XML's <div/> must become <div></div> in HTML,
# otherwise the browser leaves them open (an open <iframe/> swallows the rest of the page).
NON_VOID = ("div|span|iframe|p|i|b|em|strong|ul|ol|li|section|button|td|th|tr|table|tbody|"
            "textarea|video|audio|canvas|label|select|option|main|header|footer|nav|article|"
            "aside|h[1-6]|small|code|pre|form|figure|figcaption|picture|object|summary|details|dl|dt|dd|blockquote")
SELF_CLOSE_RE = re.compile(r"<(" + NON_VOID + r")(\s[^<>]*?)?/>", re.I)


def expand_self_closing(text):
    """Applies only outside <script>/<style> blocks."""
    out, pos = [], 0
    for m in re.finditer(r"<(script|style)\b[^>]*>.*?</\1>", text, flags=re.S | re.I):
        out.append(SELF_CLOSE_RE.sub(lambda s: f"<{s.group(1)}{s.group(2) or ''}></{s.group(1)}>", text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(SELF_CLOSE_RE.sub(lambda s: f"<{s.group(1)}{s.group(2) or ''}></{s.group(1)}>", text[pos:]))
    return "".join(out)


def hreflang_links():
    out = ["<!-- Idiomas para los buscadores: cada idioma vive en /xx/ -->"]
    for l in LANGS:
        out.append(f"<link href='{page_url(l)}' hreflang='{l}' rel='alternate'/>")
    out.append(f"<link href='{SITE}/' hreflang='x-default' rel='alternate'/>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- images
IMG_RE = re.compile(r"https://blogger\.googleusercontent\.com/img/[^\"'`\s)<>&\\]+")


def localize_images(text):
    IMG_CACHE.mkdir(parents=True, exist_ok=True)
    urls = sorted(set(IMG_RE.findall(text)))
    mapping, used = {}, {}
    for u in urls:
        name = u.rstrip("/").rsplit("/", 1)[-1]
        if not re.fullmatch(r"[\w.\-]+\.(png|jpe?g|gif|webp|svg|ico)", name, re.I):
            name = f"img_{abs(hash(u)) % 10**8}.png"
        # same file name, different size suffix (s1600 / w640...) -> keep both
        if name in used and used[name] != u:
            stem, ext = name.rsplit(".", 1)
            size = re.search(r"/([swh]\d+[^/]*)/[^/]+$", u)
            name = f"{stem}_{size.group(1) if size else len(used)}.{ext}"
        used[name] = u
        dest = IMG_CACHE / name
        if not dest.exists():
            print(f"  descargando {name}")
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                dest.write_bytes(r.read())
        mapping[u] = name
    for u, name in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(u, f"/img/{name}")
    return text, mapping


# ---------------------------------------------------------------- per-language page
PAGE_LANG_SCRIPT = (
    "<script>window.OFL_PAGE_LANG='{l}';"
    "try{{localStorage.setItem('offlined_lang','{l}')}}catch(e){{}}</script>\n"
)


def common_patches(body):
    """Patches shared by every language page (applied once to the body/scripts)."""
    # Language comes from the path (/en/), not from ?lang=xx
    body = must_sub(r"var URL_LANG = \(location\.search", "var URL_LANG = window.OFL_PAGE_LANG || (location.search",
                    body, "URL_LANG", count=1)
    body = must_sub(r"function syncLangInUrl\(\)\{", "function syncLangInUrl(){\n  if(window.OFL_PAGE_LANG) return;",
                    body, "syncLangInUrl", count=1)
    # Changing language = going to that language's page
    body = must_sub(r"(LANG = b\.dataset\.lang;\s*localStorage\.setItem\('offlined_lang', LANG\);)",
                    r"\1\n    if(window.OFL_PAGE_LANG){ location.href='/'+LANG+'/'+location.hash; return; }",
                    body, "el cambio de idioma de las banderas", count=1)
    body = must_sub(r"function selectSplashLang\(btn\)\{",
                    "function selectSplashLang(btn){\n  if(window.OFL_PAGE_LANG){ var l=btn.getAttribute('data-lang');"
                    " try{localStorage.setItem('offlined_lang',l)}catch(e){} location.href='/'+l+'/'+location.hash; return; }",
                    body, "selectSplashLang", count=1)
    # Real download link for crawlers (the click still opens the notice)
    body = must_sub(r"href='#' onclick='showDlNotice\(\);return false;'",
                    f"href='{version_mod.url()}' onclick='showDlNotice();return false;'",
                    body, "los botones de descarga")
    # The SDK docs (65 KB in base64) are only needed when someone opens them: load them from /assets/
    body = must_sub(r"var _SDK_HTML=b64ToStr\('[^']*'\);", "var _SDK_HTML=null;", body, "el SDK incrustado", count=1)
    body = must_sub(r"function loadSdkFrame\(f\)\{",
                    "function loadSdkFrame(f){\n  if(_SDK_HTML===null){ fetch('/assets/sdk-docs.html').then(function(r){return r.text();})"
                    ".then(function(h){ _SDK_HTML=h; loadSdkFrame(f); }); return; }",
                    body, "loadSdkFrame", count=1)
    # Images below the first screen load only when the visitor gets close to them
    def lazy(m):
        tag = m.group(0)
        # keep eager: first screen, small flags of the language menu and the rotating "who" cards
        # (hidden until shown, they would flash empty for a moment)
        if "loading=" in tag or re.search(r"offlined_hero|offlined_favicon|id='splash-logo'|flag-img|/img/(es|gb|fr|pt|de|it|zh|hi|ar|ru)\.png|alt='(Privacy|Safe home|Travelers|Rural schools|Rural zones|Digital content|Emergency)'", tag):
            return tag
        return tag[:4] + " loading='lazy' decoding='async'" + tag[4:]
    body = re.sub(r"<img\b[^>]*>", lazy, body)
    # Blogger-only markup
    body = re.sub(r"<b:section\b[^>]*/>\s*", "", body)
    body = body.replace("<b:skin><![CDATA[]]></b:skin>", "")
    return body


def only_own_language(rest, lang):
    """OFFL_COPY carries the new texts of the 10 languages (~500 KB). Each page keeps its own
    language plus en/es, which the template uses as fallbacks."""
    start = rest.index("window.OFFL_COPY = ") + len("window.OFFL_COPY = ")
    end = rest.index("\n};", start) + 2
    copy = json.loads(rest[start:end])
    keep = {k: copy[k] for k in dict.fromkeys([lang, "en", "es"]) if k in copy}
    return rest[:start] + json.dumps(keep, ensure_ascii=False, indent=1) + rest[end:]


LD_RE = re.compile(r"(<script type=['\"]application/ld\+json['\"]>)(.*?)(</script>)", re.S)


def enrich_structured_data(page):
    """Completes the home page's Organization and SoftwareApplication nodes: every official
    profile in sameAs, the logo, and the creators as Person nodes linked by @id."""
    found = set()

    def fix(m):
        try:
            data = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        graph = data.get("@graph", [data])
        for node in graph:
            t = node.get("@type")
            if t == "Organization" and node.get("@id") == f"{SITE}/#org":
                node["sameAs"] = list(dict.fromkeys(node.get("sameAs", []) + ORG_SAME_AS))
                node["logo"] = {"@type": "ImageObject", "url": LOGO_URL, "width": 300, "height": 300}
                node["founder"] = [{"@id": p["@id"]} for p in PEOPLE]
                found.add("org")
            elif t == "SoftwareApplication" and node.get("@id") == f"{SITE}/#app":
                node["sameAs"] = list(dict.fromkeys(node.get("sameAs", []) + APP_SAME_AS))
                node["author"] = [{"@id": p["@id"]} for p in PEOPLE]
                found.add("app")
        if "org" in found and "people" not in found and "@graph" in data:
            data["@graph"].extend(PEOPLE)
            found.add("people")
        return m.group(1) + json.dumps(data, ensure_ascii=False) + m.group(3)

    page = LD_RE.sub(fix, page)
    if found != {"org", "app", "people"}:
        fail(f"datos estructurados incompletos en la portada: {sorted(found)}")
    return page


def build_page(lang, head_top, head_block, rest, guides="", topics=None, eco_slug=None):
    page = head_top + head_block + "\n" + hreflang_links() + only_own_language(rest, lang)
    # Card «Todo el ecosistema» of the Collaborate section: link to this language's page
    if eco_slug:
        page = must_sub(r"href='/es/ecosistema/' data-ofl-eco='1'", f"href='/{lang}/{eco_slug}/'", page,
                        "el enlace al ecosistema en Colabora", count=1)
    page = must_sub(r"(<link href='/fonts/base\.css' rel='stylesheet'/>)", lambda m: m.group(1) + topics_mod.script_font(lang),
                    page, "la hoja de fuentes", count=1)
    if guides:
        # Dentro de <main>: el pie es fijo y tapa lo que quede después (main ya deja sitio con su padding)
        page = must_sub(r"(</main>\s*<footer class='footer'>)", lambda m: guides + "\n" + m.group(1), page, "el pie de la web", count=1)
    if topics:
        page = topics_mod.inject_section_links(page, lang, topics)
    page = page.replace(f"{SITE}/?lang={lang}", page_url(lang))
    # Vídeo de la portada: en español para /es/, en inglés para los demás idiomas
    if lang != "es":
        page = must_sub(r"(class='fin-play m-rv' href='https://www\.youtube\.com/watch\?v=)[\w-]{11}", r"\g<1>zLaBIJ1OePs", page, "el vídeo de la portada", count=1)
    # RSS: los lectores de noticias lo encuentran solos desde cualquier página
    page = must_sub(r"(<link href='[^']*' hreflang='x-default' rel='alternate'/>)",
                    "\\1\n<link rel='alternate' type='application/atom+xml' title='Offlined' href='" + SITE + "/feed.xml'/>",
                    page, "el hreflang x-default", count=1)
    page = must_sub(r"<html lang='es'[^>]*>",
                    f"<html lang='{lang}' dir='{'rtl' if lang == 'ar' else 'ltr'}'>",
                    page, "<html>", count=1)
    # Social cards and structured data need absolute image URLs
    page = page.replace("content='/img/", f"content='{SITE}/img/").replace('": "/img/', f'": "{SITE}/img/')
    page = enrich_structured_data(page)
    page = must_sub(r"<head>\s*", "<head>\n" + PAGE_LANG_SCRIPT.format(l=lang), page, "<head>", count=1)
    return page


# ---------------------------------------------------------------- root, 404, sitemap
def root_page(og_image):
    links = "\n".join(f"  <li><a href='/{l}/' hreflang='{l}' lang='{l}'>{LANG_NAMES[l]}</a></li>" for l in LANGS)
    alts = hreflang_links()
    langs_js = json.dumps(LANGS)
    return f"""<!DOCTYPE html>
<html lang='en'>
<head>
<meta charset='utf-8'/>
<meta name='viewport' content='width=device-width, initial-scale=1'/>
<title>Offlined · Wikipedia, maps and AI without internet</title>
<meta name='description' content='Offlined is a free, portable Windows app with Wikipedia, maps, local AI, an office suite and a 3D world that work without internet. No accounts, no tracking.'/>
<link rel='canonical' href='{SITE}/'/>
{alts}<meta property='og:image' content='{og_image}'/>
<meta name='theme-color' content='#05070d'/>
<link rel='icon' href='/img/offlined_favicon_01.png'/>
<script>
(function(){{
  var L = {langs_js}, l = null;
  var m = location.search.match(/[?&]lang=([a-z]{{2}})/);
  if (m && L.indexOf(m[1]) >= 0) l = m[1];
  if (!l) {{ try {{ l = localStorage.getItem('offlined_lang'); }} catch(e) {{}} }}
  if (!l || L.indexOf(l) < 0) {{
    var n = (navigator.languages || [navigator.language || 'en']);
    for (var i = 0; i < n.length && !l; i++) {{ var c = (n[i] || '').slice(0,2); if (L.indexOf(c) >= 0) l = c; }}
  }}
  location.replace('/' + (l || 'en') + '/' + location.hash);
}})();
</script>
<style>body{{background:#05070d;color:#e5e7eb;font:16px/1.5 system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0}}a{{color:#4ade80}}ul{{list-style:none;padding:0;columns:2}}</style>
</head>
<body>
<main>
<h1>Offlined</h1>
<p>Wikipedia, maps and AI without internet.</p>
<ul>
{links}
</ul>
</main>
</body>
</html>
"""


NOT_FOUND = """<!DOCTYPE html>
<html lang='en'><head><meta charset='utf-8'/><meta name='robots' content='noindex'/>
<title>Offlined</title>
<script>location.replace('/' + location.hash);</script>
</head><body><p><a href='/'>Offlined</a></p></body></html>
"""


def sitemap(topic_groups=()):
    today = date.today().isoformat()
    urls = []
    groups = [({l: page_url(l) for l in LANGS}, f"{SITE}/")]
    groups += [(g, g.get("en") or next(iter(g.values()))) for g in topic_groups]
    for group, default in groups:
        for l, loc in group.items():
            alts = "".join(f"\n    <xhtml:link rel='alternate' hreflang='{a}' href='{u}'/>" for a, u in group.items())
            alts += f"\n    <xhtml:link rel='alternate' hreflang='x-default' href='{default}'/>"
            urls.append(f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{today}</lastmod>{alts}\n  </url>")
    return ("<?xml version='1.0' encoding='UTF-8'?>\n"
            "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9' xmlns:xhtml='http://www.w3.org/1999/xhtml'>\n"
            + "\n".join(urls) + "\n</urlset>\n")


ROBOTS = f"""User-agent: *
Allow: /
Disallow: /assets/

Sitemap: {SITE}/sitemap.xml
"""


# ---------------------------------------------------------------- prerender
# Image alt texts that were written in English (or Spanish) for every language.
# Card images take the title of their card; the rest are translated here.
ALT_FROM_KEY = {"Privacy": "who_1_title", "Safe home": "who_2_title", "Travelers": "who_3_title",
                "Rural schools": "who_4_title", "Rural zones": "who_5_title",
                "Digital content": "who_6_title", "Emergency": "who_7_title"}
ALT_TEXT = {
    "Offlined: Mapas 3D en vuelo sobre Madrid": {
        "es": "Offlined: Mapas 3D en vuelo sobre Madrid", "en": "Offlined: 3D Map Flight over Madrid",
        "fr": "Offlined : Cartes 3D en vol au-dessus de Madrid", "pt": "Offlined: Mapas 3D em voo sobre Madrid",
        "de": "Offlined: 3D-Kartenflug über Madrid", "it": "Offlined: Mappe 3D in volo sopra Madrid",
        "zh": "Offlined：3D 地图飞行 飞越马德里", "hi": "Offlined: मैड्रिड के ऊपर 3D मानचित्र उड़ान",
        "ar": "Offlined: خرائط ثلاثية الأبعاد من الجو فوق مدريد", "ru": "Offlined: Полёт по 3D-картам над Мадридом"},
    "Offlined Apps": {
        "es": "Apps portables dentro de Offlined", "en": "Portable apps inside Offlined",
        "fr": "Applications portables dans Offlined", "pt": "Apps portáteis dentro do Offlined",
        "de": "Portable Apps in Offlined", "it": "App portatili dentro Offlined",
        "zh": "Offlined 中的便携应用", "hi": "Offlined के अंदर पोर्टेबल ऐप्स",
        "ar": "تطبيقات محمولة داخل Offlined", "ru": "Портативные приложения в Offlined"},
    "Add-ons": {
        "es": "Add-ons de Offlined", "en": "Offlined add-ons", "fr": "Modules complémentaires d'Offlined",
        "pt": "Add-ons do Offlined", "de": "Add-ons für Offlined", "it": "Add-on di Offlined",
        "zh": "Offlined 插件", "hi": "Offlined ऐड-ऑन", "ar": "إضافات Offlined", "ru": "Дополнения Offlined"},
    "Offlined Disk": {
        "es": "Offlined en un SSD externo USB", "en": "Offlined on an external USB SSD",
        "fr": "Offlined sur un SSD externe USB", "pt": "Offlined num SSD externo USB",
        "de": "Offlined auf einer externen USB-SSD", "it": "Offlined su un SSD esterno USB",
        "zh": "装在外置 USB 固态硬盘上的 Offlined", "hi": "बाहरी USB SSD पर Offlined",
        "ar": "Offlined على قرص SSD خارجي عبر USB", "ru": "Offlined на внешнем USB SSD"},
    "Álvaro y Eric": {
        "es": "Álvaro y Eric", "en": "Álvaro and Eric", "fr": "Álvaro et Eric", "pt": "Álvaro e Eric",
        "de": "Álvaro und Eric", "it": "Álvaro ed Eric", "zh": "Álvaro 和 Eric", "hi": "Álvaro और Eric",
        "ar": "Álvaro وEric", "ru": "Álvaro и Eric"},
    "flag": {l: n for l, n in LANG_NAMES.items()},
}

PRERENDER_JS = r"""
async (ALT) => {
  const L = window.OFL_PAGE_LANG;
  const T = (window.I18N && window.I18N[L]) || {};
  const raw = await (await fetch(location.pathname, {cache: 'no-store'})).text();
  const doc = new DOMParser().parseFromString(raw, 'text/html');
  let n = 0;
  doc.querySelectorAll('[data-i18n]').forEach(el => {
    const k = el.getAttribute('data-i18n');
    if (T[k] !== undefined && el.innerHTML !== T[k]) { el.innerHTML = T[k]; n++; }
  });
  let a = 0;
  doc.querySelectorAll('img[alt]').forEach(img => {
    const k = img.getAttribute('alt');
    let v = ALT.text[k] && ALT.text[k][L];
    if (!v && ALT.key[k] && T[ALT.key[k]]) {
      const tmp = doc.createElement('div'); tmp.innerHTML = T[ALT.key[k]]; v = tmp.textContent.trim();
    }
    if (v && v !== k) { img.setAttribute('alt', v); a++; }
  });
  const dt = raw.match(/^\s*<!DOCTYPE[^>]*>/i);
  return {n, a, html: (dt ? dt[0] : '<!DOCTYPE html>') + '\n' + doc.documentElement.outerHTML + '\n'};
}
"""


def prerender():
    """Abre cada idioma en Edge y guarda el HTML ya traducido (cuatro páginas a la vez)."""
    import asyncio
    from playwright.async_api import async_playwright

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    class Server(ThreadingHTTPServer):
        request_queue_size = 256  # cuatro páginas a la vez abren muchas conexiones de golpe

        def handle_error(self, *a):
            pass

    srv = Server(("127.0.0.1", 0), partial(Quiet, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    async def one(browser, sem, l):
        async with sem:
            page = await browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.goto(f"{base}/{l}/", wait_until="load")
            await page.wait_for_timeout(1500)
            res = await page.evaluate(PRERENDER_JS, {"key": ALT_FROM_KEY, "text": ALT_TEXT})
            await page.close()
        (DIST / l / "index.html").write_text(res["html"], encoding="utf-8", newline="")
        print(f"  {l}: {res['n']} textos y {res['a']} textos alternativos traducidos en el HTML" + (f"  (errores JS: {errors[:2]})" if errors else ""))

    async def run():
        async with async_playwright() as p:
            browser = await p.chromium.launch(channel="msedge", headless=True)
            sem = asyncio.Semaphore(4)
            await asyncio.gather(*(one(browser, sem, l) for l in LANGS))
            await browser.close()

    try:
        asyncio.run(run())
    finally:
        srv.shutdown()


# ---------------------------------------------------------------- main
def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if not SRC.exists():
        fail(f"no existe {SRC}")
    src = SRC.read_text(encoding="utf-8")

    print("0/5 Leyendo las releases de GitHub (descarga, Novedades, RSS, version.json)...")
    releases = version_mod.choose(news_mod.fetch_releases())
    print(f"  la descarga de la web es la {releases[0]['tag']}"
          + ("" if version_mod.is_v5() else " (con el aviso de que la v5 llega después)"))
    src = version_mod.addon_versions(version_mod.render(src))

    print("1/5 Convirtiendo la plantilla de Blogger...")
    head_top, blocks, rest = split_head_blocks(src)
    # Zoom allowed on mobile (accessibility)
    head_top = head_top.replace("initial-scale=1, minimum-scale=1, maximum-scale=1, viewport-fit=cover",
                                "initial-scale=1, viewport-fit=cover")
    head_top = unescape_xml_blocks(head_top)
    sdk_b64 = re.search(r"var _SDK_HTML=b64ToStr\('([^']*)'\);", rest)
    if not sdk_b64:
        fail("no encuentro el SDK incrustado (_SDK_HTML)")
    sdk_html = base64.b64decode(sdk_b64.group(1)).decode("utf-8")
    rest = expand_self_closing(common_patches(unescape_xml_blocks(rest)))
    blocks = {l: unescape_xml_blocks(b) for l, b in blocks.items()}

    print("2/5 Copiando imágenes de Blogger a /img/ ...")
    joined = "\x00".join([head_top, rest] + [blocks[l] for l in LANGS])
    joined, mapping = localize_images(joined)
    parts = joined.split("\x00")
    head_top, rest, blk = parts[0], parts[1], parts[2:]
    blocks = dict(zip(LANGS, blk))
    print(f"  {len(mapping)} imágenes")

    zm = re.search(r"var Z = (\{\"wiki\".*?\});", rest)
    if not zm:
        fail("no encuentro los tamaños de la calculadora (var Z)")
    tctx = {"site": SITE, "langs": LANGS, "names": LANG_NAMES, "download": version_mod.url(),
            "today": date.today().isoformat(), "wiki_sizes": json.loads(zm.group(1))["wiki"],
            "topics": topics_mod.load_topics(LANGS)}
    tctx["news_slugs"] = dict(news_mod.SLUG)
    for l in LANGS:
        topics_mod.UI[l]["news"] = news_mod.T[l]["nav"]
    tctx["press_slugs"] = {l: m["slug"] for l, (m, b) in press_mod.load(LANGS, topics_mod.parse).items()}
    for l, sl in tctx["press_slugs"].items():
        topics_mod.UI[l]["press"] = press_mod.load([l], topics_mod.parse)[l][0]["nav"]
    eco_pages = eco_mod.load(LANGS, topics_mod.parse)
    tctx["eco_slugs"] = {l: m["slug"] for l, (m, b) in eco_pages.items()}
    for l, (m, b) in eco_pages.items():
        topics_mod.UI[l]["eco"] = m["nav"]

    print("3/5 Generando páginas por idioma...")
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "img").mkdir(parents=True)
    for name in set(mapping.values()):
        shutil.copy2(IMG_CACHE / name, DIST / "img" / name)
    for l in LANGS:
        (DIST / l).mkdir()
        page = build_page(l, head_top, blocks[l], rest,
                          topics_mod.footer_links(l, tctx["topics"], (tctx.get("news_slugs") or {}).get(l),
                                                  tctx["press_slugs"].get(l), tctx["eco_slugs"].get(l)),
                          tctx["topics"], tctx["eco_slugs"].get(l))
        if "<b:" in page or "data:blog" in page:
            fail(f"quedan etiquetas de Blogger en /{l}/")
        (DIST / l / "index.html").write_text(page, encoding="utf-8", newline="")
    og = re.search(r"content='([^']+)' property='og:image'", head_top)
    og_image = SITE + og.group(1) if og and og.group(1).startswith("/") else (og.group(1) if og else "")

    print("4/5 Raíz, 404, sitemap, robots, CNAME...")
    (DIST / "index.html").write_text(root_page(og_image), encoding="utf-8")
    (DIST / "404.html").write_text(NOT_FOUND, encoding="utf-8")
    groups = topics_mod.build_topics(DIST, tctx)
    if releases:
        news_mod.write_version_json(DIST, releases, SITE)
        news_mod.write_feed(DIST, releases, SITE)
        groups.append(news_mod.build_news(DIST, releases, tctx, topics_mod))
        print(f"  Novedades, feed.xml y version.json (última: {releases[0]['tag']})")
    pg = press_mod.build_press(DIST, tctx, topics_mod, releases)
    if pg:
        groups.append(pg)
        print(f"  Kit de prensa en {len(pg)} idiomas")
    groups.append(guides_mod.build_guides(DIST, tctx, topics_mod))
    print("  Página «Guías» en 10 idiomas")
    eg = eco_mod.build_ecosystem(DIST, tctx, topics_mod)
    if eg:
        groups.append(eg)
        print(f"  Ecosistema en {len(eg)} idiomas")
    print(f"  {sum(len(g) for g in groups)} páginas de guías ({len(groups)} temas)")
    (DIST / "sitemap.xml").write_text(sitemap(groups), encoding="utf-8")
    (DIST / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    (DIST / "CNAME").write_text("www.offlined.org\n", encoding="utf-8")
    (DIST / "assets").mkdir(exist_ok=True)
    (DIST / "assets" / "sdk-docs.html").write_text(sdk_html, encoding="utf-8", newline="")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")
    if STATIC.exists():
        for f in STATIC.rglob("*"):
            if f.is_file():
                dest = DIST / f.relative_to(STATIC)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dest)
    llms = DIST / "llms.txt"
    llms.write_text(version_mod.render(llms.read_text(encoding="utf-8")), encoding="utf-8")
    left = [str(f.relative_to(DIST)) for f in DIST.rglob("*") if f.suffix in (".html", ".txt", ".xml", ".json")
            and re.search(r"\{\{[#/a-z]", f.read_text(encoding="utf-8"))]
    if left:
        fail(f"quedan marcas {{{{...}}}} sin rellenar en {left[:5]}")

    if "--no-prerender" in sys.argv:
        print("5/5 (sin prerender)")
    else:
        print("5/5 Escribiendo las traducciones en el HTML (Edge sin ventana)...")
        prerender()
    print(f"Listo: {DIST}")


if __name__ == "__main__":
    main()
