"""
Herramientas web: páginas útiles por sí mismas que viven como guías (src/pages/<tema>/<idioma>.html)
y llevan un marcador que este módulo sustituye por la herramienta:

  {{ai_fit}}    «¿Qué modelo de IA cabe en mi PC?»: eliges RAM y gráfica y te dice qué modelos
                del catálogo de Offlined van bien. La tabla de requisitos sale ya en el HTML
                (buscadores); el veredicto lo calcula el navegador.
  {{wiki_all}}  «¿Cuánto ocupa Wikipedia?»: tabla de todas las Wikipedias del catálogo de Kiwix
                (completa, sin imágenes y mini), con buscador y orden por columnas.

  {{browser_info}}  «Qué revela tu navegador»: el navegador se mira a sí mismo y enseña lo que
                contaría a cualquier web. Todo local: no hace ninguna petición. Textos en
                src/data/browser_info.json.

Datos:
  MODELS        copia del catálogo _EXTRA_MODELS de la app (backend/main.py del repositorio
                SurvivalAI-phi4). Actualizarla cuando cambie el catálogo.
  Kiwix         se descarga en cada build de library.kiwix.org y se guarda en
                src/data/kiwix_wikipedia.json; si no hay red, se usa esa copia.
  Nombres de idioma: Node (Intl.DisplayNames) en cada build; copia en src/data/lang_names.json.
"""
import html
import json
import math
import re
import subprocess
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "src" / "data"
KIWIX_URL = "https://library.kiwix.org/catalog/v2/entries?category=wikipedia&count=-1"
KIWIX_CACHE = DATA / "kiwix_wikipedia.json"
NAMES_CACHE = DATA / "lang_names.json"
APP_MIN_RAM = 6  # MIN_RAM_GB de la app: por debajo, la IA queda desactivada

# id, nombre, parámetros, tamaño del archivo (GB), RAM mínima y recomendada (GB), funciones
MODELS = [
    ("phi4-mini", "Phi-4 Mini", "3.8B", 2.49, 4, 8, []),
    ("qwen35-4b", "Qwen 3.5 · 4B", "4B", 2.74, 4, 8, ["vision", "think"]),
    ("gemma4-e4b", "Gemma 4 · E4B", "8B (E4B)", 4.98, 8, 16, ["vision", "think"]),
    ("qwen35-9b", "Qwen 3.5 · 9B", "9B", 5.68, 8, 16, ["vision", "think", "code"]),
    ("gpt-oss", "GPT-OSS 20B", "20B", 11.62, 6, 16, ["think", "code"]),
    ("qwen38-27b", "Qwen 3.8 · 27B", "27B", 15.33, 20, 32, ["vision", "think", "code"]),
]
OVERHEAD_GB = 1.5  # contexto y motor, además del archivo del modelo

