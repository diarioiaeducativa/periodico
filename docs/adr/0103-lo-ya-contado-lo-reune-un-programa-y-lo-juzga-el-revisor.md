# 103. Lo ya contado lo reúne un programa y lo juzga el revisor, y un programa comprueba su repaso

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

El revisor de la redacción (`encargos/pasos/1-repaso.md`, ADR 0001) tenía en su encargo una lista de comprobaciones:
abrir cada fuente, comprobar cada mensaje, buscar si el diario ya había contado lo mismo (`mcp__diario__buscar` con
`parecidas`), si se había hablado antes en los grupos (`mcp__diario__buscar_mensajes`)… Nada comprobaba que las
hiciera. Con el número del 29-11-2026 (conversaciones del 28) acabó en 49 segundos. Abrió las fuentes y los mensajes
e hizo dos búsquedas, intentó usar la terminal (que no tiene, a propósito: ADR 0002), escribió la edición y lo dejó.
Al final dijo que no había pasado `parecidas`, `buscar_mensajes`, la identidad de una persona citada, el recuento de
los titulares ni los enlaces a lo publicado. Eso quedó en el registro y nadie lo leyó.

Juanjo preguntó por qué el revisor podía saltarse su lista. Se le propuso que un programa hiciera las búsquedas
antes, y objetó que un programa difícilmente ve el mismo tema tratado con palabras distintas. Es así: los dos
buscadores del diario (ADR 0061) comparan palabras y raíces, no significados. El revisor usaba esos mismos
buscadores, así que tampoco lo veía.

## Decisión

Juanjo aprobó el reparto el 29-11-2026 («sí, hazlo así»):

- **El programa reúne y no juzga**: `scripts/antecedentes.py reunir FECHA`, en `noche.sh` antes del revisor, deja en
  `ediciones-borrador/FECHA-antecedentes.md` lo siguiente para cada artículo y cada breve del borrador: las ocho
  piezas publicadas más parecidas, lo publicado con las mismas fuentes (direcciones normalizadas) y los mensajes
  anteriores de los grupos que se le parecen. Al final pone el titular y la entradilla de todo lo publicado en los
  últimos 60 días (unas 12.000 palabras con 215 piezas y breves). Con esa lista el revisor ve lo que los buscadores
  dejan lejos.
- **Lo más parecido, con dos buscadores juntos** (Juanjo, 29-11-2026: «creo que el buscador de significados es muy
  superior»): el de palabras (`buscar.py`, que acierta con nombres, productos y direcciones) y el de significados,
  que ve el mismo asunto dicho con otras palabras. Sus puestos se funden (RRF, k = 60). El de significados es el
  servicio que ya comparten los bots en el NAS (`bot-significado`, EmbeddingGemma; ADR 0012 del Bot de IA
  Educativa): el contenedor del diario está en su red (`nas/compose.yml`) y no carga otra copia del modelo. Los
  vectores de lo publicado se guardan en `cache/significado-publicado.npz` por la huella de su texto. Calcularlos
  todos lleva unos dos minutos en el NAS; cada noche solo se calculan los nuevos. Si el servicio no responde, el
  programa sigue solo con palabras y el archivo lo dice.
- **El revisor juzga**: da de cada artículo y cada breve un veredicto (nuevo, continuación o repetido, con las claves
  de lo anterior y el motivo) en `ediciones-borrador/FECHA-veredictos.json`. Va en un archivo aparte, y no en la
  edición, para que no lo copien los traductores ni lo tomen por texto publicado los comprobadores de idiomas,
  autoría y enlaces. El encargo le dice además que no tiene terminal.
- **Un programa comprueba el repaso**: `scripts/antecedentes.py comprobar FECHA SESIONES…`, justo después del
  revisor. Mira que haya un veredicto para cada artículo y cada breve que quedan, que nada siga en la edición dado
  por repetido, que las claves sean de algo publicado y que lo que es continuación enlace lo anterior. También mira
  que el revisor haya abierto con WebFetch cada fuente y cada mensaje que quedan. Esto último lo lee en su
  conversación, que `agente()` guarda con un número de sesión propio (`--session-id`). Las piezas de reserva no
  cuentan: pasaron su repaso al escribirse (ADR 0068).
- **Si falta algo, una segunda vuelta**: el encargo `1-repaso-completar` recibe la lista de lo que falta
  (`ediciones-borrador/FECHA-falta.md`) y lo completa sobre la edición. Si aun así falta, el registro lo anota como
  AVISO, que llega al reparador (ADR 0087). El número sale igual: lo que el revisor no confirmó ya lo quitó él.

## Alternativas descartadas

- **Que el programa decida qué está repetido**: con buscadores de palabras se le escaparía lo mismo dicho de otra
  forma, y quitaría piezas solo por compartir nombres.
- **Solo el buscador de significados**: pierde lo que solo comparte un nombre (Umami y Trama quedaban en el puesto
  53) y los dos juntos aciertan más (ver «Cómo se validó»).
- **Otra copia del modelo para el diario**: no hace falta; el servicio compartido ya está en marcha.
- **Fiarse de lo que el revisor dice al acabar**: lo dijo el 29-11 y no sirvió de nada.

## Cómo se validó

- `reunir` con el borrador del 28-11: dos artículos y 215 publicados en 60 días, en poco más de un segundo. La lista
  lleva «pieza:2026-11-10/edugems-eduprompts» (los Gems), que la búsqueda por palabras no ponía entre las seis más
  parecidas al artículo de las skills.
- `comprobar` con la conversación real del revisor de esa noche y veredictos de prueba. Detecta que falten
  veredictos, una clave inventada, una continuación que no enlaza lo anterior, un artículo repetido que sigue en la
  edición y fuentes y mensajes sin abrir. Con todo en orden, sale con 0.
- Una noche de prueba en una copia dentro del contenedor, con el borrador del 28-11. El revisor tardó dos minutos
  (antes, 49 segundos) y dejó los dos veredictos. Dio el artículo de las skills por continuación de
  «pieza:2026-11-10/edugems-eduprompts», que vio en la lista de titulares y no en la búsqueda por palabras. La
  comprobación lo dio por completo. Después se le quitó un veredicto a propósito: la segunda vuelta lo completó en
  28 segundos, tras abrir otra vez la web y el mensaje, y la comprobación pasó.
- **Los buscadores, medidos** el 29-11-2026 con 68 casos: las 67 piezas publicadas que enlazan otra anterior, más
  la de las skills frente a los Gems. Se busca la anterior con el titular, la entradilla y el primer párrafo de la
  nueva, quitando el enlace y su texto, entre los 175 artículos publicados antes:

  | Buscador | Entre los 6 primeros | Entre los 10 | Entre los 20 | Puesto mediano |
  |---|---|---|---|---|
  | Palabras | 53 | 57 | 58 | 2 |
  | Significados | 55 | 61 | 63 | 2 |
  | Los dos juntos | 57 | 58 | 64 | 1,5 |

  El de significados encuentra cinco que el de palabras no ve (por ejemplo, la web publicada con Google AI Studio
  frente a la de Gemini en Google Sites: puesto 21 frente a 3) y pierde tres que solo comparten un nombre. Las skills
  frente a los Gems quedan en el puesto 17 con los dos juntos: sin la lista de titulares, el revisor no lo habría
  visto. Las consultas pueden sesgar a favor de las palabras: quien enlazó la anterior la buscó, en parte, por
  palabras.
