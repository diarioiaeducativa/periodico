# 115. Portada asimétrica: la pieza de más junto a la apertura y filas con una columna ancha

Fecha: 2026-12-03 · Estado: aceptado

## Contexto

El número del 03-12-2026, un jueves, traía cinco piezas del día. Sin columna de opinión (miércoles) ni resumen de
la semana (lunes), la apertura iba sola a todo el ancho, y las cuatro destacadas se repartían, por la regla de no
dejar ninguna sola en una fila (ADR 0045), en dos filas de dos, con dibujos de media página. En la vista previa
de las 5:00 Juanjo escribió: «la maquetacion de hoy del diario es muy mala, por que hay una noticia por fila?».
Al ver el primer arreglo (la pieza de más junto a la apertura y una fila de tres iguales) añadió: «está mejor
pero sigue sin gustarme, por que no haces que una noticia sea mas grande (columna más ancha) y otra mas pequeña
en la misma fila? el problema es que tanta simetria no queda bien en un diario».

## Decisión

1. **La pieza que sobra, junto a la apertura.** En `cuerpo_portada`, si al lado de la apertura no hay anuncio
   (columna o resumen) y las destacadas dejan una de más (1, 4, 7…), esa pieza va en el sitio del anuncio, con su
   dibujo, su titular y su entradilla (`destacada junto-apertura`). Vale para la portada y para la página de un
   número, que se componen igual.
2. **Filas de destacadas asimétricas.** `en_filas(..., asimetrica=True)` marca las filas de destacadas: en el
   ordenador, la primera pieza de cada fila (la más reciente o importante) va en una columna del doble de ancho
   (`2fr 1fr 1fr` o `2fr 1fr`), con el titular más grande, y la columna ancha alterna de lado: a la derecha en la
   primera fila, en zigzag con la apertura, que ocupa la izquierda. El dibujo de la ancha tiene el mismo alto que
   los de su lado (proporción 1200/340 frente a 600/340: `fr` reparte el ancho que dejan los huecos, así que la
   columna ancha mide justo dos estrechas).
3. **Solo donde cabe.** La asimetría se aplica desde 80rem y con la letra normal. Por debajo, o con cualquiera de
   las letras grandes (ADR 0113), la columna estrecha ya no deja la sección y la fecha en una línea, y las filas
   vuelven a las columnas iguales. En la tableta y el móvil no cambia nada.
4. **La revisión de maqueta compara solo dibujos de una misma fila de verdad.** `maqueta-pagina.js` agrupa los
   dibujos por la altura a la que empiezan antes de compararlos: el de la apertura, debajo de su titular, no se
   compara con el de la pieza de al lado.

## Cómo se validó

En una copia del número del 03-12 tomada del NAS, `revisar-maqueta.js` (Chromium, Firefox y WebKit; escritorio,
tableta y móvil) y `revisar-anchos.js` (nueve anchuras, Chromium y Firefox) en la portada de los cinco idiomas y
en la página del número del 02-12, también con `diario.letra` 2 y 4. Los únicos avisos que quedan ya salían sin el
cambio (la fecha de «Hace un año» y de algunas piezas compactas en euskera, y los de la letra más grande a 1100 px).

## Pendiente

Las filas de las páginas de sección (`fila-seccion`) siguen con columnas iguales: no se han tocado.
