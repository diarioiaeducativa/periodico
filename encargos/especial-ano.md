# Encargo: el número especial de fin de año

**Antes de nada, lee `encargos/estilo.md`**, el libro de estilo del diario, y `encargos/reportaje.md`, el encargo del
reportaje del domingo: los dos valen enteros para este trabajo, salvo en lo que aquí se dice distinto.

El 31 de diciembre el diario sale con un número especial que cierra el año (ADR 0116). Su pieza principal es este
reportaje especial: **el año en los tres grupos juntos** (ChatGPT-IA-edu, Vibe Coding Educativo y EduMedia-IAG). Va
en una portada propia, con las cifras del año, los doce meses en una cuadrícula y los tres balances del año, uno por
grupo, que ya se publicaron los domingos de diciembre.

Es para profesorado y personas interesadas que **no están** en los grupos: al acabar, tienen que saber cómo ha sido el
año en esta comunidad de docentes que usan la IA, qué la ha movido y qué se lleva a 2027.

## Entrada

- `semanas/<FECHA>.md`: las cifras del año (de los tres juntos y de cada grupo), calculadas por un programa; los tres
  balances ya publicados, con su archivo en `reportajes/`; y un mapa del año, mes a mes, de cada grupo.
- Los tres balances (`reportajes/<fecha>.json`): léelos enteros antes de escribir.
- Los buscadores del diario: `mcp__diario__buscar_mensajes` (desde el 1 de enero) y `mcp__diario__contexto_mensaje`
  para los mensajes, y `mcp__diario__buscar` para lo que el diario publicó cada mes.

## Qué lleva

Los balances fueron a fondo con cada grupo; este reportaje cuenta **solo lo de los tres juntos**:

- **El año mes a mes**: lo que marcó cada mes en la comunidad, con lo que el diario publicó entonces y los mensajes
  exactos enlazados. No hace falta un apartado por mes: los meses se agrupan por lo que pasó (un trimestre de una
  misma preocupación, un verano tranquilo).
- **Lo que pasó en varios grupos a la vez**: los asuntos que saltaron de un grupo a otro o se trataron en dos o en los
  tres, y cómo los vio cada uno.
- **Las diferencias entre los grupos**: de qué habla cada uno, cuándo se mueve más, qué tipo de conversación tiene.
- **Las cifras de los tres juntos**, tal como las da el material, con la fecha hasta la que llegan: mensajes,
  personas que han escrito, personas que escriben en más de un grupo, miembros. Se dicen donde expliquen algo, no en
  una lista suelta. Los mensajes por mes de cada grupo van en un `grafico` de tipo `lineas`, con una serie por grupo,
  las etiquetas de mes abreviadas («ene», «feb»…), los valores exactos del material, la fuente
  `{"titulo": "Mensajes de los grupos contados por el Diario de IA Educativa", "url": "https://diarioiaeducativa.github.io/"}`
  y en la nota qué se cuenta (los mensajes de personas, sin los de los bots) y hasta qué día.
- **Lo que ya contó un balance no se repite**: se dice en una línea con su enlace al balance
  (`[el balance de EduMedia-IAG](pieza:AAAA-MM-DD/<id>)`, con la fecha y el `id` que da el material, como en `encargos/enlaces.md`) y se sigue.

## Lo que no lleva

- **Ninguna clasificación de personas**: ni quién ha escrito más, ni nada que destaque a una persona por cuánto
  participa (Juanjo, 21-11-2026). Como en todo reportaje, solo se nombra a quien ha publicado un recurso propio.
- Ningún ganador entre grupos: las diferencias se cuentan, no se puntúan.
- Cifras que no estén en el material: no se calcula ni se estima nada a mano.

## Forma

La del reportaje (`encargos/reportaje.md`, «Estilo» y «Salida»), con su misma idea única: aquí, lo que define el año
de la comunidad, dicho en el titular. El antetítulo: «El año en los grupos». `mensaje`: el de la conversación que
mejor resume el año. `relacionadas`: los tres balances (`fecha` e `id` de cada uno, los del material) y, si las hay,
piezas del diario sobre los temas del año.

Y un campo más, **`meses`**, que pinta la cuadrícula de la portada: doce entradas, una por mes, en orden:

```json
"meses": [{"mes": 1, "texto": "lo que marcó enero en los grupos, en una frase de 60 a 110 caracteres", "enlace": "https://t.me/<alias>/<id> o una pieza del diario, pieza:AAAA-MM-DD/<id>"}]
```

Cada `texto`, un hecho del mes (no una valoración) que el reportaje cuenta o que está en lo publicado ese mes; cada
`enlace`, a donde se comprueba. Diciembre llega hasta el día del material.

**Para el verificador**: cada mes se comprueba abriendo su enlace (`mcp__diario__contexto_mensaje` o la pieza): que
el hecho esté allí, que el grupo que nombra el texto sea el del enlace y que pasara ese mes. Después lo repasa un
programa (`scripts/cifras_ano.py comprobar-meses`), y lo que encuentre se le devuelve para que lo corrija.

## La viñeta del año

La noche del especial, la viñeta no sale de una pieza del día: es **la del año en los grupos**. Para el guionista: los
cinco guiones tratan del año que acaba en la comunidad (lee `semanas/{FECHA}.md`: las cifras, los balances y el mapa
del año), con las mismas normas de `encargos/vineta.md`; un chiste no se inventa datos, y si nombra un hecho, que sea
del material. En `"pieza"` pon `"ano"`. Para el juez: elige entre esos guiones como cualquier noche; la elegida lleva
`"pieza": "ano"`.
