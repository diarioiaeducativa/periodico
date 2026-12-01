# 110. Reportajes especiales por encargo, cualquier día

Fecha: 2026-11-30 · Estado: aceptado

## Contexto

El reportaje salía solo los domingos, con un tema que elige el jefe de reportajes entre lo que se ha hablado en la
semana (ADR 0004). El 30-11-2026, al entrar en la Biblioteca digital la «Guía de protección de datos en el ámbito
educativo» de la AEPD, Juanjo pidió para el número siguiente (un martes) «un reportaje especial sobre el último
documento de la biblioteca, donde se explique las consecuencias de este documento, qué hay que tener en cuenta», y
añadió: «otras veces te pediré más cosas como esta, por lo que el diario debe tener esta flexibilidad».

## Decisión

- **El encargo es un archivo**: `estado/FECHA.reportaje-especial`, con FECHA la del número que se prepara esa noche
  (el día anterior al que sale). Su contenido es el encargo de la dirección: el tema y lo que tiene que explicar, y si
  trata de un documento, dónde está su texto completo (por ejemplo, en `reportajes-borrador/`).
- **`noche.sh` lo lanza** antes del reportaje del domingo (paso «3 bis (antes)»): `ESPECIAL="<encargo>"
  scripts/reportaje.sh FECHA`, con el mismo equipo y los mismos pasos (jefe, reportero, verificador, ilustrador y
  traductor). Con `ESPECIAL`, el jefe no elige el tema: hace el enfoque, las preguntas, los actores y los mensajes de
  los grupos; el reportero lee entero el documento si lo hay; el verificador comprueba también que responde al
  encargo. La semana de mensajes es solo contexto: si no se puede leer, sale igual.
- **No compite con los de reserva y no se sustituye por uno**: el juez de reportajes no entra, y si el especial no
  sale, el número sale sin él y llega un aviso de fallo. Si el encargo cae en sábado, el especial es el reportaje
  del domingo.
- **El rótulo dice «Reportaje especial»** (y su traducción en las cinco lenguas, `reportaje_especial`) cuando el
  número no sale en domingo: `rotulo_reportaje()` en `generar.py`, en la portada, el artículo, el papel, el índice
  y el buscador, y en la imagen al compartir de la pieza (`scripts/og-numero.py`). Esa imagen
  ponía el rótulo fijo y el primer especial (la guía de la AEPD, 01-12-2026) se anunció con «El reportaje del
  domingo» un martes: todo rótulo del reportaje se pide a `rotulo_reportaje()`, nunca a `L["reportaje"]`.
- **Un especial sobre un documento de la Biblioteca no se cuenta dos veces**: `biblioteca.py` da al documentalista
  también los reportajes de los últimos 30 días, con sus fuentes y lo que leyó quien lo escribió, así que el
  documento va a `ya_contado` con el id del reportaje. `generar.py` admite un reportaje en `ya_contado`: aparece en
  la sección Biblioteca, los enlaces a ese documento llevan a él y su pie enlaza el documento en la Biblioteca.
- **Los avisos de los grupos** lo anuncian como reportaje especial (`encargos/pasos/6-avisos.md`).
- **Las páginas que explican el diario** (la sección Reportajes y «Cómo se hace») dicen, en las cinco lenguas, que a veces sale un reportaje especial por encargo expreso (Juanjo, 30-11-2026: «sí, cambia»).

## Cómo se validó

El 30-11-2026, con el reportaje del 28-11 copiado como si fuera del jueves 26 y un `ya_contado` de prueba que lo
señalaba, `generar.py` en una copia aparte de la web (`PERIODICO_SITIO_RESERVA`): «Reportaje especial» en la
portada del número, el artículo y el papel en castellano, «Reportatge especial» en catalán y «Special feature» en
inglés; el del 28-11 seguía como «El reportaje del domingo»; el reportaje salía en la sección Biblioteca y su pie
enlazaba el documento. La primera ejecución real es la de la noche del 30-11 al 01-12-2026.

## Ampliación del 01-12-2026: la comprobación sin IA

El primer especial salió acompañado de un artículo de la Biblioteca sobre el mismo documento: el documentalista
tenía el reportaje en su lista (línea 363 de una entrada de 113 KB), pero escribió que «ninguna leyó esta guía», y
el repaso tampoco lo vio. Juanjo lo vio en la vista previa («es lo mismo») y se pasó a mano a `ya_contado`.

- Después del repaso, `biblioteca.sh` ejecuta `scripts/biblioteca.py especial FECHA`: si el reportaje de esa fecha
  cita entre sus fuentes el documento (`documento.url` o `descarga`) o su mensaje de la Biblioteca, la pieza pasa a
  `ya_contado` con el id del reportaje, sin depender de que el agente se dé cuenta. Las traducciones se hacen
  después, así que ya no llevan la pieza.
- Validación: con la Biblioteca y el reportaje del 30-11 tal como los dejó la noche, la pieza pasa a `ya_contado`;
  una segunda vuelta no cambia nada.
