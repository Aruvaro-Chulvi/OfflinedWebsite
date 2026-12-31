"""
Páginas por tema (guías): src/pages/<tema>/<idioma>.html  ->  dist/<idioma>/<slug>/index.html

Cada archivo empieza con una cabecera entre líneas '---':

    ---
    slug: wikipedia-sin-conexion
    title: Título para Google (≈ 60 caracteres)
    description: Descripción para Google (≈ 150 caracteres)
    nav: Texto corto del enlace en el pie de la web
    ---
    <h1>...</h1>
    ... HTML del artículo ...

Marcadores que el generador sustituye:
    {{wiki_sizes}}   tabla de tamaños de Wikipedia por idioma (datos de la calculadora de la web)
    {{download}}     botón de descarga
    {{faq}} ... {{/faq}}  preguntas frecuentes: cada <details><summary>P</summary>R</details>
                     también se publica como FAQPage para Google
"""
import html
import json
import re
from pathlib import Path

import version as version_mod

import guides
import webtools

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "src" / "pages"

UI = {
    "es": {"home": "Inicio", "guides": "Guías", "download": "Descargar Offlined", "dl_note": "Windows 10/11 · 64 bits · portable",
           "lang": "Idioma", "other": "Otras guías", "full": "Completa, con imágenes", "nopic": "Sin imágenes",
           "mini": "Mini (resúmenes)", "language": "Idioma", "gb": "GB", "updated": "Actualizado", "back": "Volver a Offlined",
           "footer": "Offlined no está afiliado a la Fundación Wikimedia ni a Kiwix."},
    "en": {"home": "Home", "guides": "Guides", "download": "Download Offlined", "dl_note": "Windows 10/11 · 64-bit · portable",
           "lang": "Language", "other": "More guides", "full": "Full, with images", "nopic": "No images",
           "mini": "Mini (intros only)", "language": "Language", "gb": "GB", "updated": "Updated", "back": "Back to Offlined",
           "footer": "Offlined is not affiliated with the Wikimedia Foundation or Kiwix."},
    "fr": {"home": "Accueil", "guides": "Guides", "download": "Télécharger Offlined", "dl_note": "Windows 10/11 · 64 bits · portable",
           "lang": "Langue", "other": "Autres guides", "full": "Complète, avec images", "nopic": "Sans images",
           "mini": "Mini (résumés)", "language": "Langue", "gb": "Go", "updated": "Mis à jour", "back": "Retour à Offlined",
           "footer": "Offlined n'est affilié ni à la Wikimedia Foundation ni à Kiwix."},
    "pt": {"home": "Início", "guides": "Guias", "download": "Descarregar o Offlined", "dl_note": "Windows 10/11 · 64 bits · portátil",
           "lang": "Idioma", "other": "Outros guias", "full": "Completa, com imagens", "nopic": "Sem imagens",
           "mini": "Mini (resumos)", "language": "Idioma", "gb": "GB", "updated": "Atualizado", "back": "Voltar ao Offlined",
           "footer": "O Offlined não é afiliado à Wikimedia Foundation nem ao Kiwix."},
    "de": {"home": "Start", "guides": "Anleitungen", "download": "Offlined herunterladen", "dl_note": "Windows 10/11 · 64 Bit · portabel",
           "lang": "Sprache", "other": "Weitere Anleitungen", "full": "Vollständig, mit Bildern", "nopic": "Ohne Bilder",
           "mini": "Mini (nur Einleitungen)", "language": "Sprache", "gb": "GB", "updated": "Aktualisiert", "back": "Zurück zu Offlined",
           "footer": "Offlined steht in keiner Verbindung zur Wikimedia Foundation oder zu Kiwix."},
    "it": {"home": "Home", "guides": "Guide", "download": "Scarica Offlined", "dl_note": "Windows 10/11 · 64 bit · portatile",
           "lang": "Lingua", "other": "Altre guide", "full": "Completa, con immagini", "nopic": "Senza immagini",
           "mini": "Mini (solo introduzioni)", "language": "Lingua", "gb": "GB", "updated": "Aggiornato", "back": "Torna a Offlined",
           "footer": "Offlined non è affiliato alla Wikimedia Foundation né a Kiwix."},
    "zh": {"home": "首页", "guides": "指南", "download": "下载 Offlined", "dl_note": "Windows 10/11 · 64 位 · 便携版",
           "lang": "语言", "other": "更多指南", "full": "完整版（含图片）", "nopic": "无图片", "mini": "精简版（仅摘要）",
           "language": "语言", "gb": "GB", "updated": "更新于", "back": "返回 Offlined",
           "footer": "Offlined 与维基媒体基金会及 Kiwix 无任何关联。"},
    "hi": {"home": "होम", "guides": "गाइड", "download": "Offlined डाउनलोड करें", "dl_note": "Windows 10/11 · 64-बिट · पोर्टेबल",
           "lang": "भाषा", "other": "और गाइड", "full": "पूर्ण, चित्रों सहित", "nopic": "बिना चित्रों के", "mini": "मिनी (केवल सारांश)",
           "language": "भाषा", "gb": "GB", "updated": "अपडेट", "back": "Offlined पर वापस",
           "footer": "Offlined का विकिमीडिया फ़ाउंडेशन या Kiwix से कोई संबंध नहीं है।"},
    "ar": {"home": "الرئيسية", "guides": "أدلة", "download": "تنزيل Offlined", "dl_note": "Windows 10/11 · 64 بت · محمول",
           "lang": "اللغة", "other": "أدلة أخرى", "full": "كاملة مع الصور", "nopic": "بدون صور", "mini": "مصغّرة (الملخصات فقط)",
           "language": "اللغة", "gb": "غ.ب", "updated": "آخر تحديث", "back": "العودة إلى Offlined",
           "footer": "لا يرتبط Offlined بمؤسسة ويكيميديا ولا بـ Kiwix."},
    "ru": {"home": "Главная", "guides": "Руководства", "download": "Скачать Offlined", "dl_note": "Windows 10/11 · 64 бит · портативная",
           "lang": "Язык", "other": "Другие руководства", "full": "Полная, с изображениями", "nopic": "Без изображений",
           "mini": "Мини (только вступления)", "language": "Язык", "gb": "ГБ", "updated": "Обновлено", "back": "Вернуться в Offlined",
           "footer": "Offlined не связан с Фондом Викимедиа или Kiwix."},
}

