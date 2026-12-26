---
name: novalis-videos
description: Crea vídeos educativos verticales (9:16, Reels/TikTok/Shorts) de la clínica dental Novalis para el público general — implantología, ortodoncia invisible y estética dental — presentados por el Dr. Martín Aguirre. Convierte un tema en guion revisado, renderiza el MP4 con la miniatura del doctor, subtítulos en bocadillo y su voz, y redacta el texto de la publicación. Úsalo cuando pidan un vídeo, reel, short, contenido educativo o ideas de temas para Novalis.
---

# Vídeos educativos de Novalis con el Dr. Martín Aguirre

Produce vídeos verticales de 30–60 s que explican un tema dental de forma clara, honesta y
conforme a la normativa de publicidad sanitaria.

- **Público: todo el mundo**, no solo pacientes de Novalis. Los consejos deben servir a
  cualquiera: "consulta a tu dentista", no "llámanos"; CTA de seguir, guardar o compartir.
  La marca Novalis va en el logo, la cuenta y el texto del post.
- **Presentador: Dr. Martín Aguirre.** Su miniatura aparece abajo a la izquierda en todas las
  escenas (`presentador` en `assets/marca.json`) y los subtítulos salen como un bocadillo suyo,
  con un halo que late mientras habla. La locución se escribe en primera persona, como si
  hablara él; la portada suele abrir con "Soy el doctor Martín Aguirre…".

## Flujo de trabajo

1. **Tema.** Si el usuario no trae uno, propón 5–10 de `references/temas.md`, adaptados a
   la época o campaña si la mencionan. Confirma el tema y el objetivo del vídeo (público general).
2. **Guion.** Lee `references/guion.md` y escribe el guion JSON (formato abajo) en
   `videos/<slug>/guion.json`. Toma `ejemplos/cuidados-tras-implante.json` como modelo.
3. **Revisión de cumplimiento.** Repasa el guion con la lista de `references/normativa.md`.
   Señala al usuario cualquier afirmación clínica que el equipo médico deba validar
   (cifras, plazos, indicaciones). Nunca inventes estadísticas: si usas una escena `dato`,
   pide la fuente o elimínala.
4. **Vista previa.** `python scripts/render.py videos/<slug>/guion.json -o videos/<slug> --preview`
   genera un PNG por escena. Revísalos (texto cortado, solapes) y enséñalos al usuario.
5. **Render.** `python scripts/render.py videos/<slug>/guion.json -o videos/<slug> [--voz]`
   - **Voz clonada del Dr. Martín (ElevenLabs, recomendado):** `--elevenlabs`. Usa la voz
     «Martín 5» (`elevenlabs.voice_id` en `marca.json`, modelo `eleven_multilingual_v2`). Pide
     marcas de tiempo por carácter, así el karaoke de subtítulos va exacto, y guarda audio y
     tiempos en `videos/<slug>/voz-cache/`: si el texto de una escena no cambia, no se vuelve a
     gastar saldo. La clave de API la añade el proxy del entorno (cabecera `xi-api-key`); fuera
     de este entorno, exporta `ELEVENLABS_API_KEY`. Plan Creator: uso comercial permitido.
     Ritmo: `"voz_ajustes": {"speed": 0.9}` en el guion o `"velocidad_voz": 0.85` por escena
     (0.7–1.2). Apunta a ~130–140 palabras/min; ElevenLabs no cambia todas las frases igual.
     Calidad: MP3 192 kbps, estabilidad 0.6, similitud 0.9, estilo 0.2. `voz_procesado` en
     `marca.json` (graves +3 dB, compresión suave) da un tono más robusto; la mezcla se
     normaliza a -14 LUFS (estándar de Instagram/TikTok), AAC 192 kbps a 48 kHz.
   - **Voz del Dr. Aguirre (grabada):** añade `"audio": "vozN.m4a"` a cada escena y escribe
     `videos/<slug>/GRABACION.md` con la locución de cada bloque y los consejos de grabación
     (modelo: `ejemplos/GRABACION-cuidados-tras-implante.md`). Muéstrale ese guion al usuario.
     Cuando envíe los audios (cualquier formato: m4a, mp3, wav, ogg…), ponlos junto al guion y
     renderiza: cada escena dura lo que su audio y los subtítulos se reparten sobre él.
   - **Voz sintética masculina, castellano de España (gratis):**
     - `--voz --voz-id es-ES-AlvaroNeural` → Microsoft Álvaro (edge-tts, requiere internet).
       La más natural; sincroniza los subtítulos palabra a palabra.
     - `--piper modelo.onnx` → Piper, local y sin internet. Modelos en
       huggingface.co/rhasspy/piper-voices (es/es_ES): `davefx/medium` (hombre, la mejor de
       Piper), `sharvard/medium` con `--piper-speaker 0` (hombre), `carlfm/x_low` (baja calidad).
       Descarga el `.onnx` y su `.onnx.json` a la misma carpeta.
     - Si no hay voz, el vídeo sale solo con subtítulos (válido: la mayoría lo ve sin sonido).
     - En redes, indica en el texto del post que la voz es sintética si no es la del doctor.
   - `--musica pista.mp3`: solo música con licencia de uso comercial.
