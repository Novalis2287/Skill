# Pérdida de hueso tras extraer una pieza — guion, voz y validación

Vídeo explicativo sin paciente, estilo «casos clínicos» (línea Visualait, ver
`references/estilo-casos-clinicos.md`). 1080×1920, 30 fps, ~94 s con tiempos estimados.
No usa fotos de pacientes.

Montaje: `scripts/casos/explicativo_perdida_hueso.py` (todo en un script: guion, tiempos,
esquemas, subtítulos, cierre, portada y voz).

## Estructura

| Sección (título) | Qué se ve | Voz |
|---|---|---|
| PÉRDIDA DE HUESO | Adelanto: el esquema tal y como queda años después (hueco, hueso hundido, dientes inclinados) con anillo ámbar y etiqueta «HUESO PERDIDO». Pastilla «SI NO SE REPONE LA PIEZA» → «DR. MARTÍN AGUIRRE». | ¿Te han sacado una muela y no la has repuesto? Esto es lo que suele pasarle a tu hueso. Soy el doctor Martín Aguirre y te lo explico paso a paso. |
| EL DIENTE Y SU HUESO | Esquema sano: hueso, encía, 3 molares arriba y abajo con raíces. Etiquetas HUESO, RAÍZ, ENCÍA. Flechas y ondas ámbar de ESTÍMULO al masticar. | Cada diente está sujeto al hueso por su raíz. Al masticar, la raíz transmite fuerza al hueso, y ese estímulo es lo que lo mantiene. |
| LA EXTRACCIÓN | La muela central sube y desaparece; queda el alveolo discontinuo. Cadena: ① SIN ESTÍMULO. | Cuando se extrae una pieza y no se repone, ese hueso deja de recibir estímulo. |
| EL HUESO SE REABSORBE | La cresta baja despacio; línea discontinua del nivel original y cota ámbar. ② EL HUESO SE REABSORBE. | Y poco a poco se reabsorbe: pierde altura y anchura. Los cambios suelen ser más rápidos en los primeros meses. |
| LOS DIENTES SE MUEVEN | Vecinos se inclinan hacia el hueco y la muela de enfrente baja (en ámbar, con su posición original discontinua). ③ LOS DIENTES SE MUEVEN. | Además, los dientes vecinos se inclinan hacia el hueco, y el de enfrente puede ir bajando. |
| LAS CONSECUENCIAS | Plano oclusal de referencia discontinuo + polilínea ámbar irregular ④. Implante discontinuo que no cabe y zona de injerto ámbar ⑤. | Con el tiempo, la mordida se desajusta. Y si más adelante quieres un implante, puede faltar hueso y hacer falta un injerto. |
| CUANDO FALTAN VARIAS PIEZAS | Perfil facial con tercios discontinuos: la mandíbula sube y avanza, los labios se hunden, el tercio inferior (cota ámbar) se acorta. «Esquema ilustrativo». | Cuando faltan varias piezas, la cara pierde soporte: los labios se hunden y el tercio inferior se acorta. |
| ¿QUÉ PODEMOS HACER? | Esquema sano con implante (ámbar) y corona en el hueco; el estímulo vuelve al hueso. Leyenda: REPONER A TIEMPO · IMPLANTE · VALORACIÓN INDIVIDUAL. | Reponer la pieza a tiempo ayuda a que los dientes no se muevan. Y un implante, además, ayuda a conservar el hueso, porque vuelve a transmitirle la fuerza, como la raíz. Cada caso es diferente: lo valoramos contigo. |
| Cierre | Logo blanco, pregunta, 681 · 366 · 800 en Anton ámbar (de tres en tres, con zoom y segundo pulso), aviso legal. | ¿Te gustaría ver cómo podría cambiar tu sonrisa? Llámanos al seis, ocho, uno, tres, seis, seis, ocho, cero, cero. |

## Texto para ElevenLabs (un solo audio)

En `texto-elevenlabs.txt` (se regenera con `--texto-voz`). Voz «Martín 5» de `assets/marca.json`.

## Flujo

1. **Ahora:** montaje con tiempos estimados (~14 caracteres/s) y subtítulos, sin voz.
2. Tras la validación clínica: `python3 scripts/casos/explicativo_perdida_hueso.py --voz`
   (un único audio con marcas por carácter → `tiempos.json` + `voz.wav` a −14 LUFS).
3. `python3 scripts/casos/explicativo_perdida_hueso.py --todo` vuelve a montar: cada sección,
   anotación y subtítulo pasa a seguir la voz real, y el MP4 lleva el audio.

## Validación clínica antes de publicar

El doctor debe confirmar cada frase. Nada está marcado como confirmado todavía.

- [ ] «Al masticar, la raíz transmite fuerza al hueso, y ese estímulo es lo que lo mantiene» (explicación simplificada de la reabsorción por falta de carga funcional).
- [ ] «Pierde altura y anchura» y «los cambios suelen ser más rápidos en los primeros meses» (la literatura describe la mayor reabsorción en los primeros 3–12 meses; no se da ninguna cifra en el vídeo).
- [ ] «Los dientes vecinos se inclinan hacia el hueco, y el de enfrente puede ir bajando» (migración y extrusión; no ocurre en todos los casos).
- [ ] «La mordida se desajusta».
- [ ] «Puede faltar hueso y hacer falta un injerto».
- [ ] «Cuando faltan varias piezas, la cara pierde soporte: los labios se hunden y el tercio inferior se acorta» (pérdida de dimensión vertical; dibujo exagerado para que se vea).
- [ ] «Un implante ayuda a conservar el hueso, porque vuelve a transmitirle la fuerza» (formulado como «ayuda», no como garantía).
- [ ] Esquemas: proporciones de raíces, encía y cresta son ilustrativas, no anatómicas.

Normativa (`references/normativa.md`): sin cifras, sin promesas, lenguaje condicional,
aviso legal en el cierre y en el texto de la publicación. Sin pacientes: no hace falta
consentimiento.
