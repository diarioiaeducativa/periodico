# 123. Se escribe desde el día en que sale el número, no desde el de las conversaciones

Fecha: 2026-12-12 · Estado: aceptado

## Contexto

El número sale a las 7:00 del día siguiente a las conversaciones que cuenta, pero la redacción y el repaso escriben la
noche de ese mismo día. El libro de estilo ya prohibía «hoy», «ayer» y «acaba de», pero no decía nada de lo que estaba
previsto para el día de las conversaciones.

El número del 12-12-2026 contaba la retirada de los GPT personalizados de ChatGPT, prevista para el 11 de diciembre a
las 19:00. La pieza decía «OpenAI retira el 11 de diciembre…», «la fecha general de retirada es…» y aconsejaba guardar
las instrucciones «si su cuenta aún no ha llegado a la fecha de retirada», cuando ya había pasado para casi todas. El
repaso lo vio a medias: pasó el consejo a condicional en vez de ponerlo en pasado. Juanjo lo vio en la vista previa
de las 5:00 («parece que habla como si fuese a suceder») y aprobó corregirlo y añadir esta norma («hazlo todo»).

## Decisión

- El libro de estilo (`encargos/estilo.md`, «Forma») dice que se escribe desde el día en que sale el número: lo previsto
  para el día de las conversaciones o para antes de las 7:00 siguientes va en pasado, sin la fecha en el titular como
  si estuviera por llegar, y con lo que ya no se puede hacer en lugar de consejos para antes de esa fecha. Vale para
  todos los agentes que lo leen (redacción, repaso, corrector de estilo, avisos, traducciones).
- El revisor (`encargos/pasos/1-repaso.md`) relee cada fecha contra el día en que sale el número y cambia los consejos
  que dependían de ella, comprobando en la fuente lo que se puede hacer ahora.

## Validación

- La pieza del 12-12-2026 se corrigió a mano antes de las 6:50 en los cinco idiomas, con el aviso de ChatGPT-IA-edu,
  el texto de Instagram y `publicado.txt`. La guía de OpenAI confirmó que los GPT no migrados desaparecen tras la
  retirada y que la migración desde ChatGPT queda solo para los espacios con prórroga, cosas que la pieza no decía.
- Hipótesis, sin comprobar todavía: que el revisor aplique la norma la próxima vez que un plazo caiga el mismo día de
  las conversaciones. Se mirará en la revisión semanal de la experiencia (ADR 0119).
