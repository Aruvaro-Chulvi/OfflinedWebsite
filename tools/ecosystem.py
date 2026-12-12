"""
Ecosistema: src/ecosystem/<idioma>.html  ->  dist/<idioma>/<slug>/index.html

Mismo formato que las guías y el kit de prensa (cabecera --- slug/title/description/nav ---).
La página explica la app y los repositorios abiertos que le dan contenido (OfflinedAddons,
OfflinedLandmarks3D, OfflinedTours, OfflinedSea3DModels, OfflinedSeafloor, OfflinedSeaCharts,
OfflinedWikiClassroom, OfflinedWikiTrees), con su licencia y cómo colaborar.
Las URL de es (/es/ecosistema/) y en (/en/ecosystem/) están enlazadas desde los README de
los otros repositorios: no cambiar esos dos slugs.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "ecosystem"

CSS_EXTRA = """
.repos{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px;margin:18px 0}
.repo{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.repo h3{margin:0 0 .3em;font-size:1.1rem}.repo h3 a{color:var(--ink);text-decoration:none}.repo h3 a:hover{text-decoration:underline}
.repo p{margin:.2em 0 .6em;font-size:.95rem}.repo dl{margin:0;font-size:.9rem;display:grid;grid-template-columns:auto 1fr;gap:4px 10px}
.repo dt{color:var(--muted)}.repo dd{margin:0;color:var(--text)}
.repo.off{opacity:.75}
"""


def load(langs, parse):
    pages = {}
    for l in langs:
        f = SRC / f"{l}.html"
        if f.exists():
            pages[l] = parse(f)
    return pages


def build_ecosystem(dist, ctx, topics_mod):
    pages = load(ctx["langs"], topics_mod.parse)
    if not pages:
        return {}
    site, group = ctx["site"], {}
    slugs = {l: m["slug"] for l, (m, b) in pages.items()}
    if CSS_EXTRA.strip() not in topics_mod.CSS:
        topics_mod.CSS += CSS_EXTRA
    for lang, (meta, body) in pages.items():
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
    return group
