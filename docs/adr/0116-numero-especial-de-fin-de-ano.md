# 116. El número especial de fin de año

Fecha: 2026-12-03 · Estado: aceptado (Juanjo vio la prueba con sus agentes el 03-12-2026: «todo bien»)

## Contexto

El 21-11-2026 Juanjo acordó cerrar el año del diario con un balance de cada grupo (ADR 0108) y un número especial el
31 de diciembre. El agente le propuso la forma del especial ese día, y él la aprobó el 30-11-2026 («si»). Para que no
se solape con los balances, cada balance va a fondo con su grupo y el especial cuenta solo lo de los tres juntos: el
año mes a mes, las cifras de los tres, lo que pasó en varios grupos y las diferencias entre ellos. Quien escribe el
especial recibe los tres balances, y lo ya tratado sale en una línea con su enlace. La portada es propia y se hace con
piezas que el diario ya pinta: «2026 en los grupos» con la viñeta del año, una franja de cifras, los doce meses en
cuadrícula, los tres balances en tarjetas y, abajo, las noticias del día. Se prepara aparte y se le enseña en local
antes de que salga.

## Decisión

- **La pieza principal es un reportaje especial** (ADR 0110), con el mismo equipo y los mismos pasos, en la noche del
  30 al 31 (`ESPECIALES` de `scripts/cifras_ano.py`). No hace falta que nadie lo encargue: `noche.sh` escribe
  `estado/FECHA.reportaje-especial` esa noche, salvo que la dirección ya haya dejado otro encargo. Su encargo es
  `encargos/especial-ano.md`.
- **El material, por programa** (`cifras_ano.py material-especial FECHA`, antes de la viñeta): en `semanas/FECHA.md`,
  las cifras de los tres juntos y de cada grupo, los tres balances publicados (titular, entradilla, claves y archivo)
  y un mapa del año de cada grupo; en `especiales/AÑO.json`, las cifras que pinta la portada. Estas se calculan esa
  noche y ya no cambian, así que van a git (`publicar-nas.sh` las sube con el número), a diferencia del resto de
  `cifras/`, que se rehace cada vez (ADR 0108).
- **Los doce meses** los escribe el reportero en un campo nuevo del reportaje, `meses`: un hecho de cada mes, con su
  enlace (un mensaje o una pieza del diario). El traductor lo traduce. Los mensajes de cada mes los pone el programa.
- **La viñeta del año**: esa noche, el guionista y el juez reciben un añadido a su encargo (`estado/FECHA.PASO.extra`,
  que `agente()` de `noche.sh` suma al encargo del paso, si existe): los guiones tratan del año en los grupos, con el
  material, y la elegida lleva `"pieza": "ano"`. Debajo de la tira dice «A partir del año en los grupos».
- **La portada propia** (`franja_especial_ano()` en `generar.py`) sale arriba de la portada del 31 y de la página de
  ese número cuando hay `especiales/AÑO.json` para ese número y su reportaje ha salido. Lleva el rótulo «Número
  especial de fin de año», el título «2026 en los grupos» con el dibujo de las doce uvas (ADR 0117), el reportaje especial, la franja de
  cifras (mensajes, personas que han escrito, personas que escriben en más de un grupo y miembros, con hasta qué día
  llegan), la cuadrícula de los meses (cuatro columnas en el ordenador, dos en el móvil) y los tres balances en
  tarjetas. Debajo, las noticias del día, como cualquier número, y después la viñeta del año, en su sitio de siempre. Los días
  siguientes, el reportaje del año queda como un reportaje más (`reportaje_reciente()`).
- **Si algo falla, el número sale como uno normal**: sin material no hay encargo ni viñeta del año (y llega una
  incidencia al reparador); sin reportaje especial no hay portada propia.

- **Los meses se comprueban dos veces**: el verificador abre el enlace de cada uno, y después un programa
  (`cifras_ano.py comprobar-meses`) mira que estén los doce, con un texto de largo razonable, un enlace que exista y,
  si el texto nombra un solo grupo, un enlace de ese grupo. Lo que encuentre se le devuelve al verificador para que
  corrija solo los meses; si aun así no cuadra, queda un aviso en el registro y el especial sale igual. Lo pidió
  Juanjo el 03-12-2026 («si, añade la comprobación de los meses») al ver en la prueba que marzo atribuía a
  ChatGPT-IA-edu una pregunta cuyo enlace era de Vibe Coding Educativo.

## Cómo se validó

- El 03-12-2026, en una copia aparte, con el reportaje del 28-11 como si fuera el del año y un campo `meses` de
  prueba, y tres reportajes de noviembre como si fueran los balances: la portada propia sale en la página del número en
  las cinco lenguas, sin errores de JavaScript ni desbordamiento, en el ordenador (1.280 px, tema claro) y en el móvil
  (390 px, tema oscuro, en euskera). Las cifras de la franja y de los meses cuadran con `semanas/FECHA.md`.
- El 03-12-2026, la prueba completa de un balance (ADR 0108) en una copia, con sus agentes, sacó a la luz un fallo de
  los gráficos de columnas: con los doce meses, cada cifra llevaba la unidad («855 mensajes») y se pisaban. Desde
  entonces, con más de seis columnas la cifra va sin la unidad, que ya dice el título (`grafico()` en `generar.py`).
- El 03-12-2026, el especial entero con sus agentes en una copia (datos hasta el 2-12 y el balance de EduMedia-IAG de
  la prueba): material, viñeta del año («pieza»: «ano»), reportaje con sus doce meses, traducciones y portada. La
  comprobación de los meses, pasada después sobre ese resultado, encuentra el fallo de marzo.
- Visto por Juanjo el 03-12-2026 («todo bien»).
- El 27-12-2026, la prueba con los tres balances ya publicados, en una copia y con la fecha de verdad (30-12-2026), con
  los pasos de `noche.sh` que le tocan: material, viñeta del año, reportaje, traducciones, avisos, estilo, web y
  maqueta. Salió entera en 25 minutos. Los doce meses enlazan mensajes de su mes y su grupo, y los 40 enlaces a
  mensajes existen. Sacó tres fallos, arreglados ese día: las tarjetas de los balances, en tres columnas a 840 px,
  dejaban un hueco (hasta 56rem van una debajo de otra); los tres balances que el encargo pide en `relacionadas` no
  salían, porque esa lista solo miraba las piezas diarias y no los reportajes; y su rótulo decía «En el diario esta
  semana» sobre piezas de noviembre (si alguna es de otra semana, dice «Más en el diario»).
- La primera noche real, la del 30-12-2026, salió entera. La viñeta del año iba arriba, tras el reportaje especial, y
  Juanjo la echó en falta en su sitio al leer el número; esa mañana mandó bajarla («si, pon la viñeta abajo») y el
  número se volvió a generar.

## Consecuencias

- Para otro año basta con poner la fecha en `ESPECIALES` (y en `BALANCES` las de los balances).
- `estado/FECHA.PASO.extra` sirve para cualquier otro añadido de una noche a un paso de `noche.sh`.