CSS = """
:root{--bg:#05070d;--surface:#0a0f1c;--surface-2:#0d1424;--ink:#e8eef9;--text:#b4c0d4;--muted:#7a879f;--accent:#4ade80;
--line:rgba(148,163,184,.14);--font-body:'Inter','Noto Sans SC','Noto Sans Devanagari','Noto Sans Arabic',system-ui,sans-serif;
--font-head:'Space Grotesk','Inter','Noto Sans SC','Noto Sans Devanagari','Noto Sans Arabic',system-ui,sans-serif;
--font-mono:'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--text);font:1.06rem/1.7 var(--font-body)}
a{color:var(--accent)}img{max-width:100%;height:auto}
.top{position:sticky;top:0;z-index:5;background:rgba(5,7,13,.92);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.top .in{max-width:1100px;margin:0 auto;padding:10px 20px;display:flex;align-items:center;gap:14px}
.brand{display:flex;align-items:center;gap:8px;color:var(--ink);text-decoration:none;font:700 1.15rem var(--font-mono);letter-spacing:.06em}
.brand img{width:28px;height:28px}
.top .sp{flex:1}
.btn{display:inline-block;background:var(--accent);color:#04140a;text-decoration:none;font:700 .9rem var(--font-mono);padding:10px 18px;border-radius:10px}
.langs{position:relative}
.langs summary{list-style:none;cursor:pointer;color:var(--ink);font:600 .85rem var(--font-mono);padding:8px 10px;border:1px solid var(--line);border-radius:8px}
.langs summary::-webkit-details-marker{display:none}
.langs ul{position:absolute;inset-inline-end:0;top:calc(100% + 6px);margin:0;padding:6px;list-style:none;background:var(--surface);border:1px solid var(--line);border-radius:10px;min-width:150px}
.langs li a{display:block;padding:6px 10px;color:var(--text);text-decoration:none;border-radius:6px}.langs li a:hover{background:var(--surface-2);color:var(--ink)}
main{max-width:780px;margin:0 auto;padding:28px 20px 60px}
.crumbs{font:.8rem var(--font-mono);color:var(--muted);margin-bottom:18px}.crumbs a{color:var(--muted)}
h1{font:700 clamp(2rem,5vw,2.9rem)/1.15 var(--font-head);color:var(--ink);margin:.2em 0 .4em}
h2{font:700 1.6rem/1.25 var(--font-head);color:var(--ink);margin:2.2em 0 .6em}
h3{font:600 1.15rem/1.3 var(--font-head);color:var(--ink);margin:1.6em 0 .4em}
.lead{font-size:1.2rem;color:var(--ink);opacity:.9}
.hero{margin:24px 0;border-radius:14px;border:1px solid var(--line)}
.vid{margin:24px 0}.vid-play,.vid iframe{display:block;width:100%;aspect-ratio:16/9;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#000}
.vid-play{position:relative;padding:0;cursor:pointer}.vid-play img{display:block;width:100%;height:100%;object-fit:cover;opacity:.92}
.vid-btn{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:78px;height:78px;border-radius:50%;background:rgba(5,7,13,.78);color:#fff;font-size:30px;line-height:78px;text-align:center;border:2px solid rgba(255,255,255,.85)}
.vid-play:hover .vid-btn,.vid-play:focus-visible .vid-btn{background:var(--accent);color:#05070d}
.vid figcaption{font-size:.86rem;color:var(--muted);margin-top:8px}
.side{float:right;width:190px;margin:4px 0 14px 22px;border-radius:12px}[dir=rtl] .side{float:left;margin:4px 22px 14px 0}
@media (max-width:560px){.side{float:none;display:block;margin:12px auto}}
h2{clear:both}
ol.steps{counter-reset:s;list-style:none;padding:0}ol.steps li{counter-increment:s;position:relative;padding:0 0 14px 46px}
ol.steps li::before{content:counter(s);position:absolute;inset-inline-start:0;top:0;width:30px;height:30px;border-radius:8px;background:var(--accent);color:#04140a;display:grid;place-items:center;font:700 .9rem var(--font-mono)}
[dir=rtl] ol.steps li{padding:0 46px 14px 0}
table{width:100%;border-collapse:collapse;font-size:.95rem;margin:12px 0}th,td{text-align:start;padding:9px 10px;border-bottom:1px solid var(--line)}
th{color:var(--ink);font-weight:600}td.n{font-family:var(--font-mono);white-space:nowrap}tr.me td{color:var(--ink);background:rgba(74,222,128,.07)}
code{font:.9em var(--font-mono);overflow-wrap:anywhere;color:var(--ink)}
.note{font-size:.88rem;color:var(--muted)}
.box{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:22px 0}
details{border-bottom:1px solid var(--line);padding:12px 0}summary{cursor:pointer;color:var(--ink);font-weight:600}details p{margin:.6em 0 0}
.cta{text-align:center;margin:44px 0 10px}.cta .note{margin-top:8px}
.more ul{padding-inline-start:1.1em}
@media (max-width:560px){.top .in{gap:8px;padding:8px 12px}.brand{font-size:.95rem;gap:6px}.brand img{width:24px;height:24px}
.top .btn{padding:8px 10px;font-size:.74rem;white-space:nowrap}.langs summary{white-space:nowrap;padding:7px 8px}}
@media (max-width:420px){.top .in{gap:6px;padding:8px 10px}.brand{font-size:.8rem;gap:5px}.brand img{width:22px;height:22px}.top .btn{padding:8px;font-size:.66rem}}
.notes h3{font-size:1.25rem}.notes h4{font-size:1.05rem;color:var(--ink);margin:1.3em 0 .3em}.notes li{margin:.25em 0}
blockquote{margin:12px 0;padding:10px 14px;border-inline-start:3px solid var(--accent);background:var(--surface);border-radius:8px}
details.rel{border:1px solid var(--line);border-radius:12px;padding:10px 16px;margin:10px 0}details.rel[open]{background:var(--surface)}
footer{border-top:1px solid var(--line);text-align:center;font-size:.82rem;color:var(--muted);padding:26px 20px}
footer a{color:var(--muted)}
button.btn{border:0;cursor:pointer}.plan p{margin:.9em 0 0!important}.plan .pbtn{text-align:center}
.plan td:first-child{white-space:nowrap}.plan th:last-child,.plan td:last-child{text-align:center}.plan td:last-child{font-size:1.3rem;line-height:1}
@media screen and (max-width:560px){.cards thead{display:none}.cards,.cards tbody,.cards tr,.cards td{display:block}.cards tr{border-bottom:1px solid var(--line);padding:12px 0}.cards td{border:0;padding:3px 0}.cards td[data-h]::before{content:attr(data-h);display:block;font-size:.82rem;color:var(--muted)}}
@media screen and (max-width:560px){.plan thead{display:none}.plan table,.plan tbody{display:block}.plan tr{display:grid;grid-template-columns:1fr auto;border-bottom:1px solid var(--line);padding:10px 0}.plan td{border:0;padding:2px 4px}.plan td:first-child{grid-column:1/-1}.plan p{overflow-wrap:anywhere}}
/* Al imprimir: fondo blanco; si la guía tiene una hoja .plan, sale solo la hoja */
@media print{:root{--bg:#fff;--surface:#fff;--ink:#000;--text:#111;--muted:#444;--accent:#000;--line:#999}
.top,.crumbs,.cta,.more,.pbtn,footer{display:none!important}main{max-width:none;padding:0}.box{border:0;padding:0}
main:has(.plan)>*:not(.plan){display:none!important}.plan{margin:0}.plan h2{font-size:2rem}.plan td{padding:14px 10px}.plan p{margin-top:2em!important}
.plan::after{content:'offlined.org';display:block;margin-top:3em;font:.8rem var(--font-mono);color:#444}}
"""


