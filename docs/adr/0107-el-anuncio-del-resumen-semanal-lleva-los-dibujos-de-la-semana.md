# 107. El anuncio del resumen semanal lleva los dibujos de la semana

Fecha: 2026-11-30 · Estado: aceptado

## Contexto

El anuncio del resumen semanal (ADR 0100) va los lunes a la derecha de la apertura y tiene un texto corto y fijo.
Junto a una apertura alta quedaba un espacio vacío en medio del recuadro, aun después de llevar «Leer el resumen» al
pie (arreglo del reparador del 30-11-2026). Juanjo preguntó si se podía llenar con una imagen pequeña y eligió, entre
las opciones que se le dieron, una fila de miniaturas de las ilustraciones de la semana (30-11-2026).

## Decisión

- **Qué**: los dibujos de las aperturas de los números de la semana (el reportaje y la primera pieza de cada día),
  del más reciente al más antiguo, sin la apertura de ese día, que está al lado. Todos llevan a la página de la semana,
  como el resto del recuadro, que es lo que se espera al pulsar (Juanjo, 30-11-2026; al principio cada uno llevaba a
  su artículo); el titular de cada dibujo sale al pasar el ratón, y el lector de pantalla oye un solo enlace al resumen.
  Cada uno lleva el fondo de su sección. Como mucho, seis, en tres columnas.
- **Cuántos se ven**: los que caben. En escritorio (desde 64 rem) la rejilla no suma altura al recuadro
  (`flex: 1 1 0`) y sus filas se cuentan con `repeat(auto-fill, …)` sobre el espacio libre: solo se ven las filas
  enteras que caben, y si la apertura es baja, ninguna. En tableta y móvil el anuncio va debajo de la apertura, sin
  hueco que llenar, y no salen.
- **Código**: `miniaturas_semana()` en `generar.py`, que llama `anuncio_semana()`; `cuerpo_portada()` recibe los
  números (`eds`) para poder hacerlo. Estilos en `.semana-ilus` (`estaticos/diario.css`).

## Validación

Probado el 30-11-2026 en la página del número del 22-11 (que se compone igual que la portada, ADR 0045) en Chromium
y Firefox, escritorio, tableta y móvil, tema claro y oscuro: filas enteras de miniaturas, sin filas cortadas (en el número del 30-11, dos filas de tres junto a una apertura alta),
y nada en tableta y móvil.

## Alternativas descartadas

- **Tres titulares de la semana como enlaces**: más fácil de ajustar, pero menos visible y sin un criterio claro para
  elegir cuáles.
- **Solo el dibujo del reportaje**: repetía una ilustración que ya está en la portada, y el comentario de la semana no
  siempre trata del reportaje.
- **Centrar el texto en vertical**: no añadía nada; el hueco seguía, repartido arriba y abajo.
