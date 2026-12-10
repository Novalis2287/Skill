# Pérdida de hueso tras extraer una pieza — guion, voz y validación

Vídeo explicativo sin paciente, estilo «casos clínicos» (línea Visualait, ver
`references/estilo-casos-clinicos.md`). 1080×1920, 30 fps, ~102 s con tiempos estimados.
No usa fotos de pacientes.

Montaje: `scripts/casos/explicativo_perdida_hueso.py` (todo en un script: guion, tiempos,
esquemas, subtítulos, cierre, portada y voz).

## Estructura

| Sección (título) | Qué se ve | Voz |
|---|---|---|
| PÉRDIDA DE HUESO | Pantalla partida. Arriba, los 3 perfiles se transforman (morphing) con la mandíbula dibujada que se reduce en ámbar y la cota del tercio inferior; pastillas FALTA UNA PIEZA → FALTAN VARIAS → SIN DIENTES; «Caso avanzado · imagen ilustrativa». Abajo, el doctor sobre el gabinete difuminado. Zoom a la mandíbula como puente. | ¿Sabías que perder dientes puede cambiar la forma de tu cara? Las arrugas son cosa de la edad. Esto no: es el hueso que se pierde cuando faltan dientes. Soy el doctor Martín Aguirre y te explico por qué. |
| EL DIENTE Y SU HUESO | Esquema sano: hueso, encía, 3 molares arriba y abajo con raíces. Etiquetas HUESO, RAÍZ, ENCÍA. Flechas y ondas ámbar de ESTÍMULO al masticar. | Todo empieza en el hueso. Cada diente está sujeto al hueso por su raíz. Al masticar, la raíz transmite fuerza al hueso, y ese estímulo es lo que lo mantiene. |
| LA EXTRACCIÓN | La muela central sube y desaparece; queda el alveolo discontinuo. Cadena: ① SIN ESTÍMULO. | Cuando se extrae una pieza y no se repone, ese hueso deja de recibir estímulo. |
| EL HUESO SE REABSORBE | La cresta baja despacio; línea discontinua del nivel original y cota ámbar. ② EL HUESO SE REABSORBE. | Y poco a poco se reabsorbe: pierde altura y anchura. Los cambios suelen ser más rápidos en los primeros meses. |
| LOS DIENTES SE MUEVEN | Vecinos se inclinan hacia el hueco y el molar superior baja (en ámbar, con su posición original discontinua y etiqueta MOLAR SUPERIOR). ③ LOS DIENTES SE MUEVEN. | Además, los dientes vecinos se inclinan hacia el hueco, y el molar superior puede ir bajando. |
| LAS CONSECUENCIAS | Plano oclusal de referencia discontinuo + polilínea ámbar irregular ④. Implante discontinuo que no cabe y zona de injerto ámbar ⑤. | Con el tiempo, la mordida se desajusta. Y si más adelante quieres un implante, puede faltar hueso y hacer falta un injerto. |
| ¿QUÉ PODEMOS HACER? | Implante (ámbar) con corona y estímulo que vuelve al hueso; después, el implante se cambia por una dentadura removible apoyada en la encía, con flechas de presión, y el hueso baja. Leyenda: REPONER A TIEMPO · DIENTES O IMPLANTES · DENTADURA REMOVIBLE · VALORACIÓN INDIVIDUAL. | Reponer la pieza a tiempo ayuda a que los dientes no se muevan. Pero el hueso solo se mantiene si recibe la fuerza al masticar: con tus propios dientes o con implantes, que la transmiten como la raíz. En cambio, las dentaduras removibles no lo estimulan y aceleran su pérdida. Cada caso es diferente: lo valoramos contigo. |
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

**Confirmado por el doctor:**

- [x] El hueso solo se mantiene con el estímulo de la masticación, con dientes propios o con implantes; las dentaduras removibles aceleran su pérdida.
- [x] Al perder un molar, el molar superior antagonista baja (cae) hacia el hueco. El resto de la explicación de los movimientos es correcta.

**Pendiente de confirmar:**

- [ ] «Las arrugas son cosa de la edad. Esto no: es el hueso que se pierde cuando faltan dientes» (se refiere a este cambio concreto del perfil, no a todo el envejecimiento facial).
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
