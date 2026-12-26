"""
Página «Guías»: reúne todas las guías de src/pages por grupos  ->  dist/<idioma>/<slug>/index.html

El título y el texto de cada tarjeta salen de la cabecera de la guía (nav y description), así
que solo hay que apuntar cada tema nuevo en GROUPS. Si falta alguno, la generación se para y lo dice.
"""
import html

GROUPS = [
    ("privacy", ["google-datos", "navegador-datos", "rastreo-webs", "ia-conversaciones", "datos-dinero", "cuentas-antiguas"]),
    ("family", ["fotos-hijos", "desconexion", "ninos"]),
    ("ai", ["ia-local", "ia-cabe", "alternativas-chatgpt"]),
    ("wiki", ["wikipedia", "wikipedia-usb", "wikipedia-tamano", "comparativa"]),
    ("maps", ["mapas", "wiki-flight", "emergencias"]),
]

T = {
    "es": {"slug": "guias", "title": "Guías de privacidad, familia y vida sin internet · Offlined", "nav": "Todas las guías", "h1": "Guías",
           "desc": "Todas las guías de Offlined: privacidad en internet, familia y pantallas, inteligencia artificial en tu PC, Wikipedia sin conexión y mapas. Gratis y sin cookies.",
           "lead": "Guías gratuitas y sencillas para cuidar tus datos y hacer más cosas sin internet. Sin cookies, sin anuncios y sin registro.",
           "privacy": "Tu privacidad en internet", "family": "Familia y pantallas", "ai": "Inteligencia artificial en tu PC", "wiki": "Wikipedia sin conexión", "maps": "Mapas y emergencias"},
    "en": {"slug": "guides", "title": "Guides to privacy, family and life offline · Offlined", "nav": "All guides", "h1": "Guides",
           "desc": "All the Offlined guides: online privacy, family and screens, artificial intelligence on your PC, offline Wikipedia and maps. Free and without cookies.",
           "lead": "Free, simple guides to look after your data and do more without the internet. No cookies, no ads and no sign-up.",
           "privacy": "Your privacy online", "family": "Family and screens", "ai": "Artificial intelligence on your PC", "wiki": "Offline Wikipedia", "maps": "Maps and emergencies"},
    "fr": {"slug": "guides", "title": "Guides : vie privée, famille et vie sans internet · Offlined", "nav": "Tous les guides", "h1": "Guides",
           "desc": "Tous les guides d'Offlined : vie privée en ligne, famille et écrans, intelligence artificielle sur ton PC, Wikipédia hors ligne et cartes. Gratuits et sans cookies.",
           "lead": "Des guides gratuits et simples pour protéger tes données et faire plus de choses sans internet. Sans cookies, sans publicité et sans inscription.",
           "privacy": "Ta vie privée en ligne", "family": "Famille et écrans", "ai": "L'intelligence artificielle sur ton PC", "wiki": "Wikipédia hors ligne", "maps": "Cartes et urgences"},
    "pt": {"slug": "guias", "title": "Guias de privacidade, família e vida sem internet · Offlined", "nav": "Todos os guias", "h1": "Guias",
           "desc": "Todos os guias do Offlined: privacidade na internet, família e ecrãs, inteligência artificial no teu PC, Wikipédia sem ligação e mapas. Gratuitos e sem cookies.",
           "lead": "Guias gratuitos e simples para cuidares dos teus dados e fazeres mais coisas sem internet. Sem cookies, sem anúncios e sem registo.",
           "privacy": "A tua privacidade na internet", "family": "Família e ecrãs", "ai": "Inteligência artificial no teu PC", "wiki": "Wikipédia sem ligação", "maps": "Mapas e emergências"},
    "de": {"slug": "anleitungen", "title": "Anleitungen: Privatsphäre, Familie und offline leben · Offlined", "nav": "Alle Anleitungen", "h1": "Anleitungen",
           "desc": "Alle Anleitungen von Offlined: Privatsphäre im Internet, Familie und Bildschirme, künstliche Intelligenz auf deinem PC, Wikipedia offline und Karten. Kostenlos.",
           "lead": "Kostenlose, einfache Anleitungen, um deine Daten zu schützen und mehr ohne Internet zu machen. Ohne Cookies, ohne Werbung und ohne Anmeldung.",
           "privacy": "Deine Privatsphäre im Internet", "family": "Familie und Bildschirme", "ai": "Künstliche Intelligenz auf deinem PC", "wiki": "Wikipedia offline", "maps": "Karten und Notfälle"},
    "it": {"slug": "guide", "title": "Guide su privacy, famiglia e vita senza internet · Offlined", "nav": "Tutte le guide", "h1": "Guide",
           "desc": "Tutte le guide di Offlined: privacy su internet, famiglia e schermi, intelligenza artificiale sul tuo PC, Wikipedia offline e mappe. Gratis e senza cookie.",
           "lead": "Guide gratuite e semplici per proteggere i tuoi dati e fare più cose senza internet. Senza cookie, senza pubblicità e senza registrazione.",
           "privacy": "La tua privacy su internet", "family": "Famiglia e schermi", "ai": "Intelligenza artificiale sul tuo PC", "wiki": "Wikipedia offline", "maps": "Mappe ed emergenze"},
    "zh": {"slug": "guides", "title": "指南：隐私、家庭与离线生活 · Offlined", "nav": "全部指南", "h1": "指南",
           "desc": "Offlined 的全部指南：网络隐私、家庭与屏幕、在电脑上使用人工智能、离线维基百科和地图。免费，不使用 Cookie。",
           "lead": "免费又简单的指南，帮你保护自己的数据，不联网也能做更多事。没有 Cookie，没有广告，无需注册。",
           "privacy": "你的网络隐私", "family": "家庭与屏幕", "ai": "电脑上的人工智能", "wiki": "离线维基百科", "maps": "地图与应急"},
    "hi": {"slug": "guides", "title": "गाइड: प्राइवेसी, परिवार और बिना इंटरनेट का जीवन · Offlined", "nav": "सभी गाइड", "h1": "गाइड",
           "desc": "Offlined की सभी गाइड: इंटरनेट पर प्राइवेसी, परिवार और स्क्रीन, आपके PC पर आर्टिफ़िशियल इंटेलिजेंस, ऑफ़लाइन विकिपीडिया और नक्शे। मुफ़्त और बिना कुकीज़ के।",
           "lead": "अपने डेटा का ध्यान रखने और बिना इंटरनेट के ज़्यादा काम करने के लिए मुफ़्त और आसान गाइड। न कुकीज़, न विज्ञापन, न रजिस्ट्रेशन।",
           "privacy": "इंटरनेट पर आपकी प्राइवेसी", "family": "परिवार और स्क्रीन", "ai": "आपके PC पर आर्टिफ़िशियल इंटेलिजेंस", "wiki": "ऑफ़लाइन विकिपीडिया", "maps": "नक्शे और आपात स्थिति"},
    "ar": {"slug": "guides", "title": "أدلة الخصوصية والأسرة والحياة دون إنترنت · Offlined", "nav": "كل الأدلة", "h1": "الأدلة",
           "desc": "كل أدلة Offlined: الخصوصية على الإنترنت، والأسرة والشاشات، والذكاء الاصطناعي على حاسوبك، وويكيبيديا دون اتصال، والخرائط. مجانية ودون ملفات تعريف الارتباط.",
           "lead": "أدلة مجانية وبسيطة لحماية بياناتك وإنجاز المزيد دون إنترنت. دون ملفات تعريف الارتباط ودون إعلانات ودون تسجيل.",
           "privacy": "خصوصيتك على الإنترنت", "family": "الأسرة والشاشات", "ai": "الذكاء الاصطناعي على حاسوبك", "wiki": "ويكيبيديا دون اتصال", "maps": "الخرائط وحالات الطوارئ"},
    "ru": {"slug": "guides", "title": "Руководства: приватность, семья и жизнь без интернета · Offlined", "nav": "Все руководства", "h1": "Руководства",
           "desc": "Все руководства Offlined: приватность в интернете, семья и экраны, искусственный интеллект на вашем ПК, Википедия без интернета и карты. Бесплатно и без cookie.",
           "lead": "Бесплатные и простые руководства о том, как беречь свои данные и делать больше без интернета. Без cookie, рекламы и регистрации.",
           "privacy": "Ваша приватность в интернете", "family": "Семья и экраны", "ai": "Искусственный интеллект на вашем ПК", "wiki": "Википедия без интернета", "maps": "Карты и чрезвычайные ситуации"},
}
SLUGS = {l: t["slug"] for l, t in T.items()}

