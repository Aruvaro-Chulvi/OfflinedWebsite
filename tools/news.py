"""
Novedades de Offlined: version.json, feed.xml (RSS/Atom) y la página Novedades en cada idioma.

Todo sale de las releases públicas de GitHub (Aruvaro-Chulvi/OFFLINED). En cada build
se descargan de la API de GitHub y se guardan en src/releases.json; si no hay
conexión, se usa esa copia. Así, al publicar una versión nueva en GitHub y volver a
generar la web, se actualizan solos:
    /version.json     lo que consulta la app («Buscar versión nueva»)
    /feed.xml         el RSS para lectores de noticias
    /<idioma>/<novedades>/  el historial de versiones, con las notas de cada una
"""
import html
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path

import version as version_mod

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "src" / "releases.json"
REPO = "Aruvaro-Chulvi/OFFLINED"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=50"

SLUG = {"es": "novedades", "en": "news", "fr": "nouveautes", "pt": "novidades", "de": "neuigkeiten",
        "it": "novita", "zh": "news", "hi": "news", "ar": "news", "ru": "news"}

T = {
    "es": {"nav": "Novedades", "title": "Novedades de Offlined: versiones y cambios",
           "desc": "Historial de versiones de Offlined, con las notas de cada una, y cómo enterarte de las nuevas sin redes sociales ni listas de correo: RSS, GitHub o la propia app.",
           "h1": "Novedades de Offlined", "lead": "Todas las versiones de Offlined, de la más reciente a la más antigua, con sus notas.",
           "how": "Cómo enterarte de las versiones nuevas", "how_note": "Sin redes sociales ni listas de correo: elige la que prefieras.",
           "rss_t": "RSS", "rss_d": "Añade <code>https://www.offlined.org/feed.xml</code> a tu lector de noticias (Feedly, Thunderbird, Inoreader…) y te llegará cada versión nueva.",
           "gh_t": "GitHub", "gh_d": "Si tienes cuenta de GitHub, entra en <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>el repositorio de Offlined</a> y pulsa <strong>Watch → Custom → Releases → Apply</strong>. GitHub te enviará un correo con cada versión nueva.",
           "app_t": "En la propia app", "app_d": "Desde la v5, en <strong>Ayuda → Buscar versión nueva</strong>. También puedes dejar que lo compruebe una vez por semana. Viene desactivado y no envía nada: solo lee un archivo de esta web.",
           "latest": "Última versión", "published": "Publicada el", "notes_en": "Las notas de cada versión están en inglés.",
           "gh_link": "Ver en GitHub y descargar", "older": "Versiones anteriores"},
    "en": {"nav": "News", "title": "Offlined news: releases and changes",
           "desc": "Offlined's release history with the notes for each version, and how to hear about new ones without social media or mailing lists: RSS, GitHub or the app itself.",
           "h1": "Offlined news", "lead": "Every Offlined release, newest first, with its notes.",
           "how": "How to hear about new releases", "how_note": "No social media and no mailing lists: pick whichever you like.",
           "rss_t": "RSS", "rss_d": "Add <code>https://www.offlined.org/feed.xml</code> to your feed reader (Feedly, Thunderbird, Inoreader…) and every new release will reach you.",
           "gh_t": "GitHub", "gh_d": "If you have a GitHub account, open <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>the Offlined repository</a> and click <strong>Watch → Custom → Releases → Apply</strong>. GitHub will email you about every new release.",
           "app_t": "In the app itself", "app_d": "From v5, in <strong>Help → Check for a new version</strong>. You can also let it check once a week. It's off by default and sends nothing: it only reads a file from this website.",
           "latest": "Latest release", "published": "Released on", "notes_en": "",
           "gh_link": "See it on GitHub and download", "older": "Earlier releases"},
    "fr": {"nav": "Nouveautés", "title": "Nouveautés d'Offlined : versions et changements",
           "desc": "L'historique des versions d'Offlined avec leurs notes, et comment être averti des nouvelles sans réseaux sociaux ni liste de diffusion : RSS, GitHub ou l'application elle-même.",
           "h1": "Nouveautés d'Offlined", "lead": "Toutes les versions d'Offlined, de la plus récente à la plus ancienne, avec leurs notes.",
           "how": "Comment être averti des nouvelles versions", "how_note": "Sans réseaux sociaux ni liste de diffusion : choisis ce que tu préfères.",
           "rss_t": "RSS", "rss_d": "Ajoute <code>https://www.offlined.org/feed.xml</code> à ton lecteur de flux (Feedly, Thunderbird, Inoreader…) et chaque nouvelle version t'arrivera.",
           "gh_t": "GitHub", "gh_d": "Si tu as un compte GitHub, ouvre <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>le dépôt d'Offlined</a> et clique sur <strong>Watch → Custom → Releases → Apply</strong>. GitHub t'enverra un e-mail à chaque nouvelle version.",
           "app_t": "Dans l'application", "app_d": "À partir de la v5, dans <strong>Aide → Rechercher une nouvelle version</strong>. Tu peux aussi la laisser vérifier une fois par semaine. C'est désactivé par défaut et rien n'est envoyé : elle lit seulement un fichier de ce site.",
           "latest": "Dernière version", "published": "Publiée le", "notes_en": "Les notes de chaque version sont en anglais.",
           "gh_link": "Voir sur GitHub et télécharger", "older": "Versions précédentes"},
    "pt": {"nav": "Novidades", "title": "Novidades do Offlined: versões e alterações",
           "desc": "O histórico de versões do Offlined com as notas de cada uma, e como saber das novas sem redes sociais nem listas de correio: RSS, GitHub ou a própria app.",
           "h1": "Novidades do Offlined", "lead": "Todas as versões do Offlined, da mais recente para a mais antiga, com as suas notas.",
           "how": "Como saber das versões novas", "how_note": "Sem redes sociais nem listas de correio: escolhe a que preferires.",
           "rss_t": "RSS", "rss_d": "Adiciona <code>https://www.offlined.org/feed.xml</code> ao teu leitor de notícias (Feedly, Thunderbird, Inoreader…) e cada versão nova chega-te sozinha.",
           "gh_t": "GitHub", "gh_d": "Se tens conta no GitHub, abre <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>o repositório do Offlined</a> e carrega em <strong>Watch → Custom → Releases → Apply</strong>. O GitHub envia-te um e-mail com cada versão nova.",
           "app_t": "Na própria app", "app_d": "A partir da v5, em <strong>Ajuda → Procurar versão nova</strong>. Também podes deixá-la verificar uma vez por semana. Vem desativado e não envia nada: só lê um ficheiro deste site.",
           "latest": "Última versão", "published": "Publicada a", "notes_en": "As notas de cada versão estão em inglês.",
           "gh_link": "Ver no GitHub e descarregar", "older": "Versões anteriores"},
    "de": {"nav": "Neuigkeiten", "title": "Offlined-Neuigkeiten: Versionen und Änderungen",
           "desc": "Der Versionsverlauf von Offlined mit den Notizen zu jeder Version – und wie du ohne soziale Netzwerke oder Newsletter von neuen erfährst: RSS, GitHub oder die App selbst.",
           "h1": "Neuigkeiten von Offlined", "lead": "Alle Versionen von Offlined, die neueste zuerst, mit ihren Versionshinweisen.",
           "how": "So erfährst du von neuen Versionen", "how_note": "Ohne soziale Netzwerke und ohne Newsletter: such dir aus, was dir lieber ist.",
           "rss_t": "RSS", "rss_d": "Füge <code>https://www.offlined.org/feed.xml</code> zu deinem Feedreader hinzu (Feedly, Thunderbird, Inoreader …), dann kommt jede neue Version automatisch bei dir an.",
           "gh_t": "GitHub", "gh_d": "Wenn du ein GitHub-Konto hast, öffne <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>das Offlined-Repository</a> und klicke auf <strong>Watch → Custom → Releases → Apply</strong>. GitHub schickt dir bei jeder neuen Version eine E-Mail.",
           "app_t": "In der App selbst", "app_d": "Ab v5 unter <strong>Hilfe → Nach neuer Version suchen</strong>. Du kannst sie auch einmal pro Woche prüfen lassen. Das ist standardmäßig aus und sendet nichts: Die App liest nur eine Datei von dieser Website.",
           "latest": "Neueste Version", "published": "Veröffentlicht am", "notes_en": "Die Versionshinweise sind auf Englisch.",
           "gh_link": "Auf GitHub ansehen und herunterladen", "older": "Frühere Versionen"},
    "it": {"nav": "Novità", "title": "Novità di Offlined: versioni e modifiche",
           "desc": "La cronologia delle versioni di Offlined con le note di ognuna, e come sapere delle nuove senza social né mailing list: RSS, GitHub o l'app stessa.",
           "h1": "Novità di Offlined", "lead": "Tutte le versioni di Offlined, dalla più recente alla più vecchia, con le loro note.",
           "how": "Come sapere delle nuove versioni", "how_note": "Senza social né mailing list: scegli quella che preferisci.",
           "rss_t": "RSS", "rss_d": "Aggiungi <code>https://www.offlined.org/feed.xml</code> al tuo lettore di feed (Feedly, Thunderbird, Inoreader…) e ogni nuova versione ti arriverà da sola.",
           "gh_t": "GitHub", "gh_d": "Se hai un account GitHub, apri <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>il repository di Offlined</a> e clicca su <strong>Watch → Custom → Releases → Apply</strong>. GitHub ti manderà un'e-mail a ogni nuova versione.",
           "app_t": "Nell'app stessa", "app_d": "Dalla v5, in <strong>Aiuto → Cerca una nuova versione</strong>. Puoi anche lasciarle controllare una volta alla settimana. È disattivato di serie e non invia nulla: legge solo un file di questo sito.",
           "latest": "Ultima versione", "published": "Pubblicata il", "notes_en": "Le note di ogni versione sono in inglese.",
           "gh_link": "Vedi su GitHub e scarica", "older": "Versioni precedenti"},
    "zh": {"nav": "更新动态", "title": "Offlined 更新动态：版本与改动",
           "desc": "Offlined 的版本历史及每个版本的说明，以及不用社交网络或邮件列表也能得知新版本的方法：RSS、GitHub 或应用本身。",
           "h1": "Offlined 更新动态", "lead": "Offlined 的所有版本，从新到旧，附带各自的说明。",
           "how": "如何得知新版本", "how_note": "不用社交网络，也没有邮件列表：选你喜欢的方式。",
           "rss_t": "RSS", "rss_d": "把 <code>https://www.offlined.org/feed.xml</code> 添加到你的 RSS 阅读器（Feedly、Thunderbird、Inoreader 等），每个新版本都会自动推送给你。",
           "gh_t": "GitHub", "gh_d": "如果你有 GitHub 账号，打开 <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>Offlined 的仓库</a>，点击 <strong>Watch → Custom → Releases → Apply</strong>。每有新版本，GitHub 都会给你发邮件。",
           "app_t": "在应用内", "app_d": "从 v5 起，在 <strong>帮助 → 检查新版本</strong> 中查看。你也可以让它每周检查一次。此功能默认关闭，且不会发送任何信息：它只读取本网站上的一个文件。",
           "latest": "最新版本", "published": "发布于", "notes_en": "各版本的说明为英文。",
           "gh_link": "在 GitHub 上查看并下载", "older": "早期版本"},
    "hi": {"nav": "नया क्या है", "title": "Offlined में नया क्या है: संस्करण और बदलाव",
           "desc": "Offlined के सभी संस्करणों का इतिहास और हर एक के नोट्स, साथ ही सोशल मीडिया या मेलिंग लिस्ट के बिना नए संस्करणों की जानकारी पाने के तरीके: RSS, GitHub या ऐप खुद।",
           "h1": "Offlined में नया क्या है", "lead": "Offlined के सभी संस्करण, सबसे नए से सबसे पुराने तक, उनके नोट्स के साथ।",
           "how": "नए संस्करणों के बारे में कैसे जानें", "how_note": "न सोशल मीडिया, न मेलिंग लिस्ट: जो तरीका आपको पसंद हो, चुनें।",
           "rss_t": "RSS", "rss_d": "<code>https://www.offlined.org/feed.xml</code> को अपने फ़ीड रीडर (Feedly, Thunderbird, Inoreader…) में जोड़ें, हर नया संस्करण अपने आप आप तक पहुँचेगा।",
           "gh_t": "GitHub", "gh_d": "अगर आपका GitHub खाता है, तो <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>Offlined की रिपॉज़िटरी</a> खोलें और <strong>Watch → Custom → Releases → Apply</strong> पर क्लिक करें। हर नए संस्करण पर GitHub आपको ईमेल भेजेगा।",
           "app_t": "ऐप के अंदर", "app_d": "v5 से, <strong>मदद → नया संस्करण खोजें</strong> में। आप इसे हफ़्ते में एक बार अपने आप जाँचने भी दे सकते हैं। यह शुरू में बंद रहता है और कुछ नहीं भेजता: यह बस इस वेबसाइट की एक फ़ाइल पढ़ता है।",
           "latest": "नवीनतम संस्करण", "published": "प्रकाशित", "notes_en": "हर संस्करण के नोट्स अंग्रेज़ी में हैं।",
           "gh_link": "GitHub पर देखें और डाउनलोड करें", "older": "पिछले संस्करण"},
    "ar": {"nav": "المستجدات", "title": "مستجدات Offlined: الإصدارات والتغييرات",
           "desc": "سجل إصدارات Offlined مع ملاحظات كل إصدار، وكيف تعرف بالإصدارات الجديدة دون شبكات اجتماعية أو قوائم بريدية: RSS أو GitHub أو التطبيق نفسه.",
           "h1": "مستجدات Offlined", "lead": "جميع إصدارات Offlined، من الأحدث إلى الأقدم، مع ملاحظاتها.",
           "how": "كيف تعرف بالإصدارات الجديدة", "how_note": "دون شبكات اجتماعية ولا قوائم بريدية: اختر ما يناسبك.",
           "rss_t": "RSS", "rss_d": "أضف <code>https://www.offlined.org/feed.xml</code> إلى قارئ الأخبار لديك (Feedly أو Thunderbird أو Inoreader…) وسيصلك كل إصدار جديد تلقائيًا.",
           "gh_t": "GitHub", "gh_d": "إذا كان لديك حساب على GitHub، فافتح <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>مستودع Offlined</a> واضغط على <strong>Watch → Custom → Releases → Apply</strong>. سيرسل لك GitHub رسالة بريد إلكتروني مع كل إصدار جديد.",
           "app_t": "داخل التطبيق", "app_d": "بدءًا من الإصدار v5، من <strong>مساعدة ← البحث عن إصدار جديد</strong>. ويمكنك أيضًا أن تتركه يتحقق مرة في الأسبوع. الميزة معطّلة افتراضيًا ولا ترسل شيئًا: فهي تقرأ ملفًا واحدًا من هذا الموقع فقط.",
           "latest": "أحدث إصدار", "published": "صدر في", "notes_en": "ملاحظات كل إصدار باللغة الإنجليزية.",
           "gh_link": "عرض على GitHub والتنزيل", "older": "الإصدارات السابقة"},
    "ru": {"nav": "Новости", "title": "Новости Offlined: версии и изменения",
           "desc": "История версий Offlined с описанием каждой и способы узнавать о новых без соцсетей и рассылок: RSS, GitHub или само приложение.",
           "h1": "Новости Offlined", "lead": "Все версии Offlined, от новых к старым, с описанием изменений.",
           "how": "Как узнавать о новых версиях", "how_note": "Без соцсетей и без рассылок: выберите удобный способ.",
           "rss_t": "RSS", "rss_d": "Добавьте <code>https://www.offlined.org/feed.xml</code> в свою RSS-читалку (Feedly, Thunderbird, Inoreader…), и каждая новая версия будет приходить к вам сама.",
           "gh_t": "GitHub", "gh_d": "Если у вас есть аккаунт GitHub, откройте <a href='https://github.com/Aruvaro-Chulvi/OFFLINED'>репозиторий Offlined</a> и нажмите <strong>Watch → Custom → Releases → Apply</strong>. GitHub будет присылать вам письмо о каждой новой версии.",
           "app_t": "В самом приложении", "app_d": "Начиная с v5 — в меню <strong>Помощь → Проверить новую версию</strong>. Можно также разрешить проверку раз в неделю. По умолчанию это выключено и ничего не отправляет: приложение лишь читает один файл с этого сайта.",
           "latest": "Последняя версия", "published": "Выпущена", "notes_en": "Описания версий — на английском языке.",
           "gh_link": "Открыть на GitHub и скачать", "older": "Предыдущие версии"},
}