def parse(path):
    text = version_mod.render(path.read_text(encoding="utf-8"), path.stem)
    m = re.match(r"﻿?---\s*\n(.*?)\n---\s*\n(.*)", text, re.S)
    if not m:
        raise SystemExit(f"ERROR: {path} no empieza con la cabecera ---")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    for k in ("slug", "title", "description", "nav"):
        if not meta.get(k):
            raise SystemExit(f"ERROR: a {path} le falta '{k}' en la cabecera")
    return meta, m.group(2)


def load_topics(langs):
    """{topic: {lang: (meta, body)}} for every src/pages/<topic>/<lang>.html."""
    topics = {}
    if not PAGES.exists():
        return topics
    order = ["wikipedia", "ia-local", "mapas", "ninos", "emergencias", "wiki-flight",
             "wikipedia-usb", "alternativas-chatgpt", "comparativa", "ia-cabe", "wikipedia-tamano", "google-datos", "datos-dinero", "rastreo-webs", "desconexion",
             "navegador-datos", "ia-conversaciones", "cuentas-antiguas", "fotos-hijos"]
    dirs = sorted((p for p in PAGES.iterdir() if p.is_dir()),
                  key=lambda p: (order.index(p.name) if p.name in order else len(order), p.name))
    for d in dirs:
        for l in langs:
            f = d / f"{l}.html"
            if f.exists():
                topics.setdefault(d.name, {})[l] = parse(f)
    return topics


