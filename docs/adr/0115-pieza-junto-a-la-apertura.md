# 115. Portada: la noticia que sobra, en un recuadro junto a la apertura

Fecha: 2026-12-03 · Estado: aceptado

## Contexto

El número del 03-12-2026, un jueves, traía cinco piezas del día. Sin columna de opinión (miércoles) ni resumen de
la semana (lunes), la apertura iba sola a todo el ancho, y las cuatro destacadas se repartían, por la regla de no
dejar ninguna sola en una fila (ADR 0045), en dos filas de dos, con dibujos de media página. En la vista previa
de las 5:00 Juanjo escribió: «la maquetacion de hoy del diario es muy mala, por que hay una noticia por fila?».

Esa madrugada se probaron, con prisa antes de las 6:50, varias formas: la pieza de más junto a la apertura sin
recuadro («quedan huecos y desordenado»), filas asimétricas con una columna del doble de ancho, con y sin zigzag,
con el dibujo de la ancha encima, debajo o a su derecha (ninguna le convenció: «en realidad no me gusta
ninguna»). Al final enseñó la portada de un lunes, con el resumen de la semana en un recuadro junto a la apertura
y debajo una fila de tres, y dijo: «hazlo asi».

## Decisión

1. **La noticia que sobra, en un recuadro junto a la apertura.** En `cuerpo_portada`, si al lado de la apertura
   no hay anuncio (columna o resumen) y las destacadas dejan una de más (1, 4, 7…), esa pieza va en el sitio del
   anuncio, con la misma caja que el del resumen de la semana (`anuncio_pieza()`, `opinion-anuncio
   pieza-anuncio`): fondo gris, filete del color de su sección, sección y fecha, titular, entradilla y su dibujo
   debajo. Debajo quedan filas de tres iguales. Vale para la portada y para la página de un número, que se
   componen igual. Por debajo de 64rem el recuadro pasa debajo de la apertura, como los otros anuncios.
2. **La revisión de maqueta compara solo dibujos de una misma fila de verdad.** `maqueta-pagina.js` agrupa los
   dibujos por la altura a la que empiezan antes de compararlos: el de la apertura, debajo de su titular, no se
   compara con el del recuadro de al lado.

Las filas asimétricas se quitaron: no queda nada de ellas en el código.

## Pendiente

Juanjo quiere repensar la portada con calma (agenda, #69): llevarle propuestas con capturas a partir de portadas
de diarios reales.
