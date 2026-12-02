# 113. Tamaño de la letra elegido por quien lee

Fecha: 2026-12-02 · Estado: aceptado

## Contexto

Juanjo preguntó el 02-12-2026 si el diario debía tener un botón para el tamaño de la letra, por accesibilidad, y si
general o en cada artículo. El diario ya cumplía lo mínimo (WCAG 1.4.4, texto ampliable al 200 %): los tamaños van en
`rem`, la página no impide el pellizco y crece con el zoom del navegador y con la letra del sistema. Pero mucha gente
no conoce esas vías, y dentro de la app de Android no hay menú del navegador.

## Decisión

Un botón «AA» en la cabecera de todas las páginas, junto al del tema (`boton_letra()` en `generar.py`), general y
no por artículo: quien necesita la letra grande la necesita en todo el diario. Al pulsarlo despliega un menú, como
el de idiomas, con los cuatro tamaños (normal, grande, más grande, muy grande: ×1, ×1,15, ×1,3 y ×1,5), cada uno
escrito a su tamaño y con una marca en el actual; se elige cualquiera de un toque, también volver al normal. Al
principio era un botón que pasaba al tamaño siguiente con cada pulsación, y para volver al normal había que
recorrerlos todos; Juanjo pidió el mismo día algo más práctico. El rótulo del botón dice el tamaño que se está
viendo, en los cinco idiomas (`tam_letra`, `tam_letra_niveles`). Se guarda en el dispositivo
(`diario.letra`, solo si no es el normal) y se aplica en el primer script de la cabecera (`CADUCIDAD`), antes de
pintar, como el tema. La página de privacidad lo cuenta entre lo que recuerda el dispositivo.

Crece solo el contenido: cada `font-size` en `rem` de `diario.css`, salvo los de la cabecera, el menú, el pie y el
papel, va multiplicado por `var(--letra)`, y el texto que hereda la letra del cuerpo, por la regla de `main`. Los de
1,4 rem o más (titulares y títulos, ya grandes) van por `var(--letra-t)`, que crece un tercio de lo que crece el
texto: multiplicados enteros, en el móvil partían las palabras de un titular. La cabecera no cambia, para que no se
descuadre en el móvil. En papel no se aplica.

Se descartó `zoom` sobre `main` o sobre los bloques de texto: las cuentas de la portada que igualan filas
(`SCRIPT_FILAS`, ADR 0041) leen alturas y la interlínea calculada, y con `zoom` no casan en todos los navegadores.
También agrandar la raíz (`html`): crecería toda la maqueta, como el zoom del navegador, pero sin que cambien los
puntos de corte del móvil.

Para que el botón quepa en el móvil, por debajo de 26 rem el «Año I» deja sitio (antes, solo en los de 320 px) y la
fila se aprieta; en los de 320 px tampoco va la impresora del número entero. Con la letra agrandada, en el móvil las
fechas de la línea de sección y de la viñeta pueden partirse, y la línea de sección puede pasar a dos.

## Consecuencias

- **Un `font-size` nuevo del contenido va multiplicado por `var(--letra)`** (o `var(--letra-t)` si es de 1,4 rem o
  más); si no, ese texto no crecerá con el botón. La cabecera, el menú y el pie, no.
- Con el tamaño mayor, en el móvil algunas fechas bajan a una línea propia y la revisión de maqueta lo avisa
  («fecha sola»): con la letra a ×1,5 no caben al lado del nombre de la sección. Con el tamaño normal no cambia nada.
- Al cambiar el tamaño, la portada rehace el reparto de sus filas (se lanza `resize`).

## Validación

En una copia, `generar.py` y `probar-web` en Chromium, Firefox y WebKit, en escritorio y móvil: el menú se abre,
se elige «Muy grande» y se vuelve a «Normal» de un toque, se cierra con Escape y al abrir el de idiomas, y tras
recargar sigue el tamaño elegido; el rótulo, la marca y lo guardado cambian con él; a 320 px el menú cabe en la
pantalla; la letra del artículo pasa de 20,8 a 31,2
px y la de la cabecera no cambia. Sin desbordamiento a 320, 360 y 412 px con ningún tamaño. `revisar-maqueta.js` en
siete páginas (portada en castellano y euskera, artículo, reportaje, sección, hemeroteca y semana), escritorio,
tableta y móvil, Chromium y Firefox: con el tamaño normal, los mismos avisos que sin el cambio (todos ya conocidos);
con el mayor, solo «fecha sola» en el móvil y un hueco de 109 px en «Comprobado en» de un reportaje en tableta.