def wiki_table(lang, sizes, names):
    u = UI[lang]
    def fmt(v):
        if v is None:
            return "—"
        return (f"{v:g}" if v >= 1 else f"{v:.2g}").replace(".", "," if lang in ("es", "fr", "pt", "de", "it", "ru") else ".") + " " + u["gb"]
    rows = []
    for l, s in sizes.items():
        cls = " class='me'" if l == lang else ""
        rows.append(f"<tr{cls}><td>{names[l]}</td><td class='n'>{fmt(s.get('maxi'))}</td>"
                    f"<td class='n'>{fmt(s.get('nopic'))}</td><td class='n'>{fmt(s.get('mini'))}</td></tr>")
    return (f"<table><thead><tr><th>{u['language']}</th><th>{u['full']}</th><th>{u['nopic']}</th><th>{u['mini']}</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>")


# Tutorial videos on YouTube (channel @Offlined_org). Spanish pages show the
# Spanish video; every other language the English one (burned-in English captions).
VIDEOS = {
    "wikipedia":   {"es": ("Lln4NogHGKc", "Cómo tener la Wikipedia SIN INTERNET en tu PC (gratis, Windows)"),
                    "en": ("Gxw6h8I_q74", "How to get Wikipedia OFFLINE on your PC (free, Windows)"),
                    "poster": "wikipedia", "dur": "PT1M5S"},
    "ia-local":    {"es": ("OfReyVqwYVc", "IA en tu PC SIN INTERNET: un chat privado que cita la Wikipedia (gratis)"),
                    "en": ("Q4fBGrDkRx0", "AI on your PC WITHOUT INTERNET: a private chat that cites Wikipedia (free)"),
                    "poster": "ia-local", "dur": "PT1M"},
    "mapas":       {"es": ("rSZ40mTmT1A", "Mapas del mundo SIN INTERNET en tu PC… y vuela sobre ellos en 3D"),
                    "en": ("_7SuM6dBkdg", "World maps WITHOUT INTERNET on your PC… and fly over them in 3D"),
                    "poster": "mapas", "dur": "PT47S"},
}
VIDEOS["wiki-flight"] = VIDEOS["mapas"]
VIDEO_DATE = "2026-12-12"
VIDEO_UI = {
    "es": ("Ver el vídeo (1 min)", "Se carga desde YouTube al pulsar.", "Verlo en YouTube"),
    "en": ("Watch the video (1 min)", "Loads from YouTube when you press play.", "Watch on YouTube"),
    "fr": ("Voir la vidéo (1 min, en anglais)", "Se charge depuis YouTube quand vous appuyez.", "Voir sur YouTube"),
    "pt": ("Ver o vídeo (1 min, em inglês)", "Carrega do YouTube quando carregar no play.", "Ver no YouTube"),
    "de": ("Video ansehen (1 Min., auf Englisch)", "Wird erst beim Abspielen von YouTube geladen.", "Auf YouTube ansehen"),
    "it": ("Guarda il video (1 min, in inglese)", "Si carica da YouTube quando premi play.", "Guarda su YouTube"),
    "zh": ("观看视频（1 分钟，英语）", "点击播放时才会从 YouTube 加载。", "在 YouTube 上观看"),
    "hi": ("वीडियो देखें (1 मिनट, अंग्रेज़ी में)", "चलाने पर ही YouTube से लोड होता है।", "YouTube पर देखें"),
    "ar": ("شاهد الفيديو (دقيقة واحدة، بالإنجليزية)", "يُحمَّل من YouTube عند الضغط على التشغيل فقط.", "شاهده على YouTube"),
    "ru": ("Смотреть видео (1 мин, на английском)", "Загружается с YouTube только после нажатия.", "Смотреть на YouTube"),
}


