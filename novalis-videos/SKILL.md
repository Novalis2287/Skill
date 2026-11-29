---
name: novalis-videos
description: Crea vídeos educativos verticales (9:16, Reels/TikTok/Shorts) para los pacientes de la clínica dental Novalis — implantología, ortodoncia invisible y estética dental. Convierte un tema en guion revisado, renderiza el MP4 con subtítulos (y voz opcional), y redacta el texto de la publicación. Úsalo cuando pidan un vídeo, reel, short, contenido educativo o ideas de temas para pacientes de Novalis.
---

# Vídeos educativos para pacientes de Novalis

Produce vídeos verticales de 30–60 s que explican a los pacientes un tema dental de forma
clara, honesta y conforme a la normativa de publicidad sanitaria.

## Flujo de trabajo

1. **Tema.** Si el usuario no trae uno, propón 5–10 de `references/temas.md`, adaptados a
   la época o campaña si la mencionan. Confirma el tema, el público (paciente potencial vs.
   paciente ya en tratamiento) y el objetivo del vídeo.
2. **Guion.** Lee `references/guion.md` y escribe el guion JSON (formato abajo) en
   `videos/<slug>/guion.json`. Toma `ejemplos/cuidados-tras-implante.json` como modelo.
3. **Revisión de cumplimiento.** Repasa el guion con la lista de `references/normativa.md`.
   Señala al usuario cualquier afirmación clínica que el equipo médico deba validar
   (cifras, plazos, indicaciones). Nunca inventes estadísticas: si usas una escena `dato`,
   pide la fuente o elimínala.
4. **Vista previa.** `python scripts/render.py videos/<slug>/guion.json -o videos/<slug> --preview`
   genera un PNG por escena. Revísalos (texto cortado, solapes) y enséñalos al usuario.
5. **Render.** `python scripts/render.py videos/<slug>/guion.json -o videos/<slug> [--voz]`
   - `--voz` usa voz neural gratuita (edge-tts, requiere internet). Voces recomendadas:
     `es-ES-ElviraNeural` (femenina, por defecto), `es-ES-AlvaroNeural` (masculina).
     Si no hay conexión, el vídeo sale solo con subtítulos (válido: la mayoría lo ve sin sonido).
   - Voz propia: añade `"audio": "voz1.mp3"` a cada escena (ruta relativa al guion); la
     duración de la escena se ajusta a la grabación.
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
| `portada` | `titulo`, `subtitulo`, `etiqueta`, `icono` | gancho, siempre la primera |
| `punto` | `numero`, `titulo`, `texto`, `icono` | un consejo o idea |
| `lista` | `titulo`, `items` (≤ 5), `icono_items` | pasos o señales; aparecen en secuencia |
| `mito` | `mito`, `realidad` | desmentir una creencia |
| `dato` | `cifra`, `texto`, `fuente` | una cifra con fuente verificable |
| `cierre` | `titulo`, `cta`, `contacto`, `icono` | llamada a la acción + aviso legal, siempre la última |

Iconos: `diente`, `implante`, `alineador`, `sonrisa`, `cepillo`, `check`, `alerta`, `reloj`,
`calendario`, `estrella`, `pregunta`, `comida`, `escudo`.

## Marca

`assets/marca.json` define nombre, lema, colores, logo (PNG con transparencia en `assets/`),
fuentes, CTA, contacto, aviso legal, voz y música. Si el usuario aporta su logo o colores
corporativos, actualízalo ahí; no lo cambies por vídeo salvo petición.

## Requisitos

Python 3.9+, `pip install pillow edge-tts`, y `ffmpeg` en el PATH. Un vídeo de 60 s tarda
~30 s en renderizar.