def _ver(tag):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag or "")
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def fetch_releases():
    """Releases from GitHub (cached in src/releases.json). Newest first."""
    data = version_mod.simulated()
    if data is not None:
        return sorted(data, key=lambda r: _ver(r["tag"]), reverse=True)
    try:
        req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json", "User-Agent": "offlined-web-build"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = json.loads(r.read().decode("utf-8"))
        data = []
        for rel in raw:
            if rel.get("draft") or rel.get("prerelease"):
                continue
            zip_asset = next((a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".zip")), None)
            data.append({"tag": rel["tag_name"], "name": rel.get("name") or rel["tag_name"],
                         "date": (rel.get("published_at") or "")[:10], "published_at": rel.get("published_at"),
                         "url": rel["html_url"], "body": rel.get("body") or "",
                         "zip": zip_asset["browser_download_url"] if zip_asset else None,
                         "size": zip_asset.get("size") if zip_asset else None,
                         "sha256": (zip_asset.get("digest") or "").replace("sha256:", "") if zip_asset else None})
        CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {len(data)} releases leídas de GitHub")
    except Exception as e:
        if CACHE.exists():
            data = json.loads(CACHE.read_text(encoding="utf-8"))
            print(f"  sin conexión con GitHub ({e}); uso la copia de {len(data)} releases")
        else:
            print(f"  AVISO: no hay releases ({e}); se omiten Novedades, RSS y version.json")
            return []
    data.sort(key=lambda r: _ver(r["tag"]), reverse=True)
    return data


