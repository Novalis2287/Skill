# Estilo «Testimonio editorial» (validado con el testimonio de Paz)

Estilo de la casa para **testimonios de pacientes** (reacción al ver su antes, opinión del
tratamiento). Elegancia y limpieza ante todo: Jost, líneas finas, un acento cian, mucho aire
y nada que tape la cara. Implementación de referencia: `scripts/casos/reel_paz.py`
(funciones `gancho`, `caso`, `subtitulo`, `logo`, `ventana_antes`, `antes_despues`,
`sfx_testimonio`); final de marca: `scripts/casos/final_novalis_esencia.py` + `sonido_final.py`.

## Material y privacidad
- Vídeo, fotos, transcripción, subtítulos y `.srt` de pacientes viven en `videos/<caso>/src/`
  (gitignored). **Nunca** se suben fotos ni palabras del paciente al repositorio; el corte y los
  textos van en `src/corte.json`.
- Antes de publicar: consentimiento del paciente, normas de testimonios (RD 1907/1996, Colegio
  de Dentistas) y validación clínica de lo que diga el doctor.

## Formato y color
- 1080×1920, 30 fps, SDR BT.709 sin cambiar los colores del original: conversión a RGB y vuelta
  con matriz BT.709 exacta; al final, remux sin átomo `colr`.
- **≤ 20 MB** (x264 a dos pasadas; ~2350k para 60 s). Audio AAC 160k, ≈ −15 LUFS, pico −1 dBFS.
- Push-in/zoom alterno suave entre cortes (1,00 / 1,035) + unsharp ligero (original 720p).

## Paleta y tipografía
| Uso | Valor |
|---|---|
| Fuente única | **Jost** (`assets/fuentes/Jost.ttf`, pesos Light / Regular / Medium) |
| Azul Novalis (cápsula del doctor) | `(5,139,192)` alfa 240 |
| Acento | Cian claro `(168,230,255)`: líneas finas, puntos, subrayados |
| Sombras / tinta | Azul muy oscuro `(8,28,48)`, siempre difuminada, nunca negro duro |
| Logo | `logo-azul.png` 150 px en `(46,64)`, azul profundo `(4,98,150)` con sombra suave |

## Elementos
- **Subtítulos (paciente):** Jost Medium 68, blancos, sombra suave (blur 9, 75 %). Centrados en
  **y = 960**: justo bajo la cara, sobre la ropa oscura (no sobre el cuello ni la cara). Grupos de
  2–3 palabras. Entrada: suben 10 px y pasan de desenfocado a nítido en 0,18 s.
- **Subtítulos (doctor):** Jost Medium 54, **blancos sobre rectángulo azul Novalis sin esquinas
  redondeadas** (alto 86, sombra suave debajo), misma altura que los del paciente.
- **Título del gancho** (solo los primeros **3,2 s**), en y ≈ 1150, sobre la ropa y cerca de la
  cara (nunca arriba sobre la pared clara): etiqueta `TESTIMONIO` (Jost Regular 28, tracking 9,
  cian) + línea cian de 52 px + título en dos líneas (Medium 62 / Light 62). Entra por ranuras con
  el tracking cerrándose.
- **Etiqueta de caso** (p. ej. `CASO DE ALTA COMPLEJIDAD`): Jost Regular 32, tracking 8, punto
  cian delante, dentro de una cápsula de vidrio oscuro (fondo difuminado + tinta 55 %, borde
  blanco 2 px al 27 %); revelado con máscara de izquierda a derecha.
- **Logo:** fijo arriba a la izquierda. Desde el segundo 8, **cada 8 s** las letras NOVALIS se
  borran (derecha→izquierda, 0,5 s), quedan solo los corchetes 0,8 s y vuelven (0,6 s).
- **Foto del antes durante la charla:** cuadrado grande con el **rostro completo** (las fotos son
  1:1; nunca recortarlas en apaisado), caja `(210,1035,870,1695)`, radio 24, borde blanco 2 px,
  sombra amplia, etiqueta `ANTES` abajo dentro (Jost Regular 30, tracking 9) con subrayado cian.
  Puede fundir a la foto de la sonrisa cuando el paciente hable de los dientes.
- **Cierre antes | después:** dos cuadrados grandes `(40,1040,527,1527)` y `(553,1040,1040,1527)`.
  El vídeo de fondo **no se oscurece ni se desenfoca**. Sale el ANTES; el panel derecho es una
  tarjeta blanca limpia que una **línea de luz cian** recorre descubriendo el DESPUÉS (0,9 s). Las
  caras se ven ~4,5 s y luego ambas funden a las sonrisas (~3 s más). Las fotos intraorales se
  recortan sin bandas blancas.
- **Cola:** alargar el último plano ~3,5 s con el paciente en silencio (boca cerrada, sin voz,
  sin subtítulos) para que se vea bien el antes/después.
- **Final de marca «Esencia»** (5,6 s) tras un fundido de 0,25 s.

## Sonido
Efectos sintetizados (`sonido_final.py`), muy por debajo de la voz, con reverb corta:
soplo + tono limpio en el título, toque en la etiqueta del caso, soplo al entrar y salir la foto
del antes, destello con la línea cian, tono al descubrir el después, soplo suave al pasar a las
sonrisas y un pad suave (Emaj9) en la cola. **Nada** en los subtítulos ni en el logo.

## Flujo de trabajo
1. Transcripción palabra a palabra y corte en `src/corte.json` (tramos + subtítulos, el doctor
   marcado con `"D"`).
2. Fotogramas de prueba (`--ver t1 t2 …`) y enseñarlos como imagen antes de renderizar.
3. Render completo, comprobar decodificación, ausencia de `colr`, tamaño ≤ 20 MB y sonoridad.
