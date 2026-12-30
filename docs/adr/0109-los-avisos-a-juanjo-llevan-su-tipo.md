# 109. Los avisos a Juanjo llevan su tipo en la primera línea

Fecha: 2026-11-30 · Estado: aceptado

## Contexto

A Juanjo le llegan por el bot «Agentes IA» los avisos de muchos programas (el diario, meteo-local, el vigía del NAS,
los agentes), y el 30-11-2026 dijo: «estoy recibiendo demasiados y se me mezclan los mensajes si todo va con el mismo
formato». Ese día `avisar-juanjo` pasó a poner una cabecera con el origen como etiqueta (`#diario`, que sale sola de
«Diario de IA Educativa») y, si quien escribe lo indica con `--tipo`, un rótulo: 🔴 FALLO, 🟢 RESUELTO, 🟠 DECIDE,
👀 PARA VER, ✅ HECHO, 🔔 RECORDATORIO (o ninguno, con `info`). Juanjo lo vio («de momento está bien») y pidió que
los programas que avisan solos lo usen (tarea 60 de su agenda, «hazlo ahora»).

## Decisión

Cada aviso del diario dice su tipo, elegido por lo que cuenta:

- **fallo**: lo que pasa por el reparador (ADR 0087) y no se arregla, y el aviso de siempre si el reparador no
  responde. Es el tipo por omisión de `scripts/reparador.py incidencia` y de las funciones `avisar` e `incidencia`
  de `nas/reloj.sh`, `scripts/noche.sh`, `scripts/copiar-comentarios.sh` y `scripts/redes/dominical.sh`.
- **resuelto**: lo que el reparador ha arreglado, el número publicado con retraso y los comentarios que vuelven a
  copiarse.
- **revisar**: la vista previa de las 5:00, la posible atribución a un autor del diario
  (`incidencia --tipo revisar`, que el reparador guarda en la cola y usa si al final hay que avisar), los huecos de
  la maqueta, los enlaces caídos que el reparador no ha podido anotar en dos semanas (ADR 0130) y la reserva que el vigilante de GitHub ha publicado porque el NAS no lo hizo.
- **hecho**: el informe del día cuando no puede dejarlo al bot de IA Educativa (ADR 0069).
- **recordatorio**: el token del lanzador del vigilante que caduca pronto.
- **info**: la redacción que sigue trabajando a la hora de la vista previa, el reportaje de reserva que Juanjo pidió
  y el número que no se pisa porque el vigilante ya publicó.

Los tres envíos que no pasan por `avisar-juanjo` (el vigilante de GitHub, el lanzador de IONOS y la captura de
`scripts/revisar-maqueta.py`, que va por `sendPhoto`) escriben a mano la misma cabecera en texto plano.

## Consecuencias

- La primera línea de la notificación dice de dónde viene y qué es, sin abrir el mensaje.
- Un tipo que `avisar-juanjo` no conoce hace que el aviso no se envíe: solo se usan los de arriba.
- Las incidencias que ya estaban en la cola sin tipo salen como fallo.
- El lanzador de IONOS es una copia en `~/.diario-vigilante/` del hosting: al cambiarlo, se vuelve a copiar.

## Cómo se validó

Con un `avisar-juanjo` falso que llama al de verdad con `AVISAR_PROBAR=1` (no envía nada): el reparador con y sin
`--tipo`, el aviso de arreglado, las funciones `avisar` con y sin tipo y el aviso de reserva de `noche.sh` cuando el
reparador no responde. Todos salen con `📰 #diario` y el rótulo esperado.