# ---------------------------------------------------------------- tiny Markdown
def _inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r"", t)                       # images: skip
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"<a href='\2'>\1</a>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    return t


def md_to_html(md, shift=1):
    """Enough Markdown for GitHub release notes: headings, lists, quotes, rules, paragraphs."""
    out, para, lists = [], [], []
    def flush_para():
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para.clear()
    def close_lists(to=0):
        while len(lists) > to:
            out.append(f"</{lists.pop()}>")
    for line in md.replace("\r\n", "\n").split("\n"):
        s = line.rstrip()
        if not s.strip():
            flush_para(); close_lists(); continue
        m = re.match(r"^(#{1,6})\s+(.*)", s)
        if m:
            flush_para(); close_lists()
            lvl = min(6, len(m.group(1)) + shift)
            out.append(f"<h{lvl}>{_inline(m.group(2))}</h{lvl}>"); continue
        if re.match(r"^\s*(-{3,}|\*{3,})\s*$", s):
            flush_para(); close_lists(); continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", s)
        if m:
            flush_para()
            depth = len(m.group(1).replace("\t", "  ")) // 2 + 1
            kind = "ol" if m.group(2)[0].isdigit() else "ul"
            while len(lists) < depth:
                out.append(f"<{kind}>"); lists.append(kind)
            close_lists(depth)
            out.append(f"<li>{_inline(m.group(3))}</li>"); continue
        m = re.match(r"^>\s?(.*)", s)
        if m:
            flush_para(); close_lists()
            out.append(f"<blockquote>{_inline(m.group(1))}</blockquote>"); continue
        if lists:
            out[-1] = out[-1][:-5] + " " + _inline(s.strip()) + "</li>"; continue
        para.append(s.strip())
    flush_para(); close_lists()
    return "\n".join(out)


