# 64. Correo de contacto propio del diario

Fecha: 2026-11-14 · Actualizado: 2026-12-20 · Estado: aceptado

## Contexto

La página de contacto (ADR 0051) y «La redacción» daban como correo el personal de Juanjo. Un medio con
dirección propia se presenta mejor, también ante las políticas de transparencia de Google Noticias (ADR 0063),
y el correo personal no tiene por qué estar en una página pública si funciona igual sin él. Además, la
herramienta de privacidad del agente bloqueaba cualquier orden que ejecutara `generar.py` mientras tuviera
dentro el correo personal, y eso impedía probar el diario sin pedírselo a Juanjo. Él aprobó una dirección
propia y dejó elegir el nombre al agente.

## Decisión

- **`diarioiaeducativa@bilateria.org`**, en `CORREO_CONTACTO`. Lleva el nombre del diario porque bilateria.org
  aloja también otros proyectos: con `redaccion@` o `diario@` no quedaría claro de qué medio es.
- Desde el 20-12-2026 es un **buzón básico** de IONOS (incluido en el plan de hosting de bilateria.org, sin coste),
  que guarda lo que llega y lo reenvía al correo de Juanjo. Así se responde con la dirección del diario: está dada
  de alta en su programa de correo, que envía por `smtp.ionos.es` (puerto 587, TLS) y contesta desde la dirección a
  la que se escribió.
- Hasta entonces fue un reenvío, que no guardaba nada y no permitía escribir desde ella. Se cambió al llegar el
  primer mensaje de un medio ajeno al que había que contestar.

## Alternativas descartadas

- **Seguir con el reenvío**: evitaba un buzón más, pero las respuestas salían del correo personal. Como el buzón
  también reenvía, no hay que mirarlo aparte.
- **Sacar el correo personal del código a una variable de entorno**: quita el bloqueo, pero lo deja en la web y
  obliga a ponerlo en el contenedor del NAS y en el vigilante; sin la variable, la página saldría sin correo.

## Consecuencias

- Las respuestas salen de la dirección del diario, con el nombre «Diario de IA Educativa».
- El buzón tiene activo el filtro de spam de IONOS (nivel medio), además del de Gmail al llegar.
- El buzón guarda una copia de lo que llega y tiene 2 GB: si se llenara, habría que vaciarlo.
- Si se cambia la contraseña del buzón, hay que ponerla también en el programa de correo, o dejará de enviar.
- El destino del reenvío se cambia en el panel de IONOS (Correo > Vista general).
- Desde el 15-11-2026 es también el correo de contacto de la ficha de Google Play (Play Console > Configuración de la tienda; el cambio se publica al momento, sin revisión).

## Evidencia

- Panel de IONOS (14-11-2026): en «Crear una nueva dirección de correo electrónico», el reenvío y el correo
  básico se ofrecen con «Crear», sin precio, y los buzones Business y Exchange, con «Solicitar»; la página del
  reenvío dice que no es un buzón independiente, que no se puede enviar desde él y que lo entrante no pasa por
  el filtro antispam.
- Panel de IONOS (20-12-2026): «Correo Básico, 1 de 10 utilizados», sin precio; el antivirus, el archivo y el
  asistente de IA son de pago y no están contratados. Un reenvío no se convierte en buzón: hay que cambiarle el
  nombre, o borrarlo, para que la dirección quede libre.
- `dig MX bilateria.org`: `mx00.ionos.es` y `mx01.ionos.es`; no hizo falta tocar los DNS.

## Riesgos y limitaciones

- Una dirección publicada recibe spam, y el filtro de IONOS puede retener un mensaje bueno: si alguien dice que
  escribió y no llegó, mirar el buzón en el Webmail.
- No se han mirado las cabeceras de un mensaje recibido por otra persona: que el correo personal no aparezca en
  ellas está por comprobar.

## Validación

- Un mensaje enviado a la dirección desde el hosting de IONOS llegó a la bandeja de entrada de Juanjo
  (14-11-2026). Uno enviado desde su propio Gmail no aparece en la bandeja: Gmail descarta la copia reenviada de
  lo que manda uno mismo, así que esa prueba no vale.
- Web generada en una copia: la página de contacto, en castellano, catalán e inglés, solo lleva la dirección
  nueva.
- Buzón (20-12-2026): un mensaje enviado desde el hosting llegó reenviado a la bandeja de Juanjo, y una respuesta
  de prueba salió con la dirección del diario como remitente, sin que volviera rechazada.
