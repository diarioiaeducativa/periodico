# 117. Las felicitaciones de las fiestas, con su dibujo

Fecha: 2026-12-03 · Estado: aceptado (pendiente de que Juanjo vea los dibujos)

## Contexto

Al ver la portada del número especial del 31 (ADR 0116), Juanjo pidió el 03-12-2026 «algo propio de estas fechas,
alguna imagen apropiada», y que el diario felicite la Navidad el 25 de diciembre y el año el 1 de enero, con una imagen
el 25 y también el día de Reyes. El agente le propuso cuatro dibujos fijos de Tiza y Algoritmo, hechos una vez y
enseñados antes, y una franja de felicitación arriba de la portada esos tres días; él contestó «si, hazlo».

## Decisión

- **Los dibujos, fijos y por programa** (`fiestas.py`): no los hace un agente cada noche, porque lo que sale de noche
  no se revisa antes. Se componen con las piezas de la viñeta (`vineta.tiza()`, `vineta.algoritmo()`, el gorro) y
  sus mismas clases de color, así que se ven como la viñeta en tema claro y oscuro; lo que no tiene clase (el verde
  del árbol, el dorado, las uvas, el cava) lleva su color fijo y el contorno con la tinta del tema, como el gorro.
  - El 25: los dos, con gorro, adornan el árbol de Navidad.
  - El 1 de enero: brindan con cava bajo una guirnalda con el año nuevo, que pone el programa.
  - El 6 de enero: los tres Reyes Magos en desfile hacia la estrella de Oriente, con corona y sin gorro: Tiza, el borrador
    de la pizarra (un personaje que solo sale aquí, compañero de la tiza) y Algoritmo, con el oro, el incienso y la mirra.
    Juanjo pidió los tres Reyes al ver el primer dibujo, que solo tenía a los dos, y dejó la forma al agente.
  - El 31, en la cabecera del especial (ADR 0116), junto a «2026 en los grupos»: las doce uvas delante del reloj de un
    campanario a punto de dar las doce.
- **La franja de felicitación** (`franja_fiesta()` en `generar.py`): arriba de la portada y de la página del número
  que sale ese día, con el dibujo y dos líneas en la lengua de cada edición («¡Feliz Navidad!», «¡Feliz 2027!»,
  «¡Feliz día de Reyes!» y una frase). Va solo en ese número; la hemeroteca enseña cada número como salió, porque la
  fecha que cuenta es la de publicación (`fiestas.fiesta()`), como la del gorro (ADR 0097).
- **Cada año, solo**: las fechas están en `FIESTAS` de `fiestas.py` y el año nuevo sale de la fecha.
- La viñeta de esos días sigue siendo la de las noticias; solo la del 31 es la del año (ADR 0116).

## Cómo se validó

- El 03-12-2026, una página de prueba con las tres franjas en las cinco ediciones y los cuatro dibujos sueltos, en el
  ordenador (tema claro) y en el móvil (390 px, tema oscuro): sin errores ni desbordamiento; los nombres de los
  personajes, en cada lengua (Guix, Xiz, Klarion, Chalk) en las descripciones para quien no ve el dibujo.
- Pendiente: que Juanjo vea los dibujos, y los números reales del 25-12-2026, el 01-01-2027 y el 06-01-2027.