def summary(md):
    for block in md.replace("\r\n", "\n").split("\n\n"):
        b = block.strip()
        if b and not b.startswith("#") and not b.startswith(">"):
            return re.sub(r"[*`]|\[([^\]]+)\]\([^)]+\)", lambda m: m.group(1) or "", b)
    return ""


def _date(iso, lang):
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
    except ValueError:
        return iso
    months = {"es": "ene feb mar abr may jun jul ago sep oct nov dic", "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec",
              "fr": "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.", "pt": "jan fev mar abr mai jun jul ago set out nov dez",
              "de": "Jan. Feb. März Apr. Mai Juni Juli Aug. Sept. Okt. Nov. Dez.", "it": "gen feb mar apr mag giu lug ago set ott nov dic",
              "ru": "янв. февр. марта апр. мая июня июля авг. сент. окт. нояб. дек."}
    if lang in ("zh",):
        return f"{d.year}年{d.month}月{d.day}日"
    if lang in months:
        m = months[lang].split()[d.month - 1]
        return f"{m} {d.day}, {d.year}" if lang == "en" else f"{d.day} {m} {d.year}"
    return iso


# ---------------------------------------------------------------- outputs
def write_version_json(dist, releases, site):
    if not releases:
        return
    r = releases[0]
    data = {"version": ".".join(str(x) for x in _ver(r["tag"])), "tag": r["tag"], "date": r["date"],
            "release_url": r["url"], "download_url": r["zip"], "sha256": r["sha256"],
            "news": {l: f"{site}/{l}/{s}/" for l, s in SLUG.items()}}
    (dist / "version.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def write_feed(dist, releases, site):
    if not releases:
        return
    entries = []
    for r in releases[:20]:
        body = md_to_html(r["body"], shift=1)
        entries.append(f"""  <entry>
    <title>{html.escape(r['name'])}</title>
    <link rel="alternate" href="{html.escape(r['url'])}"/>
    <id>{html.escape(r['url'])}</id>
    <updated>{r['published_at']}</updated>
    <summary>{html.escape(summary(r['body'])[:600])}</summary>
    <content type="html">{html.escape(body)}</content>
  </entry>""")
    feed = f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en">
  <title>Offlined releases</title>
  <subtitle>New versions of Offlined: Wikipedia, maps and AI without internet.</subtitle>
  <link rel="self" href="{site}/feed.xml"/>
  <link rel="alternate" href="{site}/en/{SLUG['en']}/"/>
  <id>{site}/feed.xml</id>
  <updated>{releases[0]['published_at']}</updated>
  <author><name>Offlined</name><uri>{site}/</uri></author>
  <icon>{site}/img/offlined_favicon_01.png</icon>
{chr(10).join(entries)}
</feed>
"""
    (dist / "feed.xml").write_text(feed, encoding="utf-8")


def build_news(dist, releases, ctx, topics_mod):
    """Writes /<lang>/<slug>/ in every language. Returns the hreflang group for the sitemap."""
    if not releases:
        return {}
    site, group = ctx["site"], {}
    for lang in ctx["langs"]:
        t = T[lang]
        url = f"{site}/{lang}/{SLUG[lang]}/"
        latest, older = releases[0], releases[1:]
        def block(r, open_=False):
            head = (f"<h2 id='{html.escape(r['tag'])}'>{html.escape(r['name'])}</h2>"
                    f"<p class='note'>{t['published']} {_date(r['date'], lang)} · <a href='{html.escape(r['url'])}'>{t['gh_link']}</a></p>")
            body_md = re.sub(r"^\s*#\s+[^\n]*\n", "", r["body"], count=1)   # the notes repeat the title
            notes = f"<div class='notes' lang='en' dir='ltr'>{md_to_html(body_md, shift=2)}</div>"
            if open_:
                return head + notes
            return (f"<details class='rel'><summary><strong>{html.escape(r['name'])}</strong> · {_date(r['date'], lang)}</summary>"
                    f"<p class='note'><a href='{html.escape(r['url'])}'>{t['gh_link']}</a></p>{notes}</details>")
        how = (f"<section class='box'><h2 style='margin-top:0'>{t['how']}</h2><p class='note'>{t['how_note']}</p>"
               f"<h3>📡 {t['rss_t']}</h3><p>{t['rss_d']}</p>"
               f"<h3>🐙 {t['gh_t']}</h3><p>{t['gh_d']}</p>"
               f"<h3>💻 {t['app_t']}</h3><p>{t['app_d']}</p></section>")
        body = (f"<h1>{t['h1']}</h1><p class='lead'>{t['lead']}</p>{how}"
                + (f"<p class='note'>{t['notes_en']}</p>" if t["notes_en"] else "")
                + f"<p class='note' style='text-transform:uppercase;letter-spacing:.06em'>{t['latest']}</p>"
                + block(latest, True)
                + (f"<h2>{t['older']}</h2>" + "".join(block(r) for r in older) if older else ""))
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "name": t["h1"], "description": t["desc"], "inLanguage": lang, "url": url,
             "about": {"@id": f"{site}/#app"}, "dateModified": latest["date"]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Offlined", "item": f"{site}/{lang}/"},
                {"@type": "ListItem", "position": 2, "name": t["nav"], "item": url}]},
        ]}
        page = topics_mod.page_shell(lang, t["title"], t["desc"], url, SLUG, body, ld, ctx, crumb=t["nav"], og_type="website")
        out = dist / lang / SLUG[lang] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
        group[lang] = url
    return group