IA_MIRROR = "https://archive.org/details/offlined-v4.0.0"
ALSO_ON = {"es": "También en", "en": "Also on", "fr": "Aussi sur", "pt": "Também em", "de": "Auch auf",
           "it": "Anche su", "zh": "也可从这里下载：", "hi": "यहाँ भी:", "ar": "متوفر أيضًا على", "ru": "Также на"}


def video_block(topic, lang, site):
    """Lightweight video: a local poster that only loads YouTube (nocookie) on click.
    Returns (html, VideoObject for JSON-LD) or ("", None)."""
    v = VIDEOS.get(topic)
    if not v:
        return "", None
    vl = "es" if lang == "es" else "en"
    vid, title = v[vl]
    label, note, yt = VIDEO_UI[lang]
    poster = f"/video/{v['poster']}-{vl}.jpg"
    cc = "" if lang in ("es", "en") else f"&amp;hl={lang}"
    src = f"https://www.youtube-nocookie.com/embed/{vid}?autoplay=1&amp;rel=0{cc}"
    t = html.escape(title, quote=True)
    out = (f"<figure class='vid'><button type='button' class='vid-play' aria-label='{html.escape(label, quote=True)}' "
           f"onclick=\"this.outerHTML='&lt;iframe src=&quot;{src}&quot; title=&quot;{t}&quot; allow=&quot;autoplay; encrypted-media; picture-in-picture; fullscreen&quot; allowfullscreen&gt;&lt;/iframe&gt;'\">"
           f"<img src='{poster}' alt='{t}' width='960' height='540' loading='lazy'/><span class='vid-btn' aria-hidden='true'>▶</span></button>"
           f"<figcaption><strong>{html.escape(label)}</strong> · {html.escape(note)} "
           f"<a href='https://www.youtube.com/watch?v={vid}' rel='noopener'>{html.escape(yt)}</a></figcaption></figure>")
    ld = {"@type": "VideoObject", "name": title, "description": title, "inLanguage": vl,
          "thumbnailUrl": f"{site}{poster}", "uploadDate": VIDEO_DATE, "duration": v["dur"],
          "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}",
          "url": f"https://www.youtube.com/watch?v={vid}", "publisher": {"@id": f"{site}/#org"}}
    return out, ld