# ---------------------------------------------------------------- textos de las herramientas
T = {
    "es": {"ram": "Memoria RAM", "vram": "Memoria de la tarjeta gráfica (VRAM)", "none": "Sin gráfica dedicada / integrada",
           "model": "Modelo", "size": "Descarga", "minram": "RAM mínima", "recram": "RAM recomendada",
           "gpu": "Para ir rápido", "yours": "En tu PC", "vram_short": "VRAM",
           "fast": "Rápido: cabe entero en la gráfica", "mixed": "Bien: entre la gráfica y la memoria",
           "cpu": "Funciona en el procesador, más despacio", "tight": "Justo: funciona, pero lento",
           "no": "No cabe", "reco": "Para tu PC te recomendamos", "reco_none": "Con esa memoria la IA de Offlined no funciona: necesita al menos 6 GB de RAM.",
           "detected": "Tu navegador dice que tu gráfica es", "detected2": "Busca su VRAM en la ficha del fabricante.",
           "vision": "ve imágenes", "think": "modo Pensar", "code": "programación", "light": "muy ligero",
           "search": "Busca un idioma…", "articles": "Artículos", "date": "Fecha", "noresults": "Ningún idioma coincide.",
           "mb": "MB", "count": "{n} Wikipedias en el catálogo de Kiwix · datos consultados el {d}"},
    "en": {"ram": "RAM", "vram": "Graphics card memory (VRAM)", "none": "No dedicated / integrated graphics",
           "model": "Model", "size": "Download", "minram": "Minimum RAM", "recram": "Recommended RAM",
           "gpu": "To run fast", "yours": "On your PC", "vram_short": "VRAM",
           "fast": "Fast: fits entirely on the graphics card", "mixed": "Good: split between graphics card and RAM",
           "cpu": "Runs on the processor, slower", "tight": "Tight: works, but slowly",
           "no": "Doesn't fit", "reco": "For your PC we recommend", "reco_none": "With that much memory Offlined's AI won't run: it needs at least 6 GB of RAM.",
           "detected": "Your browser says your graphics card is", "detected2": "Look up its VRAM on the maker's spec sheet.",
           "vision": "sees images", "think": "Think mode", "code": "coding", "light": "very light",
           "search": "Search a language…", "articles": "Articles", "date": "Date", "noresults": "No language matches.",
           "mb": "MB", "count": "{n} Wikipedias in the Kiwix catalog · data checked on {d}"},
    "fr": {"ram": "Mémoire vive (RAM)", "vram": "Mémoire de la carte graphique (VRAM)", "none": "Pas de carte dédiée / intégrée",
           "model": "Modèle", "size": "Téléchargement", "minram": "RAM minimale", "recram": "RAM conseillée",
           "gpu": "Pour aller vite", "yours": "Sur votre PC", "vram_short": "VRAM",
           "fast": "Rapide : tient entièrement dans la carte graphique", "mixed": "Bien : partagé entre carte graphique et RAM",
           "cpu": "Tourne sur le processeur, plus lentement", "tight": "Juste : fonctionne, mais lentement",
           "no": "Ne rentre pas", "reco": "Pour votre PC, nous conseillons", "reco_none": "Avec cette mémoire, l'IA d'Offlined ne fonctionne pas : il faut au moins 6 Go de RAM.",
           "detected": "Votre navigateur indique que votre carte graphique est", "detected2": "Cherchez sa VRAM dans la fiche du fabricant.",
           "vision": "voit les images", "think": "mode Réfléchir", "code": "programmation", "light": "très léger",
           "search": "Chercher une langue…", "articles": "Articles", "date": "Date", "noresults": "Aucune langue ne correspond.",
           "mb": "Mo", "count": "{n} Wikipédias dans le catalogue de Kiwix · données consultées le {d}"},
    "pt": {"ram": "Memória RAM", "vram": "Memória da placa gráfica (VRAM)", "none": "Sem placa dedicada / integrada",
           "model": "Modelo", "size": "Transferência", "minram": "RAM mínima", "recram": "RAM recomendada",
           "gpu": "Para ser rápido", "yours": "No seu PC", "vram_short": "VRAM",
           "fast": "Rápido: cabe inteiro na placa gráfica", "mixed": "Bem: dividido entre a placa gráfica e a RAM",
           "cpu": "Funciona no processador, mais devagar", "tight": "À justa: funciona, mas devagar",
           "no": "Não cabe", "reco": "Para o seu PC recomendamos", "reco_none": "Com essa memória a IA do Offlined não funciona: precisa de pelo menos 6 GB de RAM.",
           "detected": "O seu navegador diz que a sua placa gráfica é", "detected2": "Procure a VRAM na ficha do fabricante.",
           "vision": "vê imagens", "think": "modo Pensar", "code": "programação", "light": "muito leve",
           "search": "Procurar um idioma…", "articles": "Artigos", "date": "Data", "noresults": "Nenhum idioma corresponde.",
           "mb": "MB", "count": "{n} Wikipédias no catálogo do Kiwix · dados consultados a {d}"},
    "de": {"ram": "Arbeitsspeicher (RAM)", "vram": "Grafikspeicher (VRAM)", "none": "Keine eigene Grafikkarte / integriert",
           "model": "Modell", "size": "Download", "minram": "Mindest-RAM", "recram": "Empfohlener RAM",
           "gpu": "Für hohes Tempo", "yours": "Auf deinem PC", "vram_short": "VRAM",
           "fast": "Schnell: passt ganz in die Grafikkarte", "mixed": "Gut: zwischen Grafikkarte und RAM aufgeteilt",
           "cpu": "Läuft auf dem Prozessor, langsamer", "tight": "Knapp: läuft, aber langsam",
           "no": "Passt nicht", "reco": "Für deinen PC empfehlen wir", "reco_none": "Mit so wenig Speicher läuft die KI von Offlined nicht: Sie braucht mindestens 6 GB RAM.",
           "detected": "Laut deinem Browser ist deine Grafikkarte", "detected2": "Den VRAM findest du im Datenblatt des Herstellers.",
           "vision": "erkennt Bilder", "think": "Denkmodus", "code": "Programmieren", "light": "sehr leicht",
           "search": "Sprache suchen…", "articles": "Artikel", "date": "Datum", "noresults": "Keine Sprache gefunden.",
           "mb": "MB", "count": "{n} Wikipedias im Kiwix-Katalog · Daten abgerufen am {d}"},
    "it": {"ram": "Memoria RAM", "vram": "Memoria della scheda grafica (VRAM)", "none": "Nessuna scheda dedicata / integrata",
           "model": "Modello", "size": "Download", "minram": "RAM minima", "recram": "RAM consigliata",
           "gpu": "Per andare veloce", "yours": "Sul tuo PC", "vram_short": "VRAM",
           "fast": "Veloce: sta tutto nella scheda grafica", "mixed": "Bene: diviso tra scheda grafica e RAM",
           "cpu": "Gira sul processore, più lento", "tight": "Al limite: funziona, ma lento",
           "no": "Non ci sta", "reco": "Per il tuo PC consigliamo", "reco_none": "Con questa memoria l'IA di Offlined non funziona: servono almeno 6 GB di RAM.",
           "detected": "Il tuo browser dice che la tua scheda grafica è", "detected2": "Cerca la sua VRAM nella scheda del produttore.",
           "vision": "vede le immagini", "think": "modalità Pensa", "code": "programmazione", "light": "leggerissimo",
           "search": "Cerca una lingua…", "articles": "Voci", "date": "Data", "noresults": "Nessuna lingua corrisponde.",
           "mb": "MB", "count": "{n} Wikipedia nel catalogo di Kiwix · dati consultati il {d}"},
    "zh": {"ram": "内存（RAM）", "vram": "显卡显存（VRAM）", "none": "无独立显卡 / 集成显卡",
           "model": "模型", "size": "下载大小", "minram": "最低内存", "recram": "推荐内存",
           "gpu": "快速运行需要", "yours": "你的电脑", "vram_short": "显存",
           "fast": "快：可完全放入显卡", "mixed": "良好：显卡与内存分担", "cpu": "在处理器上运行，较慢",
           "tight": "勉强：能运行，但很慢", "no": "放不下", "reco": "我们为你的电脑推荐",
           "reco_none": "这样的内存无法运行 Offlined 的 AI：至少需要 6 GB 内存。",
           "detected": "浏览器显示你的显卡是", "detected2": "请在厂商规格表中查看其显存。",
           "vision": "可识图", "think": "思考模式", "code": "编程", "light": "非常轻量",
           "search": "搜索语言…", "articles": "条目数", "date": "日期", "noresults": "没有匹配的语言。",
           "mb": "MB", "count": "Kiwix 目录中共 {n} 个维基百科 · 数据查询于 {d}"},
    "hi": {"ram": "RAM मेमोरी", "vram": "ग्राफ़िक्स कार्ड की मेमोरी (VRAM)", "none": "अलग ग्राफ़िक्स कार्ड नहीं / इंटीग्रेटेड",
           "model": "मॉडल", "size": "डाउनलोड", "minram": "न्यूनतम RAM", "recram": "सुझाई गई RAM",
           "gpu": "तेज़ चलाने के लिए", "yours": "आपके PC पर", "vram_short": "VRAM",
           "fast": "तेज़: पूरा ग्राफ़िक्स कार्ड में आ जाता है", "mixed": "अच्छा: ग्राफ़िक्स कार्ड और RAM में बँटा हुआ",
           "cpu": "प्रोसेसर पर चलता है, धीमा", "tight": "मुश्किल से: चलता है, पर धीमा",
           "no": "नहीं आएगा", "reco": "आपके PC के लिए हमारा सुझाव", "reco_none": "इतनी मेमोरी पर Offlined की AI नहीं चलेगी: कम से कम 6 GB RAM चाहिए।",
           "detected": "आपका ब्राउज़र बताता है कि आपका ग्राफ़िक्स कार्ड है", "detected2": "इसकी VRAM निर्माता की स्पेक शीट में देखें।",
           "vision": "चित्र देखता है", "think": "सोचें मोड", "code": "प्रोग्रामिंग", "light": "बहुत हल्का",
           "search": "भाषा खोजें…", "articles": "लेख", "date": "तारीख", "noresults": "कोई भाषा नहीं मिली।",
           "mb": "MB", "count": "Kiwix कैटलॉग में {n} विकिपीडिया · डेटा {d} को देखा गया"},
    "ar": {"ram": "ذاكرة RAM", "vram": "ذاكرة بطاقة الرسوميات (VRAM)", "none": "بلا بطاقة رسوميات مستقلة / مدمجة",
           "model": "النموذج", "size": "حجم التنزيل", "minram": "أدنى RAM", "recram": "RAM الموصى بها",
           "gpu": "للعمل بسرعة", "yours": "على حاسوبك", "vram_short": "VRAM",
           "fast": "سريع: يتسع كاملًا في بطاقة الرسوميات", "mixed": "جيد: موزّع بين بطاقة الرسوميات والذاكرة",
           "cpu": "يعمل على المعالج، أبطأ", "tight": "بالكاد: يعمل لكن ببطء",
           "no": "لا يتسع", "reco": "ننصحك لحاسوبك بـ", "reco_none": "بهذه الذاكرة لا يعمل ذكاء Offlined الاصطناعي: يحتاج 6 غ.ب من RAM على الأقل.",
           "detected": "يقول متصفحك إن بطاقة الرسوميات لديك هي", "detected2": "ابحث عن ذاكرتها VRAM في مواصفات الشركة المصنعة.",
           "vision": "يرى الصور", "think": "وضع التفكير", "code": "البرمجة", "light": "خفيف جدًا",
           "search": "ابحث عن لغة…", "articles": "المقالات", "date": "التاريخ", "noresults": "لا توجد لغة مطابقة.",
           "mb": "م.ب", "count": "{n} ويكيبيديا في فهرس Kiwix · البيانات بتاريخ {d}"},
    "ru": {"ram": "Оперативная память (RAM)", "vram": "Память видеокарты (VRAM)", "none": "Нет отдельной видеокарты / встроенная",
           "model": "Модель", "size": "Загрузка", "minram": "Мин. RAM", "recram": "Рекоменд. RAM",
           "gpu": "Для быстрой работы", "yours": "На вашем ПК", "vram_short": "VRAM",
           "fast": "Быстро: целиком помещается в видеокарту", "mixed": "Хорошо: делится между видеокартой и RAM",
           "cpu": "Работает на процессоре, медленнее", "tight": "На пределе: работает, но медленно",
           "no": "Не поместится", "reco": "Для вашего ПК советуем", "reco_none": "С таким объёмом памяти ИИ Offlined не запустится: нужно не меньше 6 ГБ RAM.",
           "detected": "Браузер сообщает, что ваша видеокарта —", "detected2": "Объём VRAM смотрите в характеристиках производителя.",
           "vision": "видит изображения", "think": "режим «Думать»", "code": "программирование", "light": "очень лёгкий",
           "search": "Найти язык…", "articles": "Статей", "date": "Дата", "noresults": "Язык не найден.",
           "mb": "МБ", "count": "{n} Википедий в каталоге Kiwix · данные получены {d}"},
}

