# 128. Lo que queda sin confirmar vuelve

Fecha: 2026-12-26 · Estado: aceptado

## Contexto

El diario quita lo que no puede confirmar, y ahí se acababa. En los 55 primeros números se descartaron 331 temas; unos 89, al
menos en parte, por no poder comprobarlos. Muchos no valían la pena, pero otros eran noticia y solo volvían si alguien los
repetía en el grupo.

Con los errores pasaba lo mismo. El número con las conversaciones del 14-12-2026 dijo que el 72 % de las conversaciones de
docentes con una IA pedían adaptar materiales. Al día siguiente, quien había compartido el estudio avisó en el grupo de que era
el 72 % de los docentes. El redactor no pudo contrastarlo y lo descartó; el 16, otro apunte decía que la pieza podía estar mal,
y tampoco pasó nada. La página de la fuente lo decía con claridad.

La idea sale de la guía «Vibe coding en marcha», donde las dudas sin resolver se vuelven a mirar. Juanjo lo aprobó el
26-12-2026, con la corrección de esa pieza.

## Decisión

- **Los temas vuelven tres noches.** El redactor y el revisor apuntan lo que descartan solo por no poder comprobarlo, si sería
  noticia. El redactor lo busca otra vez las tres noches siguientes; si lo confirma, sale. Si no, se deja.
- **Un aviso de error queda abierto hasta que se resuelve.** El verificador abre la fuente y propone la corrección en las cinco
  lenguas; el revisor, en otra sesión, abre la fuente y la aprueba; un programa la aplica con su nota (ADR 0055). A las tres
  noches sin resolverse, le llega a Juanjo. Sin avisos abiertos no se lanza ningún agente.
- **El programa pone los límites** (`scripts/pendientes.py`): el texto que cambia está una sola vez en la pieza, en las cinco
  lenguas; las cifras coinciden entre ellas; no entran enlaces que no sean la fuente; el revisor la ha abierto de verdad, y o se
  cambia todo o nada. Lo que lleva una «Nota de la redacción» no se toca.
- **Los agentes no escriben en `pendientes/`**: leen mensajes de terceros, y lo que apuntan pasa antes por el programa, que
  lo deja en una línea y con un tope (12 temas y 6 avisos abiertos).
- Lo corregido se dice en el informe del día. Las normas para apuntar van en `encargos/pendientes.md`; el tope del encargo del
  revisor sube de 1.392 a 1.430 palabras por la línea que lo cita.

## Alternativas descartadas

- **Releer los números antiguos**: cada número cuenta lo que se sabía ese día; basta con volver a lo que tiene un aviso.
- **Un agente nuevo que hable en los grupos, como Vera en la guía**: la redacción ya lee los tres grupos cada noche.
- **Que el verificador corrija directamente**: sería un solo agente cambiando lo publicado.

## Riesgos y limitaciones

- Alguien puede dar un aviso falso a propósito: por eso deciden la fuente y dos agentes, y no el mensaje.
- Lo que está solo en X o en webs que rechazan la lectura automática seguirá sin confirmarse.
- La corrección no llega a los avisos ya enviados ni a las redes. Los dibujos y los gráficos no los cambia: van a Juanjo.

## Validación

- `pruebas/test_pendientes.py`.
- En una copia, el 26-12-2026, con los agentes de la noche: el redactor, con los mensajes del 15-12, apuntó el aviso y halló la
  frase de la fuente; el verificador confirmó ese error y descartó otro inventado, y el revisor no aprobó la corrección porque
  la frase en euskera estaba mal construida. Desde entonces ese motivo le llega al verificador la noche siguiente.
- La pieza del 14-12-2026 se corrigió con el mismo programa, con la fuente abierta a mano.