CSS += webtools.CSS_EXTRA

def render(topic, lang, meta, body, ctx):
    u = UI[lang]
    site, langs, names = ctx["site"], ctx["langs"], ctx["names"]
    versions = ctx["topics"][topic]
    url = f"{site}/{lang}/{meta['slug']}/"

    vhtml, vld = video_block(topic, lang, site)
    if vhtml:
        if re.search(r"<img class='hero'[^>]*/>", body):
            body = re.sub(r"<img class='hero'[^>]*/>", lambda m: vhtml, body, count=1)
        else:
            body = re.sub(r"(<p class='lead'>.*?</p>)", lambda m: m.group(1) + "\n\n" + vhtml, body, count=1, flags=re.S)
    body = body.replace("{{wiki_sizes}}", wiki_table(lang, ctx["wiki_sizes"], names))
    body, is_tool = webtools.expand(body, lang, ctx, u)
    body = body.replace("{{download}}", f"<div class='cta'><a class='btn' href='{ctx['download']}'>{u['download']}</a>"
                                        f"<div class='note'>{u['dl_note']}<br/>{ALSO_ON[lang]} "
                                        f"<a href='https://sourceforge.net/projects/offlined/'>SourceForge</a> · "
                                        f"<a href='{IA_MIRROR}'>Internet Archive</a></div></div>")
    faq = []
    def faq_block(m):
        for q, a in re.findall(r"<details>\s*<summary>(.*?)</summary>(.*?)</details>", m.group(1), re.S):
            faq.append({"@type": "Question", "name": html.unescape(re.sub(r"<[^>]+>", "", q)).strip(),
                        "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\s+", " ", a).strip()}})
        return m.group(1)
    body = re.sub(r"\{\{faq\}\}(.*?)\{\{/faq\}\}", faq_block, body, flags=re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    h1_text = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else meta["title"]

    alts = "\n".join(f"<link rel='alternate' hreflang='{l}' href='{site}/{l}/{versions[l][0]['slug']}/'/>"
                     for l in langs if l in versions)
    alts += f"\n<link rel='alternate' hreflang='x-default' href='{site}/{'en' if 'en' in versions else lang}/{versions.get('en', versions[lang])[0]['slug']}/'/>"
    lang_links = "".join(f"<li><a href='/{l}/{versions[l][0]['slug']}/' hreflang='{l}' lang='{l}'>{names[l]}</a></li>"
                         for l in langs if l in versions)
    others = [(t, v[lang][0]) for t, v in ctx["topics"].items() if t != topic and lang in v]
    more = ""
    if others:
        more = (f"<nav class='more box'><h2 style='margin-top:0'>{u['other']}</h2><ul>"
                + "".join(f"<li><a href='/{lang}/{m['slug']}/'>{html.escape(m['nav'])}</a></li>" for t, m in others)
                + f"</ul><p style='margin-bottom:0'><a href='/{lang}/{guides.SLUGS[lang]}/'><strong>{html.escape(guides.T[lang]['nav'])}</strong></a></p></nav>")

    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": h1_text, "description": meta["description"], "inLanguage": lang,
         "url": url, "image": f"{site}/img/offlined_og_v4.jpg", "dateModified": ctx["today"],
         "author": {"@type": "Organization", "name": "Offlined", "url": f"{site}/"},
         "publisher": {"@id": f"{site}/#org"}, "about": {"@id": f"{site}/#app"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Offlined", "item": f"{site}/{lang}/"},
            {"@type": "ListItem", "position": 2, "name": u["guides"], "item": f"{site}/{lang}/{guides.SLUGS[lang]}/"},
            {"@type": "ListItem", "position": 3, "name": h1_text, "item": url}]},
    ]}
    if faq:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": faq})
    if is_tool:
        ld["@graph"].append({"@type": "WebApplication", "name": h1_text, "url": url, "inLanguage": lang,
                             "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any (web browser)",
                             "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
                             "publisher": {"@id": f"{site}/#org"}})
    if vld:
        ld["@graph"].append(vld)

    slugs = {l: versions[l][0]["slug"] for l in langs if l in versions}
    return page_shell(lang, meta["title"], meta["description"], url, slugs, body, ld, ctx,
                      crumb=u["guides"], more=more, crumb_url=f"/{lang}/{guides.SLUGS[lang]}/")