CSS_EXTRA = """
.gd{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.gd a{display:block;background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:15px 17px;text-decoration:none;color:var(--text);font-size:.92rem;line-height:1.55}
.gd a:hover,.gd a:focus-visible{border-color:var(--accent)}.gd strong{display:block;color:var(--ink);font:600 1.08rem/1.35 var(--font-head);margin-bottom:5px}
@media (max-width:620px){.gd{grid-template-columns:1fr}}
"""


def check(topics):
    placed = [t for _, ts in GROUPS for t in ts]
    missing, ghosts = sorted(set(topics) - set(placed)), sorted(set(placed) - set(topics))
    if missing or ghosts or len(placed) != len(set(placed)):
        raise SystemExit(f"ERROR: GROUPS de tools/guides.py no cuadra. Sin grupo: {missing} · no existen: {ghosts}")


def build_guides(dist, ctx, topics_mod):
    topics, site, group = ctx["topics"], ctx["site"], {}
    check(topics)
    topics_mod.CSS += CSS_EXTRA
    e = html.escape
    for lang in ctx["langs"]:
        t, url, items = T[lang], f"{site}/{lang}/{SLUGS[lang]}/", []
        body = f"<h1>{e(t['h1'])}</h1>\n<p class='lead'>{e(t['lead'])}</p>\n"
        for key, names in GROUPS:
            metas = [topics[n][lang][0] for n in names if lang in topics[n]]
            items += metas
            body += (f"<h2 id='{key}'>{e(t[key])}</h2>\n<div class='gd'>\n"
                     + "\n".join(f"<a href='/{lang}/{m['slug']}/'><strong>{e(m['nav'])}</strong>{e(m['description'])}</a>" for m in metas)
                     + "\n</div>\n")
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "name": t["title"], "description": t["desc"], "inLanguage": lang, "url": url,
             "publisher": {"@id": f"{site}/#org"},
             "mainEntity": {"@type": "ItemList", "itemListElement": [
                 {"@type": "ListItem", "position": i, "name": m["nav"], "url": f"{site}/{lang}/{m['slug']}/"}
                 for i, m in enumerate(items, 1)]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Offlined", "item": f"{site}/{lang}/"},
                {"@type": "ListItem", "position": 2, "name": t["h1"], "item": url}]}]}
        page = topics_mod.page_shell(lang, t["title"], t["desc"], url, SLUGS, body, ld, ctx, crumb=t["h1"], og_type="website")
        out = dist / lang / SLUGS[lang] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
        group[lang] = url
    return group