CSS_EXTRA = """
.tool{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:22px 0}
.tool-in{display:flex;flex-wrap:wrap;gap:14px}.tool-in label{flex:1 1 240px;font-size:.9rem;color:var(--muted)}
.tool select,.tool input{display:block;width:100%;margin-top:6px;background:var(--surface-2);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font:inherit;font-size:1rem}
.tool .reco{margin:16px 0 4px;color:var(--ink);font-size:1.1rem}.tool .reco strong{color:var(--accent)}
.tool .hint{font-size:.86rem;color:var(--muted);margin:10px 0 0}
.tbl-wrap{overflow-x:auto}.tool table{margin-top:14px}
.st{white-space:nowrap;font-size:.88rem}.st::before{content:'';display:inline-block;width:9px;height:9px;border-radius:50%;margin-inline-end:7px;background:var(--muted)}
.st.fast::before{background:#4ade80}.st.mixed::before{background:#a3e635}.st.cpu::before{background:#facc15}.st.tight::before{background:#fb923c}.st.no::before{background:#f87171}
.st.no{color:var(--muted)}tr.best td{background:rgba(74,222,128,.07);color:var(--ink)}
.tags{font-size:.8rem;color:var(--muted)}
th.sort{cursor:pointer;user-select:none}th.sort::after{content:' ↕';opacity:.4}
td small{color:var(--muted)}
.bi-top{text-align:center;padding:6px 0 18px;border-bottom:1px solid var(--line)}.bi-top span,.bi-top small{display:block;color:var(--muted);font-size:.9rem}
.bi-code{display:block;font:700 1.55rem/1.5 var(--font-mono);color:var(--accent);letter-spacing:.04em}
.bi-row{display:grid;grid-template-columns:1fr 1fr;gap:4px 18px;align-items:center;padding:11px 0;border-bottom:1px solid var(--line)}.bi-row:last-child{border-bottom:0}
.bi-row strong{color:var(--ink)}.bi-row i{color:var(--accent);font-style:normal}.bi-row small{display:block;color:var(--muted);font-size:.84rem}
.bi-v{font:.95rem var(--font-mono);color:var(--ink);text-align:end;overflow-wrap:anywhere}.bi-v.na{color:var(--muted)}
html:not([dir=rtl]) .bi-v{text-align:right}html[dir=rtl] .bi-v{text-align:left}
@media (max-width:560px){.bi-row{grid-template-columns:1fr}html:not([dir=rtl]) .bi-v{text-align:left}html[dir=rtl] .bi-v{text-align:right}.bi-code{font-size:1.25rem}}
@media (max-width:560px){#af-tbl th:nth-child(3),#af-tbl td:nth-child(3),#af-tbl th:nth-child(4),#af-tbl td:nth-child(4),#af-tbl th:nth-child(5),#af-tbl td:nth-child(5){display:none}.st{white-space:normal}#wa-tbl th:nth-child(5),#wa-tbl td:nth-child(5){display:none}}
"""