def script_font(lang):
    """Extra stylesheet for the languages whose script is not in base.css (see tools/get_fonts.py)."""
    return f"<link rel='stylesheet' href='/fonts/{lang}.css'/>" if lang in ("zh", "hi", "ar") else ""


def page_shell(lang, title, description, url, slugs, body, ld, ctx, crumb="", more="", og_type="article", crumb_url=""):
    """Common HTML around a guide or the News page. slugs = {lang: slug} of the
    same page in every language that has it (for hreflang and the language menu)."""
    u = UI[lang]
    site, langs, names = ctx["site"], ctx["langs"], ctx["names"]
    alts = "\n".join(f"<link rel='alternate' hreflang='{l}' href='{site}/{l}/{slugs[l]}/'/>" for l in langs if l in slugs)
    dl = "en" if "en" in slugs else lang
    alts += f"\n<link rel='alternate' hreflang='x-default' href='{site}/{dl}/{slugs[dl]}/'/>"
    lang_links = "".join(f"<li><a href='/{l}/{slugs[l]}/' hreflang='{l}' lang='{l}'>{names[l]}</a></li>"
                         for l in langs if l in slugs)
    news = ctx.get("news_slugs") or {}
    feed = f"<link rel='alternate' type='application/atom+xml' title='Offlined' href='{site}/feed.xml'/>"
    extra = f" · <a href='/{lang}/{guides.SLUGS[lang]}/'>{html.escape(u['guides'])}</a>"
    if lang in news:
        extra += (f" · <a href='/{lang}/{news[lang]}/'>{u['news']}</a>"
                 f" · <a href='/feed.xml'>RSS</a>")
    press = ctx.get("press_slugs") or {}
    if lang in press:
        extra += f" · <a href='/{lang}/{press[lang]}/'>{html.escape(u.get('press', 'Press'))}</a>"
    eco = ctx.get("eco_slugs") or {}
    if lang in eco:
        extra += f" · <a href='/{lang}/{eco[lang]}/'>{html.escape(u.get('eco', 'Ecosystem'))}</a>"
    rtl = " dir='rtl'" if lang == "ar" else ""
    return f"""<!DOCTYPE html>
<html lang='{lang}'{rtl}>
<head>
<meta charset='utf-8'/>
<meta name='viewport' content='width=device-width, initial-scale=1'/>
<title>{html.escape(title)}</title>
<meta name='description' content='{html.escape(description, quote=True)}'/>
<link rel='canonical' href='{url}'/>
{alts}
{feed}
<meta property='og:type' content='{og_type}'/>
<meta property='og:site_name' content='offlined.org'/>
<meta property='og:url' content='{url}'/>
<meta property='og:title' content='{html.escape(title, quote=True)}'/>
<meta property='og:description' content='{html.escape(description, quote=True)}'/>
<meta property='og:image' content='{site}/img/offlined_og_v4.jpg'/>
<meta property='og:image:width' content='1200'/><meta property='og:image:height' content='630'/>
<meta name='twitter:card' content='summary_large_image'/>
<meta name='theme-color' content='#05070d'/>
<link rel='icon' href='/img/offlined_favicon_01.png'/>
<link rel='stylesheet' href='/fonts/base.css'/>{script_font(lang)}
<style>{CSS}</style>
<script type='application/ld+json'>{json.dumps(ld, ensure_ascii=False)}</script>
<script>try{{localStorage.setItem('offlined_lang','{lang}')}}catch(e){{}}</script>
</head>
<body>
<header class='top'><div class='in'>
  <a class='brand' href='/{lang}/'><img src='/img/offlined_favicon_01.png' alt='' width='28' height='28'/>OFFLINED</a>
  <span class='sp'></span>
  <a class='btn' href='{ctx['download']}'>{u['download']}</a>
  <details class='langs'><summary>{lang.upper()} ▾</summary><ul>{lang_links}</ul></details>
</div></header>
<main>
<nav class='crumbs'><a href='/{lang}/'>Offlined</a> / {f"<a href='{crumb_url}'>{html.escape(crumb)}</a>" if crumb_url else html.escape(crumb)}</nav>
{body}
{more}
</main>
<footer>
  <p><a href='/{lang}/'>{u['back']}</a>{extra} · <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>GitHub</a> · <a href='mailto:offlined_os@proton.me'>offlined_os@proton.me</a></p>
  <p>{u['footer']}</p>
</footer>
</body>
</html>
"""


