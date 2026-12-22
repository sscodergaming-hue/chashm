<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm: lente de IA local para tu pantalla" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <b>Español</b> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh.md">中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم (Chashm) — Lente de IA para tu pantalla

**Apunta a cualquier cosa de tu pantalla. Pregunta lo que quieras.**

Chashm es una herramienta local con estilo an AI screen lens para **Hyprland / Omarchy en Wayland**: una capa oscura a pantalla completa. Pulsa `SUPER + SHIFT + Z`, arrastra para seleccionar una región (o captura toda la pantalla / pega una imagen) y recibe una respuesta en streaming dentro de un panel de cristal esmerilado, usando **cualquier API de visión compatible con OpenAI** (GapGPT por defecto). Tu clave API se queda en tu equipo.

> Estado: **v2.0** — cuentas, suscripciones, pagos aprobados por el administrador, panel web/PWA, modo cuenta en escritorio y versiones para Windows y Android. Verificado con pruebas de backend/frontend/empaquetado, pruebas Qt offscreen y servidores simulados locales; no se lanzó la capa en vivo, ni una API real ni un servidor de producción durante la preparación.

![Capa de selección](docs/preview-select.png)

![Panel de respuesta en persa (RTL)](docs/preview-result.png)

*Arriba: selección de un gráfico con la lupa (interfaz en inglés). Abajo: respuesta en streaming con herramientas y botones rápidos (interfaz en persa RTL). Las capturas se generaron con los widgets reales; tu escritorio no se toca.*

---

## 🆕 Novedades en 2.0

La versión 2.0 añade **cuentas Chashm** en un servidor propio: planes Free / Plus / Pro con cuotas semanales o mensuales, pago por transferencia de tarjeta a tarjeta con aprobación del administrador y subida de recibo, panel web bilingüe (`(desktop account panel)`), panel de administración (`(desktop admin panel)`), PWA y escritorio con el modo **Cuenta Chashm (suscripción)** junto a **Mi propia clave API (BYOK)**. También hay versiones para **Windows** (`Chashm.exe`) y **Android** (`Chashm-Android.apk`).

> **Las suscripciones necesitan un servidor desplegado.** Guía: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md). Ninguna app incluye claves de IA ni datos de pago; BYOK sigue funcionando sin servidor.

---

## ✨ Características

- **Capa con una tecla** — `SUPER + SHIFT + Z` abre/cierra una capa oscura translúcida sin bordes; «چشم» también está en el menú de aplicaciones, con una acción independiente **Chashm Settings**.
- **Selección, pantalla completa o portapapeles** — arrastra y suelta para analizar al instante; `Ctrl+A` usa toda la pantalla; `Ctrl+V` pega una imagen del portapapeles.
- **Lupa** — zoom de **1,5× a 5,0×** con la rueda del ratón o `+` / `-`; muestra el nivel de zoom junto al cursor.
- **Respuestas en streaming** — aparecen palabra a palabra con títulos, listas, listas numeradas, citas, enlaces y bloques de código Markdown. Un ojo animado y una tarjeta de imagen escanean mientras el modelo piensa.
- **Preguntas de seguimiento** — la conversación conserva el contexto y la imagen seleccionada sigue adjunta al primer turno.
- **Botones rápidos** — *¿Qué es esto?*, *Leer texto* (OCR), *Traducir* (al idioma de respuesta elegido), *Detalles*, *Resumir*.
- **Herramientas** — copiar respuesta, copiar imagen, guardar imagen (PNG/JPEG), reintentar tras un error, elegir otra región y abrir ajustes.
- **Portapapeles persistente en Wayland** — en Wayland se usa `wl-copy` para que el texto o la imagen sigan disponibles al cerrar la capa (con el portapapeles de Qt como respaldo).
- **42 idiomas de respuesta y 19 de interfaz** — idioma de interfaz y de respuesta independientes, soporte RTL/LTR, dirección automática por respuesta y fuentes adecuadas para cada escritura.
- **Tu propio proveedor** — URL base por defecto `https://api.gapgpt.ir/v1`; funciona con cualquier endpoint de visión compatible con OpenAI. Obtén la lista de modelos con un clic o escribe el nombre a mano.
- **Local y privado** — la clave API solo se guarda en `~/.config/lens-eye/config.json` con permisos `600` y escritura atómica; sin telemetría ni historial en disco; las capturas solo van al proveedor que configures.
- **Red robusta** — respuestas SSE y no SSE, `Content-Type` incorrecto, contenido en listas, mensajes de error claros, cancelación de peticiones antiguas y reversión del historial si algo falla.

