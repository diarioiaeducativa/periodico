# 106. Los agentes de la Biblioteca y del Repositorio reciben lo ya publicado más parecido

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

Sus encargos (`encargos/biblioteca.md` y `encargos/repositorio.md`) piden enlazar lo ya publicado que esté
claramente relacionado. Para encontrarlo tenían los titulares de `publicado.txt` y las herramientas de búsqueda
(ADR 0061). En las conversaciones de la semana del 21 al 29-11-2026, los cuatro agentes de esas dos secciones
(documentalista y revisor de cada una) no hicieron ninguna búsqueda en 20 sesiones. El artículo del 25-11 sobre el
marco de competencias en IA de la OCDE y la Comisión Europea enlazó las conclusiones del Consejo de la UE, pero no la
pieza de «Hace un año» del 13-11 sobre ese mismo marco. Las repeticiones de un documento o de un recurso ya las
controla un programa (`biblioteca.py`, por las fuentes de las piezas del último mes; `repositorio.py`, por la
dirección del recurso), y eso no cambia. Lo propuso la revisión de los buscadores del 29-11-2026, y Juanjo lo aprobó
ese día.

## Decisión

- **El programa que prepara su entrada** (`biblioteca.py` y `repositorio.py`) añade al final «Lo ya publicado más
  parecido a cada uno»: para cada documento o recurso, las seis piezas más parecidas, con los buscadores de palabras y
  de significados juntos (`antecedentes.seccion_parecidas()`, el mismo cálculo que reúne lo ya contado para el revisor
  del número, ADR 0103 y 0104). Se busca con el título y el principio del mensaje y la ficha del documento, o con el
  título, la autoría y la descripción del recurso.
- **Los encargos lo dicen**: el documentalista lo lee antes de escribir y enlaza lo que trate de verdad lo mismo; el
  revisor comprueba que esté enlazado y que el artículo no presente como nuevo lo ya contado. No es seguro, así que se
  comprueba antes de enlazar, y ante la duda se busca con la herramienta.
- **Si falla, la entrada sale igual**, con una línea que lo dice.

## Alternativas descartadas

- **Solo recordarles en el encargo que busquen**: ya lo pedía y no lo hacían; es lo mismo que pasó con el revisor del
  número (ADR 0103).
- **Comprobar con un programa que han buscado**, como al revisor del número: aquí no se juzga una repetición, que ya
  controla el programa, sino un enlace que mejora el artículo. Con la lista delante basta.

## Cómo se validó

En el NAS, el 29-11-2026, con los dos documentos que entraron el 25-11: para el marco de competencias en IA, la
primera pieza de la lista es la de «Hace un año» del 13-11 sobre el mismo marco, seguida de las conclusiones del
Consejo de la UE y de DigCompEdu; para las directrices de la UE sobre contenidos educativos digitales, la guía catalana
de tecnologías educativas, DigCompEdu y la guía del INTEF. Una búsqueda tarda menos de un segundo con los vectores
guardados.
