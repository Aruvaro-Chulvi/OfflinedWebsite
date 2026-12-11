# Web de Offlined (www.offlined.org)

Versión estática de la web, sin Blogger: una página real por idioma (`/es/`, `/en/`, `/fr/`…), con su título, descripción, canónica y `hreflang` propios. Los textos traducidos van escritos en el HTML, así que también los leen los buscadores y las IA que no ejecutan JavaScript.

## Carpetas

| Carpeta | Qué es |
|---|---|
| `src/index.blogger.html` | **La fuente de la web.** Es la plantilla de Blogger de siempre (copiada de `C:\Blogger_Template\index.html` el 2026-12-11). A partir de ahora se edita aquí. |
| `src/img/` | Las imágenes de la web, descargadas de Blogger. **Guárdalas**: cuando borres el blog, esta será la única copia. Para añadir una imagen nueva, ponla aquí y enlázala como `/img/nombre.png`. |
| `src/static/` | Archivos que se copian tal cual a la web (`llms.txt`…). |
| `tools/build.py` | El generador. |
| `dist/` | La web generada, lista para publicar. No se edita a mano: se regenera entera en cada build. |

## Generar la web

```powershell
python C:\OfflinedWeb\tools\build.py
```

Tarda menos de un minuto. Necesita Python y Playwright (`python -m pip install playwright`) y usa el Microsoft Edge que ya trae Windows, sin abrir ninguna ventana.

Para verla en local antes de publicar:

```powershell
python -m http.server 8790 --directory C:\OfflinedWeb\dist
```

Después, abre http://localhost:8790/.

## Qué cambia el generador respecto a Blogger

- Cada idioma vive en `/xx/`. La bandera del menú lleva a la página de ese idioma.
- La raíz `/` es la página x-default: lleva a cada visitante a su idioma (el que eligió antes, el de su navegador o inglés). Los enlaces antiguos `/?lang=xx` siguen funcionando.
- Las páginas antiguas de Blogger (`/p/....html`) llevan a la portada.
- Se puede hacer zoom en el móvil (antes estaba bloqueado).
- Los botones de Descargar tienen un enlace real a la última release de GitHub (al pulsarlos sigue saliendo el aviso de siempre).
- Las imágenes se sirven desde la propia web (`/img/`), no desde Blogger.
- Se generan `sitemap.xml` (con los 10 idiomas), `robots.txt`, `llms.txt`, `404.html` y `CNAME`.

## Si el generador da error

Busca trozos concretos de la plantilla (por ejemplo, `function syncLangInUrl(){`) para cambiarlos. Si un día cambias esa parte de la plantilla, el build se para y te dice qué no encuentra, en lugar de publicar una web rota.

## Publicar y avisar a los buscadores

```powershell
cd C:\OfflinedWeb
python tools\build.py
git add -A
git commit -m "Describe el cambio"
git push
```

GitHub publica la web solo en menos de un minuto (pestaña Actions del repositorio). Después avisa a Bing y compañía (IndexNow):

```powershell
python C:\OfflinedWeb\tools\indexnow.py
```

## Peso de cada página

Cada idioma lleva solo sus textos nuevos (más inglés y español de respaldo), y la documentación del SDK se descarga de `/assets/sdk-docs.html` solo al abrirla. Las imágenes que no están en la primera pantalla se cargan al acercarse a ellas. Resultado: unos 735 KB por página (230 KB comprimida), frente a 1,2 MB (389 KB) en Blogger.