def footer_links(lang, topics, news_slug=None, press_slug=None, eco_slug=None):
    """Small 'Guides' + 'News · RSS · GitHub' block injected into the main page of each language."""
    items = [(v[lang][0]) for t, v in topics.items() if lang in v]
    st = "max-width:1100px;margin:0 auto;padding:18px 20px 0;text-align:center;font-size:.85rem;color:#7a879f"
    out = ""
    if items:
        links = " · ".join(f"<a href='/{lang}/{m['slug']}/'>{html.escape(m['nav'])}</a>" for m in items)
        out += f"<nav class='ofl-guides' style='{st}'><a href='/{lang}/{guides.SLUGS[lang]}/'><strong>{html.escape(guides.T[lang]['nav'])}</strong></a>: {links}</nav>"
    if news_slug:
        out += (f"<nav class='ofl-news' style='{st};padding-top:6px'><a href='/{lang}/{news_slug}/'>{html.escape(UI[lang]['news'])}</a>"
                f" · <a href='/feed.xml'>RSS</a>"
                + (f" · <a href='/{lang}/{press_slug}/'>{html.escape(UI[lang].get('press', 'Press'))}</a>" if press_slug else "")
                + (f" · <a href='/{lang}/{eco_slug}/'>{html.escape(UI[lang].get('eco', 'Ecosystem'))}</a>" if eco_slug else "")
                + " · <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>GitHub</a></nav>")
    return out


def build_topics(dist, ctx):
    """Writes every topic page. Returns the list of (lang -> url) groups for the sitemap."""
    groups = []
    for topic, versions in ctx["topics"].items():
        group = {}
        for lang, (meta, body) in versions.items():
            out = dist / lang / meta["slug"] / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(render(topic, lang, meta, body, ctx), encoding="utf-8")
            group[lang] = f"{ctx['site']}/{lang}/{meta['slug']}/"
        groups.append(group)
    return groups

# Secciones de la portada → guías que se enlazan al final de cada una (enlaces
# en contexto: ayudan a Google a ver qué páginas importan y llevan lectores).
SECTION_GUIDES = {
    "s-who": ["ninos", "emergencias"],
    "s-modules": ["wikipedia", "mapas", "ia-local", "wikipedia-usb", "wikipedia-tamano"],
    "s-ai": ["ia-local", "alternativas-chatgpt", "ia-cabe"],
    "s-3d": ["wiki-flight", "mapas"],
    "s-edu": ["wikipedia", "comparativa"],
    "s-parental": ["ninos"],
}


def inject_section_links(page, lang, topics):
    """Adds a small 'Guides: …' line before the end of each mapped section."""
    label = UI[lang]["guides"]
    for sec, keys in SECTION_GUIDES.items():
        links = [topics[k][lang][0] for k in keys if k in topics and lang in topics[k]]
        if not links:
            continue
        start = page.find(f"id='{sec}'")
        if start < 0:
            continue
        end = page.find("</section>", start)
        if end < 0:
            continue
        html_links = " · ".join(f"<a href='/{lang}/{m['slug']}/' style='color:#4ade80'>{html.escape(m['nav'])}</a>" for m in links)
        line = (f"<p class='ofl-sec-guides' style='max-width:1100px;margin:22px auto 0;padding:0 20px;text-align:center;"
                f"font-size:.9rem;color:#7a879f'>📖 {html.escape(label)}: {html_links}</p>\n")
        page = page[:end] + line + page[end:]
    return page

