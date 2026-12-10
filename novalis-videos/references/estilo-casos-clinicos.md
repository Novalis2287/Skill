# Estilo de edición «casos clínicos y explicativos» (línea Visualait)

Guía para replicar la edición de los vídeos de **Félix** (análisis de situación inicial) y
**Paz** (diseño de caso con antes/después). Sirve también para vídeos explicativos con
esquemas animados (p. ej. pérdida de hueso tras extracciones).

Este estilo **no usa** la miniatura del doctor ni los bocadillos de `scripts/render.py`:
es un montaje propio, fotograma a fotograma, con Python (Pillow + OpenCV) y ffmpeg.
Scripts de referencia en `scripts/casos/` (ver al final).

---

## 1. Formato

- Vertical **1080×1920, 30 fps**, MP4 H.264.
- Duración habitual 80–105 s; cada sección dura lo que su frase de voz.
- Codificación final (respeta colores en móvil y redes):
  ```
  ffmpeg -framerate 30 -i fr/f%05d.png -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
    -c:v libx264 -preset slow -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
    -color_range tv -movflags +faststart salida.mp4
  ```
- Render en paralelo por rangos de fotogramas (`--rango a b`, 4 procesos).

## 2. Identidad visual

| Elemento | Valor |
|---|---|
| Fondo | Degradado azul vertical, arriba `(108,142,180)` → abajo `(84,116,156)` |
| Líneas y anotaciones | **Blancas, finas** (3–7 px), muchas **discontinuas** |
| Acento | Ámbar `(255,193,69)` para lo importante (problema principal, mordida, cifras) |
| Títulos de sección | Space Mono Bold 30, MAYÚSCULAS, centrado arriba (y≈150). Ej.: `MOTIVO DE CONSULTA`, `LA SONRISA`, `ANÁLISIS INTRAORAL`, `PANORÁMICA INICIAL`, `PLAN DE TRATAMIENTO`, `RESULTADO FINAL` |
| Etiquetas / leyendas | Space Mono Bold 30 (título) + 23 (subtítulo en minúsculas, blanco 90 %) |
| Subtítulos de voz | M PLUS Rounded 1c Medium 40, blancos sobre pastilla azul oscuro `(30,50,85,200)` redondeada; y≈1700; ~30 caracteres por línea; fundido 0,25 s |
| Cifras grandes / teléfono | Anton Regular 120, ámbar |
| Logo | `assets/logo-blanco.png` (300 px de ancho en la tarjeta final) |
| Fuentes | `assets/fuentes/` |

Elementos gráficos recurrentes:
- **Anillos discontinuos** (elipses de trazos) alrededor de lo que se señala.
- **Insignias numeradas**: círculo azul `(52,82,128)` con borde y número blanco o ámbar.
- **Leyenda acumulativa** bajo la foto: insignia + título + subtítulo; cada punto entra
  con fundido y un pequeño desplazamiento cuando la voz lo nombra.
- **Línea de referencia** blanca discontinua + **polilínea ámbar** para planos irregulares
  (mordida, bordes incisales).
- **Etiquetas sobre la cara** (pastilla azul translúcida con línea fina hasta el punto).
- Tarjetas de foto con **esquinas redondeadas (r=28)** y un **zoom lento del 4 %** mientras se ven.
- Transiciones: fundido corto a azul (0,35 s) entre bloques; fundidos cruzados entre fotos
  alineadas.

## 3. Estructura narrativa (casos)

1. **Presentación** (cara entera): «Soy el Dr. Martín Aguirre y hoy te enseñaré…».
   Si hay resultado final: aviso «FOTO FINAL AL TERMINAR» para retener hasta el final.
2. **Motivo de consulta** (cara con tercios faciales y línea media discontinuas, arco de
   sonrisa ámbar y etiquetas).
3. **Zoom de la cara a la sonrisa** (continuo, alineando la boca) → tarjeta **LA SONRISA**
   con anotaciones numeradas.
4. **Fundido sonrisa → intraoral** (con separadores) → **ANÁLISIS INTRAORAL**.
5. **Panorámica** (si la hay) con implantes/zonas marcadas.
6. **Esquema animado explicativo** (dibujo de líneas blancas: p. ej. pérdida de dimensión
   vertical, por qué fracasan los implantes) + **cadena de causas** numerada abajo.
7. **Plan de tratamiento**: resumen de los pasos y luego **paso a paso** con un indicador
   de 5 puntos arriba, «PASO N», título y una imagen/animación por paso.
8. **Resultado final**: **deslizador antes/después** (cara entera y luego sonrisa).
   La línea **barre una sola vez** hasta dejar el «después» al descubierto, **se queda ahí**
   y se desvanece. No vuelve al centro ni oscila.
9. **Cierre**: logo, «¿Te gustaría ver cómo podría cambiar tu sonrisa?» y
   **681 366 800**, con las cifras entrando **de tres en tres** con un pequeño zoom
   (681 → 366 → 800) y un segundo pulso suave. Aviso legal pequeño abajo.