NUM_SEP = {"es": (".", ","), "pt": (".", ","), "de": (".", ","), "it": (".", ","), "fr": (" ", ","), "ru": (" ", ","),
           "en": (",", "."), "zh": (",", "."), "hi": (",", "."), "ar": (",", ".")}


def _num(n, lang, dec=0):
    th, dp = NUM_SEP[lang]
    s = f"{n:,.{dec}f}"
    return s.replace(",", "\x00").replace(".", dp).replace("\x00", th)


def _size(b, lang, gb_label):
    gb = b / 1e9
    if gb < 1:
        return f"{_num(b / 1e6, lang)} {T[lang]['mb']}"
    return f"{_num(gb, lang, 0 if gb >= 10 else 1)} {gb_label}"


# ---------------------------------------------------------------- datos de Kiwix
def fetch_kiwix():
    """{code: {"lang3", "title", "flavours": {flavour: {"bytes", "articles", "date"}}}} de todas las Wikipedias «_all»."""
    A = "{http://www.w3.org/2005/Atom}"
    try:
        req = urllib.request.Request(KIWIX_URL, headers={"User-Agent": "offlined.org build"})
        with urllib.request.urlopen(req, timeout=90) as r:
            root = ET.fromstring(r.read())
        out = {}
        for e in root.iter(A + "entry"):
            name = (e.findtext(A + "name") or "")
            m = re.fullmatch(r"wikipedia_([a-z\-]+)_all", name)
            fl = e.findtext(A + "flavour") or ""
            if not m or fl not in ("maxi", "nopic", "mini"):
                continue
            link = next((l for l in e.findall(A + "link") if l.get("type") == "application/x-zim"), None)
            if link is None or not link.get("length"):
                continue
            item = out.setdefault(m.group(1), {"lang3": (e.findtext(A + "language") or "").split(",")[0],
                                               "title": e.findtext(A + "title") or "", "flavours": {}})
            item["flavours"][fl] = {"bytes": int(link.get("length")), "articles": int(e.findtext(A + "articleCount") or 0),
                                    "date": (e.findtext(A + "updated") or "")[:7]}
        if len(out) < 100:
            raise ValueError(f"solo {len(out)} Wikipedias")
        DATA.mkdir(parents=True, exist_ok=True)
        KIWIX_CACHE.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        print(f"   Kiwix: {len(out)} Wikipedias (catálogo en línea)")
        return out
    except Exception as ex:  # sin red o catálogo raro: la última copia buena
        if KIWIX_CACHE.exists():
            print(f"   Kiwix: sin catálogo en línea ({ex}); uso la copia guardada")
            return json.loads(KIWIX_CACHE.read_text(encoding="utf-8"))
        raise SystemExit(f"ERROR: no puedo leer el catálogo de Kiwix y no hay copia: {ex}")


