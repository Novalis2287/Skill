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
- **Frase inicial (gancho):** la primera frase del paciente con impacto: Jost SemiBold 86, palabra a
  palabra (cada una sube y pasa de desenfocada a nítida, 0,09 s de desfase), la palabra clave en cian,
  sombra más marcada.
- **Subtítulos (paciente):** Jost Medium 68, blancos, sombra suave (blur 9, 75 %). Centrados en
  **y = 1010**: bajo la cara y por debajo del cuello de la camisa, sobre la ropa oscura. Grupos de
  2–3 palabras. Entrada: suben 10 px y pasan de desenfocado a nítido en 0,18 s.
- **Subtítulos (doctor):** Jost Medium 54, **blancos sobre rectángulo azul Novalis sin esquinas
  redondeadas** (alto 86, sombra suave debajo), misma altura que los del paciente.
- **Título** (solo los primeros **3,2 s**), en y ≈ 1165, bajo la frase inicial (nunca arriba sobre la
  pared clara): solo el título, p. ej. «La reacción de Paz» (Jost Medium 70), con una línea cian
  corta encima. Sin etiqueta «TESTIMONIO». Entra por ranura con el tracking cerrándose.
- **Etiqueta de caso** (p. ej. `CASO DE ALTA COMPLEJIDAD`): Jost Regular 32, tracking 8, punto
  cian delante, dentro de una cápsula de vidrio oscuro (fondo difuminado + tinta 55 %, borde
  blanco 2 px al 27 %); revelado con máscara de izquierda a derecha.
- **Logo:** fijo arriba a la izquierda. Desde el segundo 8, **cada 8 s** las letras NOVALIS se
  borran (derecha→izquierda, 0,5 s), quedan solo los corchetes 0,8 s y vuelven (0,6 s).
- **Foto del antes durante la charla:** cuadrado grande con el **rostro completo** (las fotos son
  1:1; nunca recortarlas en apaisado), caja `(210,1095,870,1755)`, radio 24, borde blanco 2 px,
  sombra amplia, etiqueta `ANTES` abajo dentro (Jost Regular 30, tracking 9) con subrayado cian.
  Puede fundir a la foto de la sonrisa cuando el paciente hable de los dientes.
- **Cierre antes | después:** solo los **dos rostros completos**, en dos cuadrados grandes
  `(40,1100,527,1587)` y `(553,1100,1040,1587)`.
  El vídeo de fondo **no se oscurece ni se desenfoca**. Sale el ANTES; el panel derecho es una
  tarjeta blanca limpia que una **línea de luz cian** recorre descubriendo el DESPUÉS (0,9 s). Sin
  fotos intraorales en el cierre: escena limpia.
- **Cola:** alargar el último plano ~2,5 s con el paciente en silencio (boca cerrada, sin voz,
  sin subtítulos) para que se vea bien el antes/después.
- **Terminar con una sonrisa:** tras el antes/después, un plano corto (~1,4 s) del paciente sonriendo
  en silencio (buscarlo en las pausas del original), y después el final de marca.
- **Final de marca «Esencia»** (5,6 s) tras un fundido de 0,25 s.

## Sonido
Efectos sintetizados (`sonido_final.py`), muy por debajo de la voz, con reverb corta:
soplo + tono limpio en el título, toque en la etiqueta del caso, soplo al entrar y salir la foto
del antes, destello con la línea cian, tono al descubrir el después, soplo suave al pasar a las
sonrisas y un pad suave (Emaj9) en la cola. **Nada** en los subtítulos ni en el logo.

**Música de fondo** (si la clínica la aporta, en `src/`): normalizada a ~ −31 LUFS, unos 17 dB
bajo la voz, con −4 dB extra mientras se habla (ducking), alargada con fundido cruzado si es más
corta que el montaje, y apagada al entrar el final de marca. Quitar ruidos al final del archivo.

## Antes/después en la tablet (validado con Julio)
Si el paciente mira el antes/después en una tablet: tarjeta grande con el ANTES; al pedir ver la
diferencia, la línea cian descubre el DESPUÉS justo antes de su reacción; si luego comenta cómo
estaba, la línea vuelve y enseña otra vez el ANTES. Cierre con ANTES | DESPUÉS de las sonrisas y
una cola en silencio del paciente mirando la tablet.

## Calidad de imagen
**Aprovechar el original tal cual**: sin zoom entre cortes, sin realce de nitidez y sin IA.
Codificación de alta calidad (CRF 13, tope 9 Mb/s, audio AAC 256 kb/s), hasta 100 MB.
Si el original llega en baja resolución, pedir el archivo sin comprimir (desde la app Archivos o
por AirDrop, no reenviado por WhatsApp).

## Flujo de trabajo
1. Transcripción palabra a palabra y corte en `src/corte.json` (tramos + subtítulos, el doctor
   marcado con `"D"`).
2. Fotogramas de prueba (`--ver t1 t2 …`) y enseñarlos como imagen antes de renderizar.
3. Render completo, comprobar decodificación, ausencia de `colr`, tamaño ≤ 100 MB y sonoridad.
