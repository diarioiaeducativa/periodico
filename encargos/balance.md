# Encargo: el balance del año de un grupo

**Antes de nada, lee `encargos/estilo.md`**, el libro de estilo del diario, y `encargos/reportaje.md`, el encargo del
reportaje del domingo: los dos valen enteros para este trabajo, salvo en lo que aquí se dice distinto.

Los tres domingos de diciembre anteriores al 31, el reportaje de la semana se sustituye por el **balance del año de un
grupo**, uno cada domingo (ADR 0108): EduMedia-IAG, Vibe Coding Educativo y ChatGPT-IA-edu, en ese orden. El 31 sale
un número especial que cuenta lo de los tres juntos; por eso cada balance va a fondo con su grupo y no compara ni
suma los otros dos.

Es para profesorado y personas interesadas que **no están** en el grupo: al acabar, tienen que saber de qué se ha
hablado allí este año, qué ha cambiado y qué queda pendiente para el siguiente.

## Entrada

- `semanas/<FECHA>.md`: las cifras del año del grupo, calculadas por un programa, y un mapa del año (las conversaciones
  que reunieron a más personas, mes a mes, con su enlace). El mapa es un punto de partida, no todo lo que pasó.
- Los buscadores del diario: `mcp__diario__buscar_mensajes` (con el grupo y `desde` el 1 de enero) para buscar lo que
  falte, y `mcp__diario__contexto_mensaje` para abrir cada conversación antes de contarla; `mcp__diario__buscar` para
  lo que el diario ya publicó sobre cada asunto.
- `reportajes-borrador/<FECHA>-tema.json`: los hilos del año que ha elegido el jefe de reportajes.

## Qué lleva

- **Los temas que más han durado**: los que han vuelto mes tras mes, no la noticia más ruidosa de un día. De cada uno,
  cómo empezó, cómo evolucionó y en qué punto está, con los mensajes exactos enlazados.
- **Cómo ha cambiado la conversación**: de qué se hablaba en enero y de qué se habla ahora, qué preocupaba antes y qué
  preocupa hoy, qué herramientas o prácticas han entrado y cuáles han dejado de salir.
- **Lo que queda abierto para el año que viene**: las preguntas sin respuesta, lo que el grupo está esperando y lo que
  se ha anunciado y no ha llegado.
- **Las cifras del año del grupo**, tal como las da `semanas/<FECHA>.md`, con la fecha hasta la que llegan («hasta el
  12 de diciembre»): mensajes, personas que han escrito, miembros, el mes más activo, la conversación con más
  respuestas y la que reunió a más personas. Se dicen en el texto donde expliquen algo (un mes muy activo, por qué),
  no en una lista suelta. Los mensajes por mes van en un `grafico` de tipo `columnas`, con los valores exactos del
  material, la fuente `{"titulo": "Mensajes del grupo <nombre> contados por el Diario de IA Educativa", "url": "https://t.me/<alias>"}`
  y en la nota qué se cuenta (los mensajes de personas, sin los de los bots) y hasta qué día.

## Lo que no lleva

- **Ninguna clasificación de personas**: ni quién ha escrito más, ni quién ha compartido más, ni nada que destaque a
  una persona por cuánto participa (Juanjo, 21-11-2026). Como en todo reportaje, solo se nombra a quien ha publicado
  un recurso propio, como crédito.
- Comparaciones con los otros dos grupos: son del número especial del 31.
- Cifras que no estén en el material: no se calcula ni se estima nada a mano.

## Fuentes externas

El balance trata del grupo, así que sus fuentes principales son los mensajes. Cuando un tema del año dependa de un
hecho de fuera (una ley, un producto, un estudio), se comprueba y se enlaza en su fuente original, como en cualquier
reportaje.

## Forma

La del reportaje (`encargos/reportaje.md`, «Estilo» y «Salida»), con su misma idea única: aquí, lo que define el año
de ese grupo, dicho en el titular. El antetítulo dice que es el balance del año («Balance de 2026»). `mensaje`: el de la
conversación que mejor resume el año. `relacionadas`: piezas del diario sobre los temas del año, si existen.