Para vídeos **explicativos sin paciente** (p. ej. pérdida de hueso tras extracción):
mantener fondo, tipografías, líneas blancas finas, acento ámbar, esquemas animados con
etiquetas en mayúsculas, cadena de causas/consecuencias numerada, subtítulos y cierre con
teléfono.

## 4. Tratamiento de las fotos (MUY IMPORTANTE)

- **Respetar los colores originales.** Las fotos de iPhone/Mac suelen venir en
  **Display P3**: convertir a sRGB con el perfil ICC antes de usarlas
  (`ImageCms.profileToProfile(..., ImageCms.createProfile('sRGB'))`). Comprobar con
  `im.info.get('icc_profile')`.
- **Respetar la calidad**: no aplicar filtros de nitidez ni retoques de color; solo
  escalar (LANCZOS) y recortar.
- **Recorte de la cara sobre el azul** (`scripts/casos/recorte_fondo.py`):
  - Las fotos «Antes/Después» de la clínica vienen sobre blanco con un título encima, a
    veces con restos grisáceos de un recorte anterior alrededor del pelo.
  - Borde **difuminado, sin línea blanca ni cortes visibles**; puntas del pelo
    descontaminadas; motas sueltas eliminadas; sombra suave detrás.
  - La ropa se funde con el azul por abajo.
  - Proteger los dientes blancos (caja de protección) para que no se tomen como fondo.
- **Cara al inicio**: empezar algo alejada y acercar **un 5 % lentamente**.
- **Intraoral**: enderezar y ampliar hasta que apenas se vean los separadores. Ojo con la
  orientación EXIF (comprobar si la imagen en bruto ya está bien).
- **Panorámicas fotografiadas de pantalla** (`scripts/casos/quitar_reflejos.py`):
  quitar los reflejos de luz (son cálidos: se reconstruye desde el canal azul restando el
  exceso R–B y se iguala la zona). Recortar la barra de la ventana.
- **Privacidad**: recortar siempre nombres completos, fechas o datos visibles. En el
  vídeo solo el nombre de pila. **No subir fotos de pacientes al repositorio.**
- Retoques estéticos (p. ej. abrir un ojo cerrado) solo si se piden, y anotarlos: esa
  foto ya no vale como registro clínico.

## 5. Anotaciones clínicas

- Basarse **solo en lo que se ve** y en lo que diga el doctor. Si algo no está claro
  (p. ej. qué implantes fracasaron), **preguntar** antes de marcarlo.
- Localizar coordenadas con una **rejilla** sobre la foto (líneas cada 100–200 px con
  números) y dibujar las capas en coordenadas de la imagen original.
- Cada observación = una capa que aparece cuando la voz la nombra.
- Diseño de sonrisa en «antes/después» simulado: solo **contornos** suaves y redondeados,
  copiados del diseño del laboratorio si existe, **sin cruzar el labio**.

## 6. Voz y sincronización

- Guion en primera persona del Dr. Aguirre, tono cercano y sin dramatizar.
- Texto para ElevenLabs: un solo audio; teléfono escrito en letras
  («seis, ocho, uno, tres, seis, seis, ocho, cero, cero»).
- Sincronizar: transcribir con faster-whisper (marcas por palabra), mapear cada sección y
  cada anotación al momento en que se dice; los subtítulos siguen la voz.
- Hasta que llegue la voz: montar con tiempos estimados y subtítulos.

## 7. Normativa y cierre

- Aviso final: «Contenido informativo. No sustituye la valoración de tu odontólogo.» /
  «Cada caso es diferente y los resultados pueden variar.»
- Antes de publicar: consentimiento firmado del paciente y validación clínica de las
  observaciones y del plan (ver `references/normativa.md`).

## 8. Portada de Instagram

- 1080×1920 con todo lo importante dentro del **recorte 4:5 central** (y 285–1635).
- Logo arriba, título en Anton («ASÍ DISEÑÉ» blanco + «EL CASO DE …» ámbar), cara partida
  antes|después con la línea y el botón del deslizador, pastillas ANTES/DESPUÉS, frase
  resumen y botón ámbar («PLAN PASO A PASO»).

## 9. Scripts de referencia (`scripts/casos/`)

| Script | Para qué |
|---|---|
| `montaje_plantilla.py` | Montaje completo del caso de Paz: cara con zoom, tarjetas anotadas, panorámica, esquema animado, plan paso a paso, deslizador antes/después y cierre con teléfono. Copiar y cambiar fotos, coordenadas, textos y tiempos. `CASO_DIR=<carpeta> python3 montaje_plantilla.py --rango 0 800` |
| `esquema_animado_ejemplo.py` | Esquema animado lateral (pérdida de dimensión vertical de Félix): buen modelo para dibujos de hueso, dientes y rotaciones con supermuestreo ×2. |
| `recorte_fondo.py` | Recorte de la cara sobre fondo blanco → PNG con alfa + versión sobre azul. `python3 recorte_fondo.py foto.png nombre [corte_y] [lado_y] [caja_protección x0,y0,x1,y1]` |
| `quitar_reflejos.py` | Quita reflejos cálidos de una radiografía fotografiada a pantalla (`<nombre>_rec.png` → `<nombre>_limpia.png`). |