NODE_NAMES = r"""
const [codes, locales] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const tryName = (loc, c) => { try { const n = new Intl.DisplayNames([loc], {type: 'language'}).of(c);
  return n && n.toLowerCase() !== c.toLowerCase() ? n : null; } catch (e) { return null; } };
const out = {native: {}};
for (const loc of locales) out[loc] = {};
for (const [c, l3] of codes) {
  const base = c === 'en-simple' ? 'en' : c;
  for (const loc of locales) out[loc][c] = tryName(loc, base) || tryName(loc, l3);
  out.native[c] = tryName(base, base) || tryName(l3, l3);
}
process.stdout.write(JSON.stringify(out));
"""


def lang_names(kiwix, langs):
    codes = sorted([c, v["lang3"]] for c, v in kiwix.items())
    try:
        r = subprocess.run(["node", "-e", NODE_NAMES], input=json.dumps([codes, langs]), capture_output=True,
                           text=True, encoding="utf-8", timeout=120, check=True)
        names = json.loads(r.stdout)
        NAMES_CACHE.write_text(json.dumps(names, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        return names
    except Exception as ex:
        if NAMES_CACHE.exists():
            print(f"   Nombres de idioma: sin Node ({ex}); uso la copia guardada")
            return json.loads(NAMES_CACHE.read_text(encoding="utf-8"))
        return {"native": {}}


# ---------------------------------------------------------------- {{ai_fit}}
def ai_fit(lang, ui):
    t = T[lang]
    gb = ui["gb"]
    rows = []
    data = []
    for mid, name, params, size, min_ram, rec_ram, caps in MODELS:
        need = math.ceil(size + OVERHEAD_GB)
        tags = ", ".join(t[c] for c in caps) or t["light"]
        rows.append(f"<tr data-id='{mid}'><td><strong>{html.escape(name)}</strong><br/><span class='tags'>{params} · {html.escape(tags)}</span></td>"
                    f"<td class='n'>{_num(size, lang, 1)} {gb}</td><td class='n'>{max(APP_MIN_RAM, min_ram)} {gb}</td>"
                    f"<td class='n'>{rec_ram} {gb}</td><td class='n'>{need} {gb} {t['vram_short']}</td><td class='st'>—</td></tr>")
        data.append({"id": mid, "name": name, "size": size, "min": max(APP_MIN_RAM, min_ram), "rec": rec_ram, "need": need})
    ram_opts = "".join(f"<option value='{v}'{' selected' if v == 16 else ''}>{v} {gb}</option>" for v in (4, 6, 8, 12, 16, 24, 32, 48, 64))
    vram_opts = f"<option value='0' selected>{t['none']}</option>" + "".join(
        f"<option value='{v}'>{v} {gb}</option>" for v in (2, 4, 6, 8, 10, 12, 16, 20, 24, 32))
    js_t = {k: t[k] for k in ("fast", "mixed", "cpu", "tight", "no", "reco", "reco_none", "detected", "detected2")}
    return f"""<div class='tool' id='aifit'>
<div class='tool-in'>
<label>{t['ram']}<select id='af-ram'>{ram_opts}</select></label>
<label>{t['vram']}<select id='af-vram'>{vram_opts}</select></label>
</div>
<p class='reco' id='af-reco' aria-live='polite'></p>
<div class='tbl-wrap'><table id='af-tbl'><thead><tr><th>{t['model']}</th><th>{t['size']}</th><th>{t['minram']}</th><th>{t['recram']}</th><th>{t['gpu']}</th><th>{t['yours']}</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class='hint' id='af-hint'></p>
</div>
<script>(function(){{
var M={json.dumps(data)},T={json.dumps(js_t, ensure_ascii=False)};
var R=document.getElementById('af-ram'),V=document.getElementById('af-vram');
function status(m,ram,vram){{
  if(ram<m.min) return 'no';
  if(vram>=m.need) return 'fast';
  if(vram>0&&vram>=m.need*0.5&&ram>=m.rec*0.75) return 'mixed';
  if(ram>=m.rec) return 'cpu';
  return 'tight';
}}
function run(){{
  var ram=+R.value,vram=+V.value,best=null,bs=-1,tier={{fast:3,mixed:2,cpu:1,tight:0,no:-1}};
  M.forEach(function(m){{
    var s=status(m,ram,vram),tr=document.querySelector("#af-tbl tr[data-id='"+m.id+"']"),c=tr.lastElementChild;
    c.className='st '+s; c.textContent=T[s];
    var ok=tier[s]>=2||(s==='cpu'&&m.size<=3);
    if(ok){{var sc=tier[s]*100+m.size; if(sc>bs){{bs=sc;best=m;}}}}
  }});
  document.querySelectorAll('#af-tbl tr.best').forEach(function(r){{r.classList.remove('best');}});
  var out=document.getElementById('af-reco');
  if(best){{document.querySelector("#af-tbl tr[data-id='"+best.id+"']").classList.add('best');
    out.innerHTML='';out.appendChild(document.createTextNode(T.reco+': '));
    var b=document.createElement('strong');b.textContent=best.name;out.appendChild(b);}}
  else if(ram<6) out.textContent=T.reco_none;
  else {{var q=M[1];document.querySelector("#af-tbl tr[data-id='"+q.id+"']").classList.add('best');
    out.innerHTML='';out.appendChild(document.createTextNode(T.reco+': '));var b2=document.createElement('strong');b2.textContent=q.name;out.appendChild(b2);}}
}}
R.addEventListener('change',run);V.addEventListener('change',run);run();
try{{var gl=document.createElement('canvas').getContext('webgl'),ext=gl&&gl.getExtension('WEBGL_debug_renderer_info');
  var g=ext&&gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
  if(g){{var p=String(g).replace(/^ANGLE \\((.*)\\)$/,'$1').split(',');g=(p[1]||p[0]).replace(/ Direct3D.*$/,'').replace(/\\s*\\(0x[0-9a-f]+\\)/i,'').trim();
    document.getElementById('af-hint').textContent=T.detected+': '+g+'. '+T.detected2;}}}}catch(e){{}}
}})();</script>"""


# Idiomas que el ICU de Node no conoce: nombre en inglés para todas las páginas
FALLBACK_NAMES = {
    "ami": "Amis", "ary": "Moroccan Arabic", "arz": "Egyptian Arabic", "avk": "Kotava", "azb": "South Azerbaijani",
    "bar": "Bavarian", "bjn": "Banjar", "blk": "Pa'O", "bpy": "Bishnupriya Manipuri", "cbk": "Chavacano",
    "cdo": "Min Dong", "dag": "Dagbani", "dty": "Doteli", "eml": "Emilian-Romagnol", "ext": "Extremaduran",
    "fon": "Fon", "frp": "Arpitan", "gcr": "Guianan Creole", "glk": "Gilaki", "guc": "Wayuu", "gur": "Frafra",
    "guw": "Gun", "hif": "Fiji Hindi", "hyw": "Western Armenian", "jam": "Jamaican Patois", "kbp": "Kabiyè",
    "lbe": "Lak", "lfn": "Lingua Franca Nova", "lld": "Ladin", "ltg": "Latgalian", "lzh": "Classical Chinese",
    "mnw": "Mon", "mrj": "Hill Mari", "nah": "Nahuatl", "nov": "Novial", "nrf": "Norman", "olo": "Livvi-Karelian",
    "pcd": "Picard", "pdc": "Pennsylvania German", "pfl": "Palatine German", "pih": "Norfuk", "pms": "Piedmontese",
    "pnt": "Pontic Greek", "pwn": "Paiwan", "rue": "Rusyn", "sgs": "Samogitian", "skr": "Saraiki",
    "stq": "Saterland Frisian", "szy": "Sakizaya", "tay": "Atayal", "tcy": "Tulu", "vep": "Veps",
    "vls": "West Flemish", "vro": "Võro", "xmf": "Mingrelian", "zea": "Zeelandic",
}


# ---------------------------------------------------------------- {{wiki_all}}
def wiki_all(lang, ui, kiwix, names, today):
    t = T[lang]
    gb = ui["gb"]
    loc = names.get(lang, {})
    nat = names.get("native", {})
    rows = []
    def sort_key(item):
        c, v = item
        return -max(f["bytes"] for f in v["flavours"].values())
    for code, v in sorted(kiwix.items(), key=sort_key):
        name = loc.get(code) or names.get("en", {}).get(code) or FALLBACK_NAMES.get(code) or nat.get(code) or code
        name = name[:1].upper() + name[1:]
        native = nat.get(code)
        if code == "en-simple":
            name, native = f"{name} (Simple English)", None
        label = html.escape(name) + (f" <small lang='{html.escape(code)}'>· {html.escape(native)}</small>"
                                     if native and native.lower() != name.lower() else "")
        cells = []
        for fl in ("maxi", "nopic", "mini"):
            f = v["flavours"].get(fl)
            cells.append(f"<td class='n' data-v='{f['bytes']}'>{_size(f['bytes'], lang, gb)}</td>" if f else "<td class='n' data-v='0'>—</td>")
        best = v["flavours"].get("maxi") or next(iter(v["flavours"].values()))
        me = " class='me'" if code == lang else ""
        q = unicodedata.normalize("NFD", (name + " " + (native or "") + " " + code).lower())
        q = "".join(ch for ch in q if not unicodedata.combining(ch))
        rows.append(f"<tr{me} data-q='{html.escape(q, quote=True)}'>"
                    f"<td>{label}</td>{''.join(cells)}<td class='n' data-v='{best['date']}'>{best['date']}</td></tr>")
    count = t["count"].format(n=len(rows), d=today)
    return f"""<div class='tool' id='wikiall'>
<label class='tool-in' style='display:block'><input type='search' id='wa-q' placeholder='{html.escape(t['search'], quote=True)}' aria-label='{html.escape(t['search'], quote=True)}'/></label>
<div class='tbl-wrap'><table id='wa-tbl'><thead><tr><th class='sort' data-c='0'>{ui['language']}</th><th class='sort' data-c='1'>{ui['full']}</th><th class='sort' data-c='2'>{ui['nopic']}</th><th class='sort' data-c='3'>{ui['mini']}</th><th class='sort' data-c='4'>{t['date']}</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class='hint' id='wa-none' hidden>{t['noresults']}</p>
<p class='hint'>{count}</p>
</div>
<script>(function(){{
var tb=document.querySelector('#wa-tbl tbody'),q=document.getElementById('wa-q'),none=document.getElementById('wa-none');
q.addEventListener('input',function(){{var s=q.value.trim().toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,''),n=0;
  tb.querySelectorAll('tr').forEach(function(r){{var ok=!s||r.dataset.q.indexOf(s)>=0;r.hidden=!ok;if(ok)n++;}});none.hidden=n>0;}});
var dir={{}};
document.querySelectorAll('#wa-tbl th.sort').forEach(function(th){{th.addEventListener('click',function(){{
  var c=+th.dataset.c,d=dir[c]=-(dir[c]||(c===0?-1:1)),rows=[].slice.call(tb.rows);
  rows.sort(function(a,b){{var x=a.cells[c],y=b.cells[c];
    if(c===0) return d*x.textContent.localeCompare(y.textContent);
    var u=x.dataset.v,v=y.dataset.v; return d*(c===4?u.localeCompare(v):(+u)-(+v));}});
  rows.forEach(function(r){{tb.appendChild(r);}});}});}});
}})();</script>"""


# ---------------------------------------------------------------- {{browser_info}}
BI_CODE = ("sys", "lang", "tz", "screen", "cpu", "mem", "gpu", "touch", "canvas", "fonts")  # datos que forman el código
BI_JS = r"""(function(){
var T=__T__,N=navigator,D=document,box=D.getElementById('binfo'),V={};
function set(k,v){v=(v===undefined||v===null||v==='')?null:String(v);V[k]=v;var e=box.querySelector("[data-k='"+k+"'] .bi-v");
  e.textContent=v===null?T.none:v;e.classList.toggle('na',v===null);}
function safe(k,f){try{set(k,f());}catch(e){set(k,null);}}
function hash(s){var a=0x811c9dc5,b=0x1b873593;for(var i=0;i<s.length;i++){var c=s.charCodeAt(i);a=Math.imul(a^c,0x01000193);b=Math.imul(b^c,0x5bd1e995);b^=b>>>13;}
  return ((a>>>0).toString(16).padStart(8,'0')+(b>>>0).toString(16).padStart(8,'0')).toUpperCase();}
function ua(){var u=N.userAgent,m,os=/Windows/.test(u)?'Windows':/Android/.test(u)?'Android':/iPhone/.test(u)?'iPhone':/iPad/.test(u)||(/Macintosh/.test(u)&&N.maxTouchPoints>1)?'iPad':/CrOS/.test(u)?'ChromeOS':/Mac OS X/.test(u)?'macOS':/Linux/.test(u)?'Linux':'';
  var b=[['Edge',/Edg[A-Za-z]*\/(\d+)/],['Opera',/OPR\/(\d+)/],['Samsung Internet',/SamsungBrowser\/(\d+)/],['Firefox',/(?:Firefox|FxiOS)\/(\d+)/],['Chrome',/(?:Chrome|CriOS)\/(\d+)/],['Safari',/Version\/(\d+).*Safari/]];
  for(var i=0;i<b.length;i++){m=u.match(b[i][1]);if(m)return [os,b[i][0],m[1]];}return [os,'',''];}
var A=['',''];
safe('sys',function(){A=ua();return [A[0],(A[1]+' '+A[2]).trim()].filter(Boolean).join(' · ');});
safe('lang',function(){return (N.languages&&N.languages.length?N.languages.slice(0,4).join(', '):N.language);});
safe('tz',function(){return Intl.DateTimeFormat().resolvedOptions().timeZone;});
safe('screen',function(){return screen.width+' × '+screen.height+(window.devicePixelRatio!==1?' · ×'+(+window.devicePixelRatio.toFixed(2)):'');});
function win(){safe('win',function(){return innerWidth+' × '+innerHeight;});}win();addEventListener('resize',win);
safe('cpu',function(){return N.hardwareConcurrency;});
safe('mem',function(){return N.deviceMemory?'≈ '+N.deviceMemory+' GB':null;});
safe('gpu',function(){var g=D.createElement('canvas').getContext('webgl');if(!g)return null;var x=g.getExtension('WEBGL_debug_renderer_info');
  var r=String(g.getParameter(x?x.UNMASKED_RENDERER_WEBGL:g.RENDERER)||''),m=r.match(/^ANGLE \((.*)\)$/);if(m){var p=m[1].split(', ');r=(p[1]||p[0]);}
  return r.replace(/ (Direct3D|OpenGL|vs_).*$/,'').replace(/\s*\(0x[0-9a-f]+\)/i,'').trim();});
safe('touch',function(){return N.maxTouchPoints>0?T.yes:T.no;});
function dark(){safe('dark',function(){return matchMedia('(prefers-color-scheme: dark)').matches?T.yes:T.no;});}dark();
safe('canvas',function(){var c=D.createElement('canvas');c.width=260;c.height=60;var x=c.getContext('2d');x.textBaseline='top';x.font="16px Arial";x.fillStyle='#f60';x.fillRect(100,4,70,24);
  x.fillStyle='#069';x.fillText('Offlined \u00f1 \u4e2d \ud83d\ude00 1234',4,8);x.fillStyle='rgba(90,200,0,.6)';x.font='20px Georgia';x.fillText('Offlined ~ &',12,28);x.beginPath();x.arc(210,30,22,0,5.3);x.stroke();
  return hash(c.toDataURL()).slice(0,8);});
safe('fonts',function(){var L=['Arial','Arial Black','Bahnschrift','Calibri','Cambria','Candara','Comic Sans MS','Consolas','Constantia','Corbel','Courier New','DejaVu Sans','Franklin Gothic Medium','Futura','Gabriola','Garamond','Geneva','Georgia','Gill Sans','Helvetica','Helvetica Neue','Impact','Ink Free','Liberation Sans','Lucida Console','Menlo','Monaco','Noto Sans','Optima','Palatino','Palatino Linotype','Roboto','Segoe Print','Segoe Script','Segoe UI','Sitka Text','Tahoma','Times New Roman','Trebuchet MS','Ubuntu','Verdana'];
  var x=D.createElement('canvas').getContext('2d'),B=['monospace','serif','sans-serif'],s='mmMWli10@#Offlined';function w(f){x.font='72px '+f;return x.measureText(s).width;}
  var base=B.map(w),n=0,h='';L.forEach(function(f){var ok=B.some(function(b,i){return w("'"+f+"',"+b)!==base[i];});h+=ok?1:0;if(ok)n++;});V.fontmap=h;
  return T.fonts_n.replace('{n}',n).replace('{t}',L.length);});
safe('net',function(){var c=N.connection;return c&&c.effectiveType?c.effectiveType.toUpperCase()+(c.downlink?' · '+c.downlink+' Mbps':''):null;});
set('ref',null);try{var r=D.referrer?new URL(D.referrer).hostname:'';set('ref',r||T.direct);}catch(e){}
safe('gpc',function(){return N.globalPrivacyControl===undefined?null:(N.globalPrivacyControl?T.yes:T.no);});
set('batt',null);if(N.getBattery){N.getBattery().then(function(b){function u(){set('batt',Math.round(b.level*100)+' %'+(b.charging?' · '+T.charging:''));}u();b.addEventListener('levelchange',u);b.addEventListener('chargingchange',u);}).catch(function(){});}
/* el código no usa la versión del navegador ni la lista de idiomas: cambian con cada actualización o en modo privado */
var h=hash([A[0],A[1],N.language,V.tz,V.screen,V.cpu,V.mem,V.gpu,V.touch,V.canvas,V.fontmap].join('|'));
box.querySelector('.bi-code').textContent=h.match(/.{4}/g).join('-');
})();"""


def browser_info(lang):
    t = json.loads((DATA / "browser_info.json").read_text(encoding="utf-8"))[lang]
    e = html.escape
    rows = "".join(f"<div class='bi-row' data-k='{k}'><div><strong>{e(a)}</strong>{' <i>•</i>' if k in BI_CODE else ''}<small>{e(b)}</small></div>"
                   f"<div class='bi-v' dir='auto'>…</div></div>" for k, (a, b) in t["rows"].items())
    js_t = {k: t[k] for k in ("none", "yes", "no", "fonts_n", "direct", "charging")}
    js = BI_JS.replace("__T__", json.dumps(js_t, ensure_ascii=False).replace("</", "<\\/"))
    return (f"<div class='tool' id='binfo'><noscript><p>{e(t['noscript'])}</p></noscript>"
            f"<div class='bi-top'><span>{e(t['code'])}</span><b class='bi-code' dir='ltr'>{e(t['wait'])}</b>"
            f"<small>{e(t['code_note'])}</small></div>{rows}</div>\n<script>{js}</script>")


TOOL_TYPES = {"{{ai_fit}}": "ai", "{{wiki_all}}": "wiki", "{{browser_info}}": "browser"}


def expand(body, lang, ctx, ui):
    """Sustituye los marcadores de herramienta. Devuelve (body, es_herramienta)."""
    found = False
    if "{{ai_fit}}" in body:
        body = body.replace("{{ai_fit}}", ai_fit(lang, ui))
        found = True
    if "{{browser_info}}" in body:
        body = body.replace("{{browser_info}}", browser_info(lang))
        found = True
    if "{{wiki_all}}" in body:
        if "kiwix" not in ctx:
            ctx["kiwix"] = fetch_kiwix()
            ctx["kiwix_names"] = lang_names(ctx["kiwix"], ctx["langs"])
        body = body.replace("{{wiki_all}}", wiki_all(lang, ui, ctx["kiwix"], ctx["kiwix_names"], ctx["today"]))
        found = True
    return body, found
