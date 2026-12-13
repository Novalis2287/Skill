# Pérdida de hueso tras extraer una pieza — guion, voz y validación

Vídeo explicativo sin paciente, estilo «casos clínicos» (línea Visualait, ver
`references/estilo-casos-clinicos.md`). 1080×1920, 30 fps, ~138 s con tiempos estimados.
No usa fotos de pacientes.

Montaje: `scripts/casos/explicativo_perdida_hueso.py` (todo en un script: guion, tiempos,
esquemas, subtítulos, cierre, portada y voz).

## Estructura

| Sección (título) | Qué se ve | Voz |
|---|---|---|
| PÉRDIDA DE HUESO (0:00–0:27) | Pantalla partida. Arriba, los 3 perfiles se transforman con la mandíbula dibujada que se reduce en ámbar y la cota del tercio inferior; pastillas FALTA UNA PIEZA → SIN DIENTES → DENTADURA DE QUITA Y PON; «Caso avanzado · imagen ilustrativa». Abajo, el doctor sobre el gabinete difuminado. Zoom a la mandíbula como puente. | ¿Por qué el rostro de algunas personas cambia de esta manera? Este aspecto envejecido tiene una causa muy concreta, y en muchos casos se puede evitar. Soy el doctor Martín Aguirre. Esto ocurre, sobre todo, cuando se extraen los dientes y se sustituyen por dentaduras postizas de quita y pon. ¿Cuál es la causa? ¿Y cómo se puede evitar? |
| EL DIENTE Y SU HUESO (0:27–0:40) | Esquema sano: hueso, encía, molares arriba y abajo. Etiquetas HUESO, RAÍZ, ENCÍA. Ondas ámbar de ESTÍMULO. | Todo empieza en el hueso. Cada diente está sujeto al hueso por su raíz. Al masticar, la raíz transmite fuerza al hueso, y ese estímulo es lo que lo mantiene. |
| LA EXTRACCIÓN (0:40–0:46) | Sale el molar inferior; alveolo vacío. ① SIN ESTÍMULO. | Cuando se extrae una pieza y no se repone, ese hueso deja de recibir estímulo. |
| EL HUESO SE REABSORBE (0:47–0:56) | La cresta baja; nivel original discontinuo y cota ámbar. ② EL HUESO SE REABSORBE. | Y poco a poco se reabsorbe: pierde altura y anchura. Los cambios suelen ser más rápidos en los primeros meses. |
| LOS DIENTES SE MUEVEN (0:56–1:03) | Vecinos inclinados y MOLAR SUPERIOR que baja. ③ LOS DIENTES SE MUEVEN. | Además, los dientes vecinos se inclinan hacia el hueco, y el molar superior puede ir bajando. |
| LAS CONSECUENCIAS (1:04–1:14) | Mordida irregular ④; implante que no cabe y zona de INJERTO ⑤. | Con el tiempo, la mordida se desajusta. Y si más adelante quieres un implante, puede faltar hueso y hacer falta un injerto. |
| ATROFIA DE LOS MAXILARES (1:14–1:38) | Vista lateral de maxilar, mandíbula, ATM y perfil. Los dientes desaparecen; las crestas se reabsorben (maxilar hacia arriba, mandíbula hacia abajo, hueso perdido en ámbar); aparecen las dentaduras de quita y pon con flechas de presión; la mandíbula cierra, los labios se hunden y la cota CARA MÁS CORTA se acorta. Leyenda: SIN DIENTES · MAXILARES ATROFIADOS · DENTADURA DE QUITA Y PON · CARA MÁS CORTA. | Y cuando se pierden todos los dientes, pasa lo mismo en toda la boca: los maxilares se van atrofiando, arriba y abajo. Con una dentadura de quita y pon, que presiona sobre la encía, esa pérdida se acelera. La boca se cierra más, los labios pierden apoyo y la cara se acorta: es el cambio que veías al principio. |
| ¿CÓMO SE EVITA? (1:39–2:05) | Implante con corona y estímulo; luego dentadura de quita y pon apoyada en la encía, con presión, y el hueso baja. Leyenda: REPONER A TIEMPO · DIENTES O IMPLANTES · DENTADURA DE QUITA Y PON · VALORACIÓN INDIVIDUAL. | ¿Y cómo se evita? Reponiendo la pieza a tiempo, para que los dientes no se muevan. Porque el hueso solo se mantiene si recibe la fuerza al masticar: con tus propios dientes o con implantes, que la transmiten como la raíz. En cambio, las dentaduras de quita y pon no lo estimulan y aceleran su pérdida. Cada caso es diferente: lo valoramos contigo. |
| Cierre (2:06–2:18) | Logo blanco, pregunta, 681 · 366 · 800 en Anton ámbar, aviso legal. | ¿Te gustaría ver cómo podría cambiar tu sonrisa? Llámanos al seis, ocho, uno, tres, seis, seis, ocho, cero, cero. |

## Texto para ElevenLabs (un solo audio)

En `texto-elevenlabs.txt` (se regenera con `--texto-voz`). Voz «Martín 5» de `assets/marca.json`.

## Flujo

1. **Ahora:** montaje con tiempos estimados (~14 caracteres/s) y subtítulos, sin voz.
2. Tras la validación clínica: `python3 scripts/casos/explicativo_perdida_hueso.py --voz`
   (un único audio con marcas por carácter → `tiempos.json` + `voz.wav` a −14 LUFS).
3. `python3 scripts/casos/explicativo_perdida_hueso.py --todo` vuelve a montar: cada sección,
   anotación y subtítulo pasa a seguir la voz real, y el MP4 lleva el audio.

## Validación clínica antes de publicar

**Confirmado por el doctor:**

- [x] El hueso solo se mantiene con el estímulo de la masticación, con dientes propios o con implantes; las dentaduras removibles aceleran su pérdida.
- [x] Al perder un molar, el molar superior antagonista baja (cae) hacia el hueco. El resto de la explicación de los movimientos es correcta.

**Pendiente de confirmar:**

- [ ] «Este aspecto envejecido tiene una causa muy concreta, y en muchos casos se puede evitar» y «esto ocurre, sobre todo, cuando se extraen los dientes y se sustituyen por dentaduras postizas de quita y pon».
- [ ] Atrofia de los maxilares: el maxilar se reabsorbe hacia arriba y la mandíbula hacia abajo; la boca se cierra más, los labios pierden apoyo y la cara se acorta (esquema lateral ilustrativo).
- [ ] «Al masticar, la raíz transmite fuerza al hueso, y ese estímulo es lo que lo mantiene».
- [ ] «Pierde altura y anchura» y «los cambios suelen ser más rápidos en los primeros meses» (no se da ninguna cifra en el vídeo).
- [ ] «La mordida se desajusta» y «puede faltar hueso y hacer falta un injerto».
- [ ] Mandíbula dibujada sobre el perfil (con dientes / sin dientes): contorno ilustrativo, no anatómico.
- [ ] Esquemas: proporciones de raíces, encía, cresta y dentadura removible son ilustrativas.
- [ ] Imagen de los 3 perfiles: licencia de uso y versión en alta resolución.

Normativa (`references/normativa.md`): sin cifras, sin promesas, lenguaje condicional,
aviso legal en el cierre y en el texto de la publicación. Sin pacientes: no hace falta
consentimiento. La imagen de los perfiles y los renders de simulación están fuera del repositorio
hasta confirmar sus derechos.