---

## 🧠 Idiomas

**Idiomas de respuesta (42):** persa, inglés, árabe, turco, ruso, chino simplificado, japonés, coreano, español, francés, alemán, italiano, portugués, hindi, indonesio, neerlandés, ucraniano, hebreo, urdu, vietnamita, polaco, sueco, danés, noruego, finés, checo, eslovaco, rumano, húngaro, griego, búlgaro, croata, serbio, catalán, bengalí, tailandés, malayo, filipino, suajili, azerbaiyano, kurdo (sorani) y pastún.

**Idiomas de interfaz (19, traducción completa):** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

- **Idioma de respuesta = Automático** (por defecto): responde en el idioma de tu último mensaje o, en mensajes generados por la app, en el idioma de la interfaz.
- **Idioma de respuesta = fijo**: responde siempre en el idioma elegido y cita el texto de la imagen en su idioma original.
- La dirección de la interfaz (RTL/LTR) depende solo del **idioma de interfaz**; cada respuesta tiene su propia dirección y los bloques de código permanecen siempre en LTR.
- ¿Ves `□□□`? Instala las fuentes Noto de esos alfabetos (mira [Requisitos](#-requisitos)).

---

## 📦 Requisitos

| Componente | Para qué sirve | Notas |
|---|---|---|
| **Hyprland en Wayland** | Capa a pantalla completa, reglas de ventana, detección de monitores | Desarrollado en Omarchy; el instalador admite configuración Lua y `hyprland.conf` clásico |
| **Python ≥ 3.9** | Ejecutar la app | `overlay.py` es una app PySide6 de un solo archivo |
| **PySide6 (Qt 6)** | Interfaz | Paquete de Arch `pyside6` o pip `PySide6` |
| **grim** | Captura de pantalla | `grim -o <monitor> -` captura el monitor activo |
| **wl-clipboard** (`wl-copy`) | Portapapeles persistente | Muy recomendado; sin él, el portapapeles de Qt solo dura mientras la capa está abierta |
| **Fuentes Noto + JetBrains Mono Nerd** | Texto multilingüe nítido | Recomendado: `noto-fonts`, `ttf-jetbrains-mono-nerd`; añade fuentes CJK para chino/japonés/coreano |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# Opcional para glifos CJK (en Omarchy: noto-fonts-cjk-vf)
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu (los nombres de paquete varían según la versión)

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> El instalador comprueba `python3`, `PySide6`, `grim` y `wl-copy`, y muestra estos comandos si falta algo. Para omitir la comprobación: `./install.sh --skip-deps`.

---

## 🚀 Instalación

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

Listo. El instalador se ejecuta como tu usuario (sin root) y:

1. Copia `overlay.py` en `~/.local/share/lens-eye/overlay.py`.
2. Instala el lanzador en `~/.local/bin/lens-eye`.
3. Instala el icono en `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg`.
4. Instala la entrada de escritorio (con acción **Settings**) en `~/.local/share(desktop account panel)lications/lens-eye.desktop`.
5. Añade un bloque marcado e idempotente a tu configuración de Hyprland:
   - Lua/Omarchy: `~/.config/hypr/bindings.lua` y `~/.config/hypr/looknfeel.lua`
   - Configuración clásica: `~/.config/hypr/hyprland.conf`
   - Guarda una copia de seguridad con fecha en `~/.local/state/lens-eye/backups/`.
6. Ejecuta `hyprctl reload` y comprueba `hyprctl configerrors` (si Hyprland está en marcha).

Opciones:

| Opción | Efecto |
|---|---|
| `--skip-deps` | Instala aunque falle la comprobación de dependencias |
| `--no-hypr` | No toca la configuración de Hyprland (añade un snippet de `hypr/` a mano) |
| `--no-reload` | No ejecuta `hyprctl reload` |
| `--help` | Muestra la ayuda |

**Configuración manual:** copia el archivo adecuado de [`hypr/`](hypr/): `bindings.lua.snippet` + `looknfeel.lua.snippet` para Lua/Omarchy, o `hyprland.conf.snippet` para la configuración clásica. Sustituye `@LAUNCHER@` por la ruta absoluta a `~/.local/bin/lens-eye` y recarga Hyprland.

### Primer arranque

1. Pulsa **`SUPER + SHIFT + Z`** o abre **چشم / Chashm (AI Lens)** desde el menú de aplicaciones.
2. En el primer arranque se abre **Ajustes** automáticamente:
   - **URL base de la API** — por defecto `https://api.gapgpt.ir/v1` (cámbiala para OpenAI, OpenRouter, un servidor local, etc.).
   - **Clave API** — pega tu clave (solo se guarda en local).
   - **Modelo** — pulsa **Obtener modelos** o escribe un modelo con visión (p. ej. `gpt-4o-mini`).
   - **Idioma de interfaz** e **Idioma de respuesta** — la vista previa se actualiza en vivo.
3. Pulsa **Guardar** y se abrirá la capa.

Puedes reabrir los ajustes desde el botón **Ajustes** del panel, la acción **Chashm Settings** del menú de aplicaciones o:

```bash
lens-eye --settings
```

> Abrir los ajustes nunca cierra una capa que ya esté abierta.

---

## 🕹️ Uso

### Pantalla de selección

| Acción | Qué hace |
|---|---|
| **Arrastrar botón izquierdo** | Selecciona una región; al soltar se analiza automáticamente |
| **Enter** | Confirma la selección actual |
| **`Ctrl + A`** | Analiza toda la pantalla |
| **`Ctrl + V`** | Analiza la imagen del portapapeles |
| **`R`** o **clic derecho** | Borra la selección |
| **Rueda del ratón** o **`+` / `-`** | Zoom de la lupa (1,5×–5,0×) |
| **`Esc`** | Cierra la capa |

Las selecciones menores de 24×24 px se ignoran.

### Panel de resultado

- **Botones rápidos:** ¿Qué es esto? / Leer texto / Traducir / Detalles / Resumir — envían el prompt al instante.
- **Cuadro de seguimiento:** escribe y pulsa `Enter` o **Enviar**; la imagen sigue en contexto.
- **Copiar respuesta / Copiar imagen:** en Wayland usa `wl-copy`, así que el contenido sigue disponible al cerrar la capa.
- **Guardar imagen:** guarda el recorte en PNG o JPEG; por defecto en `~/Pictures` si existe, si no en tu carpeta personal, con un nombre como `chashm-YYYYMMDD-HHMMSS.png`.
- **Reintentar:** aparece tras un error y reenvía la última pregunta.
- **Nueva selección / Ajustes / ×:** elegir otra región, cambiar la configuración o cerrar la capa.
- **`Esc`** cierra la capa.

---

## 🔑 Configuración

Se guarda en `~/.config/lens-eye/config.json` (se crea al guardar por primera vez, siempre con permisos `600`):

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "es",
  "answerLang": "auto"
}
```

| Clave | Significado | Valores |
|---|---|---|
| `baseUrl` | URL base de la API compatible con OpenAI (incluye la ruta de versión que espere tu proveedor) | URL `http://` o `https://` |
| `apiKey` | Clave del proveedor | texto; solo en este archivo local |
| `model` | Modelo con visión | texto, p. ej. `gpt-4o-mini` |
| `uiLang` | Idioma de la interfaz | uno de los 19 códigos (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | Idioma de respuesta | `"auto"` o uno de los 42 códigos de idioma |

- **Obtener modelos** llama a `GET <baseUrl>/models` con tu clave.
- Los valores no válidos en un archivo editado a mano vuelven a valores seguros; los archivos antiguos con permisos abiertos se ajustan a `600` al cargarse.
- Hay una plantilla en [`config/config.example.json`](config/config.example.json). Nunca subas una clave real.
- La instalación no crea ningún archivo de configuración; no se guarda nada hasta pulsar **Guardar**.

---

## 🔒 Privacidad

- **Tu captura** solo se envía al endpoint de API que configures, con tu clave.
- **La clave API** solo vive en `~/.config/lens-eye/config.json` (permisos `600`); no se escribe en registros ni aparece en este repositorio.
- **El historial** está solo en memoria y se borra al cerrar la capa o elegir otra región. Las imágenes solo se escriben en disco si pulsas **Guardar imagen**.
- **Sin telemetría, analítica, cuentas ni actividad de red en segundo plano.** Las únicas llamadas van a tu URL base (`/chat/completions` y, si lo pides, `/models`).
- El proveedor por defecto es GapGPT (`https://api.gapgpt.ir/v1`); puedes apuntar `baseUrl` a cualquier proveedor compatible o servidor local.

---

## 🛠️ Solución de problemas

| Problema | Solución |
|---|---|
| `SUPER + SHIFT + Z` no hace nada | Vuelve a ejecutar `./install.sh`, `hyprctl reload`, revisa `hyprctl configerrors` y el registro `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` |
| El registro dice `overlay.py not found` | Ejecuta `./install.sh` otra vez; el lanzador espera `~/.local/share/lens-eye/overlay.py` |
| Pantalla negra dentro de la capa | Comprueba que `grim` y `hyprctl` funcionen en tu sesión Hyprland |
| La ventana de ajustes sale a pantalla completa o con borde | No se cargaron las reglas de Hyprland; revisa los bloques marcados y recarga |
| El atajo cierra la capa abierta | Es intencional: el atajo alterna. Usa el botón **Ajustes** mientras está abierta |
| Cuadros `□□□` en lugar de letras | Instala las fuentes Noto de esa escritura (y CJK para chino/japonés/coreano) |
| `HTTP 401/403` | Clave incorrecta o ausente; vuelve a introducirla en Ajustes |
| `HTTP 404` o «modelo no encontrado» | Revisa `baseUrl` (suele necesitar `/v1`), pulsa **Obtener modelos** y elige un modelo con visión |
| Respuesta vacía o corte del stream | Revisa cuota/red del proveedor y pulsa **Reintentar**; el turno fallido se elimina del historial |
| Copiar solo funciona mientras la capa está abierta | Instala `wl-clipboard` para usar `wl-copy` en Wayland |
| `lens-eye: command not found` | Añade `~/.local/bin` a tu `PATH` o ejecuta `~/.local/bin/lens-eye` |
| La capa no aparece fuera de Hyprland | El objetivo compatible es Hyprland/Wayland; la detección usa `hyprctl` y la captura `grim` |

---

## 🧪 Pruebas

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

La suite offscreen comprueba las 19 tablas de traducción, la lógica RTL/LTR, el renderizado y escape de Markdown, la seguridad y validación de la configuración, streaming y descarga de modelos contra un servidor HTTP simulado local, el diálogo de ajustes en todos los idiomas, las herramientas del panel (copiar/guardar/reintentar/RTL) y los casos de respuesta vacía y portapapeles vacío. **Nunca abre la capa, nunca captura la pantalla y nunca llama a una API real.**

---

## 🧹 Desinstalación

```bash
./uninstall.sh            # elimina archivos y bloques de Hyprland; conserva config/clave
./uninstall.sh --purge    # elimina también ~/.config/lens-eye y las copias de seguridad
```

El desinstalador solo quita los bloques marcados que añadió, recarga Hyprland si hace falta, detiene una capa en ejecución únicamente si su PID apunta al `overlay.py` instalado y deja intacto el resto de tu configuración.

---

## 📄 Licencia

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm es un proyecto independiente y no está afiliado a an AI screen lens ni a GapGPT. «Compatible con OpenAI» significa que usa el formato común `/chat/completions`; tú eliges el proveedor.