6. **Publicación.** Entrega `<slug>.mp4`, `<slug>_portada.png`, `<slug>.srt` y escribe en
   `videos/<slug>/publicacion.txt` el texto del post (gancho + valor + CTA, ≤ 2 200 car.),
   3–6 hashtags y el aviso legal.

## Formato del guion (JSON)

```json
{
  "titulo": "…",            // también da nombre a los archivos
  "publico": "…", "objetivo": "…",
  "escenas": [ { "tipo": "…", "locucion": "texto hablado / subtitulado", … } ],
  "publicacion": { "texto": "…", "hashtags": ["…"] }
}
```

Cada escena lleva `locucion` (lo que se dice y se subtitula; ~2,7 palabras/s marca la
duración) y opcionalmente `duracion` (s) o `audio`. Envuelve palabras en `*asteriscos*` para
resaltarlas con el color de acento en títulos.

| tipo | campos | uso |
|---|---|---|
| `portada` | `titulo`, `titulo_partes` | gancho, siempre la primera |
| `punto` | `numero`, `titulo`, `texto`, `icono` | un consejo o idea |
| `lista` | `titulo`, `items` (≤ 5), `icono_items` | pasos o señales; aparecen en secuencia |
| `mito` | `mito`, `realidad` | desmentir una creencia |
| `dato` | `cifra`, `texto`, `fuente` | una cifra con fuente verificable |
| `cierre` | `titulo`, `cta`, `contacto`, `icono` | llamada a la acción + aviso legal, siempre la última |
| `bento` | `titulo`, `celdas` (≤ 6), `alto_fila`, `ritmo` | rejilla libre de tarjetas de distinto tamaño |

`titulo_partes` compone el título de portada con tamaños mezclados para que destaque:
`[{"texto": "5 cuidados", "tam": "l"}, {"texto": "clave tras tu", "tam": "s"},
{"texto": "implante", "tam": "xl", "resaltado": true}]` (`tam`: s, m, l, xl; las partes
grandes van en mayúsculas; `resaltado` usa el celeste). Las palabras grandes van en Anton (condensada, con
relleno degradado, relieve 3D en azul marino y sombra) y las líneas pequeñas en Poppins cursiva
(`assets/fuentes`, licencia OFL). La palabra `resaltado` usa el degradado del acento. Sin etiquetas ni subtítulos: la
portada solo lleva el título y al doctor presentándose en grande.

Celdas de `bento`: `{"titulo", "texto", "cifra", "icono", "ancho": 1|2, "alto": 1|2, "tono": 0–4}`.
`tono` elige el azul de la paleta (0 = celeste muy claro … 4 = azul marino); sin `tono` se
alternan solos. Ejemplo: `{"cifra": "2×", "texto": "más riesgo si fumas", "ancho": 1, "alto": 2, "tono": 4}`.

## Casos clínicos y vídeos explicativos con esquemas (estilo Visualait)

Cuando el usuario pida analizar el caso de un paciente con sus fotos (situación inicial,
plan, antes/después) o un vídeo explicativo con dibujos animados de líneas blancas sobre
fondo azul, **no uses `render.py`**: sigue `references/estilo-casos-clinicos.md` y parte de
los scripts de `scripts/casos/` (ejemplo explicativo completo: `explicativo_perdida_hueso.py`).

