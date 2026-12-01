# 111. Ninguna pieza sale sin dibujo: el reparador vuelve a poner el retirado

Fecha: 2026-12-01 · Estado: aceptado

## Contexto

Desde el ADR 0005, un dibujo que el revisor rechaza dos veces se retira y la pieza sale sin él; el reparador
(ADR 0087) lo daba por un plan B previsto y no hacía nada. El 01-12-2026 el reportaje especial de la guía de la AEPD
(ADR 0110) iba a salir así: la primera vez, por un icono de robot; la segunda, porque el rótulo rojo «Sin
autorización, no» contradecía el artículo. Al verlo en la vista previa, Juanjo dijo: «es imprescindible la imagen
[…] no puede ser que salga sin imagen». Se corrigió a mano (el rótulo pasó a «Desaconsejado o prohibido») y aprobó
que el arreglo quedara en el programa para todas las piezas («si, hazlo»).

## Decisión

- **Retirar un dibujo no es el final**: se sigue sacando de la página para que no salga uno equivocado, pero
  `dibujo_retirado()` (`scripts/dibujos.sh`) llama al reparador con el encargo de corregirlo y volver a ponerlo; si
  el reparador no responde, llega el aviso de fallo de siempre. Lo hace en los tres sitios donde se retira un
  dibujo: la doble negativa del revisor (`revisar_dibujos`), la infografía del reportaje de reserva que no pasa el
  programa (`noche.sh`) y el díptico de «Hace un año» que el ilustrador deja mal (`hace-un-ano.sh`).
- **Lo que dijo el revisor se guarda aparte**: `guardar_motivos()` lo deja en `revision/FECHA/retirados/motivos.json`
  (lo del programa y, encima, lo del revisor visual), porque `rehacer.json` lo pisa la siguiente revisión del día,
  como pasó el 01-12 con la de la Biblioteca.
- **El reparador lo corrige en su copia** (`encargos/reparador.md`, «Volver a poner un dibujo»): parte del retirado,
  corrige solo lo señalado, pone al día `ilustracion_alt` (es un campo del dibujo, no texto de la redacción, y la
  comprobación del reparador no lo protege), lo mira en las capturas de `revisar-dibujos.py` y pide
  `"traducir": ["dibujos"]`.
- **Los rótulos en cada idioma los traducen los traductores de la noche**: `scripts/traducir-dibujos.sh FECHA`
  busca, en todas las secciones, las piezas con dibujo en castellano y sin él en un idioma que ya tiene la pieza
  traducida, y lanza el paso `2e-ilustraciones-traduccion`, que ahora vale para cualquier sección (`{CARPETA}`) y
  sustituye el `ilustracion_alt` traducido si ya lo había. Después, la comprobación de siempre
  (`revisar_dibujos_traducidos`): el que no la pase sale con el dibujo en castellano, que es lo que hace el
  generador cuando falta la traducción.

## Consecuencias

- Una pieza solo sale sin dibujo si el reparador tampoco lo consigue antes de las 6:40; entonces a Juanjo le llega el
  aviso con el diagnóstico, a tiempo de pedirlo en una sesión antes de las 6:50.
- Cuesta una sesión del reparador (Opus) cada vez que se retira un dibujo; hasta ahora ha pasado pocas veces.
- No se ha añadido una tercera vuelta del ilustrador: el reparador ya la hace con más contexto (la pieza, los motivos
  y las capturas).

## Cómo se validó

El 01-12-2026, en una carpeta aparte con datos de prueba y un `claude` de mentira: `traducir-dibujos.sh` encontró el
dibujo que faltaba en catalán de una pieza de la Biblioteca y el de un reportaje, se saltó el que ya estaba
traducido y armó el encargo con la carpeta de cada sección; `guardar_motivos` juntó los problemas del programa y
los del revisor. Sin probar aún con una noche de verdad: el reparador corrigiendo un retirado está por ver la
primera vez que pase.