## Testimonios de pacientes

Para testimonios (reacción del paciente, opinión del tratamiento) usa el estilo validado
«Testimonio editorial»: `references/estilo-testimonios.md`, con `scripts/casos/reel_paz.py` como
implementación de referencia y el final de marca «Esencia» (`final_novalis_esencia.py`).

## Estilo visual

- **Bento grid**: tarjetas en rejilla de 2 columnas con tamaños distintos (`punto`, `lista`,
  `dato`, `bento`); la altura de fila se ajusta al contenido.
- **Paleta azul** de 5 saturaciones en `paleta_azules` (`marca.json`).
- **Glassmorphism**: las tarjetas desenfocan en tiempo real el fondo que tienen detrás,
  con tinte translúcido, reflejo y borde de luz.
- **Neumorfismo**: botones, etiquetas, números e iconos con sombra clara arriba-izquierda y
  oscura abajo-derecha.
- **Apertura documental** (portada): silueta recortada del doctor, sin fondo, grande en el
  lateral izquierdo (`presentador.silueta` en `marca.json`, PNG transparente) sobre un disco
  azul degradado con un aro fino; sube desde abajo con zoom lento (Ken Burns) y se funde con el
  fondo por abajo y por la derecha. Títulos grandes apilados de arriba abajo en el lateral
  derecho (cada línea de `titulo_partes` se ajusta al ancho de la columna: usa palabras cortas,
  p. ej. "5" / "cuidados" / "clave tras tu" / "implante"). Subtítulos en bocadillo junto al
  doctor y rótulo con nombre y cargo abajo a la izquierda. Fondo azul liso (sin degradado,
  manchas, viñeta ni grano) y disco liso. Todo
  entra con parallax, sin giros. Al acabar la presentación la silueta baja y se desvanece y
  aparece la miniatura circular fija.
- **Color y ritmo**: cada escena tiene su propio azul de fondo (`fondos` en `marca.json`) y un
  color de acento que rota (`acentos`: ámbar, coral, menta, lavanda). El acento colorea la
  barra de progreso, las palabras destacadas, los números, los iconos, el botón final, una
  celda de cada bento (`"tono": "a"`) y la palabra que se está diciendo en los subtítulos
  (efecto karaoke). Chispas de color flotan en el fondo (excepto en la apertura).
- **Transiciones** entre escenas, rotando: empuje lateral con franja de color, círculo que se
  abre, barrido diagonal y zoom. Las tarjetas entran con un pequeño rebote.
- **Conectores** cortos del título de portada ("o", "vs", "y") van como letra sola, sin fondo,
  centrada entre las dos palabras que unen (con `"insignia": true` se dibujan en una insignia
  redonda de color).
- **Freeze sticker** (apertura): si `presentador.sticker` apunta a un recorte PNG sin
  difuminar, el doctor aparece como pegatina (borde blanco grueso, sombra, inclinado -3°) con
  destello blanco, sacudida breve y rebote. Las líneas del título se "dibujan" de izquierda a
  derecha con una barra de color. Pegatinas de producto en la portada:
  `"stickers": [{"imagen": "foto.png", "cx": 175, "cy": 555, "alto": 440, "giro": -13,
  "palabra": "eléctrico"}]` (PNG recortado junto al guion; salta cuando el doctor dice esa
  palabra). Usa fotos propias o con licencia CC0 / dominio público / CC BY (no CC BY-SA) y
  anota los créditos en `CREDITOS.md` y en el texto del post.
- **Visuales animados por escena** (`scripts/visuales.py`), con la clave `"visual"` de cada
  escena: `imagen` (foto en marco con zoom lento y etiquetas que saltan; `"posicion": "arriba"`
  la coloca bajo el título), `sticker` (foto recortada en pegatina con balanceo), `presion`
  (cepillo vibrando con rayos de presión y aviso parpadeante), `temporizador` (reloj digital
  que cuenta hasta `"hasta"` segundos con barra de progreso y check), `premio` (producto con
  medalla Nº1, destellos y confeti) y `emoji` (p. ej. 👍 en pegatina con destellos). El visual
  ocupa el espacio libre entre el contenido y la miniatura del doctor. `"fondo": ["#hex", "#hex"]`
  cambia el degradado de una escena.
- **Titular editorial de apertura** (`"titulo_lineas"` en la portada, sustituye a
  `titulo_partes`): líneas a todo el ancho, muy juntas, arriba, alternando
  `"estilo": "condensada"` (Anton, blanco), `"ancha"` (Archivo Black, color de acento con
  `"resaltado": true`) y `"etiqueta"` (Space Mono sobre barra de color). Cada línea entra
  desenfocada y se enfoca justo cuando el doctor dice su `"palabra"`. Con este estilo, las
  pegatinas de producto van a la derecha del doctor (p. ej. `cx` 740 y 930, `cy` 900).
  El mismo estilo se aplica automáticamente a los títulos de todas las escenas: `"N. Texto *clave*"`
  genera la etiqueta «CONSEJO N», la línea condensada y la palabra clave en letra ancha.
- **Cierre con cita por WhatsApp**: en la escena `cierre`, `"telefono": {"numero": "681 366 800",
  "pregunta": "¿Quieres una cita personal?", "texto": "Llámanos o escríbenos al",
  "mensaje": "¡Hola! Quiero pedir una cita."}` muestra a la izquierda la pregunta y el número
  (sincronizados con la voz) y a la derecha un móvil con un chat de la clínica: indicador de
  «escribiendo…», mensaje entrante, tarjeta con el número y botón verde de WhatsApp que late.
  `"acento"` y `"fondo"` fijan los colores de cualquier escena (p. ej. lavanda sobre azul real).
- **Logo**: pequeño, en una pastilla neumórfica que recorre la barra de progreso superior de
  izquierda a derecha a lo largo del vídeo.

Iconos: `diente`, `implante`, `alineador`, `sonrisa`, `cepillo`, `check`, `alerta`, `reloj`,
`calendario`, `estrella`, `pregunta`, `comida`, `escudo`.

## Marca e intro

Intro opcional (desactivada): el logo neón (`assets/logo-neon.jpg`) se «enciende» sobre negro.
Para activarla, pon en `marca.json` `"intro": {"imagen": "logo-neon.jpg", "duracion": 2.0}`.

`assets/marca.json` define nombre, lema, colores, logo (PNG con transparencia en `assets/`),
fuentes, CTA, contacto, aviso legal, voz y música. Si el usuario aporta su logo o colores
corporativos, actualízalo ahí; no lo cambies por vídeo salvo petición.

## Requisitos

Python 3.9+, `pip install pillow edge-tts`, y `ffmpeg` en el PATH. Un vídeo de 60 s tarda
~30 s en renderizar.

## Estilo de edición aprobado (referencia: reel «¿Cepillo manual o eléctrico?»)

Es el estilo de todos los reels nuevos; viene activado por defecto en `marca.json`:

- **Ritmo ágil**: voz de ElevenLabs (Martín 5) acelerada sin cambiar el tono (`tempo_voz` 1.15
  en `marca.json`, o `"duracion_objetivo": 79` en el guion para ajustar el tempo y llegar a esa
  duración) y pausas cortas entre escenas (`pausas`: 0,2 s antes y 0,3 s después de hablar).
- **Sin música de fondo.** Silencios limpios entre frases.
- **Efectos de sonido sintetizados** (`scripts/sfx.py`, sin derechos de terceros), colocados
  automáticamente según lo que pasa en pantalla:
  - destello «flash» al aparecer el doctor en pegatina;
  - «pop» al saltar cada pegatina, imagen o emoji;
  - «whoosh» + «ding» agudo en cada cambio de escena;
  - vibración suave en el visual `presion`;
  - campanilla sostenida al aparecer la medalla del visual `premio`;
  - «blip» al completar el temporizador y al llegar el mensaje del móvil;
  - doble campana en «Pero recuerda…» y en el cierre;
  - vibración de teléfono cuando aparece el botón de WhatsApp.
  Volumen con `volumen_efectos` (0.7); se desactivan con `"efectos_sonido": false`.
- Mezcla final normalizada a −14 LUFS, AAC 192 kbps, 48 kHz.
