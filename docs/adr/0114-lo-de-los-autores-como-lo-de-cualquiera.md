# 114. Lo de los autores del diario, como lo de cualquiera, y el rescate de lo descartado por error

Fecha: 2026-12-02 · Estado: aceptado

## Contexto

El 01-12-2026 Juan José de Haro presentó en ChatGPT-IA-edu Vilamussol, una página pública que dibuja como un
pueblo los agentes de IA de su servidor (mensaje 54826). El número de ese día no lo contó. En su lista de
descartes, el redactor escribió: «trata del propio entorno de trabajo del autor, sin valor informativo externo».
Ninguna norma permite ese motivo. El libro de estilo trata a los autores del diario «como cualquiera» (ADR 0066)
y la redacción tiene por noticia «aplicaciones y recursos que han hecho y compartido miembros de los grupos».
El agente se inventó el criterio y el revisor no lo detectó, porque solo repasaba los descartes por enlace o
por falta de fuente. Juanjo preguntó el 02-12 por qué el diario no había dicho nada y aprobó las dos cosas que
siguen.

Además, no había forma de contar un solo mensaje de un día ya publicado: el bloque «RECUPERADO» (ADR 0021) trae
todas las conversaciones del día anterior, y solo cuando su número salió con la reserva. Usarlo aquí habría
vuelto a poner ante el redactor todo lo que ya se publicó.

## Decisión

1. **La norma, escrita para el redactor y para el revisor.** `encargos/redaccion.md` («Personas») dice que lo
   que comparten los autores del diario se valora igual que lo de otro miembro y que no se descarta por ser
   suyo ni por tratar de su propio trabajo. El único límite es el de siempre: que nadie acapare el número.
   `encargos/pasos/1-repaso.md` manda al revisor recuperar lo descartado por ese motivo si es noticia y se
   puede comprobar.
2. **El rescate de mensajes concretos.** Si existe `rescatar/<FECHA>.json`, una lista de
   `{"mensaje": "grupo:id", "motivo": "…"}`, `scripts/preparar.py` añade cada mensaje, con sus respuestas, en un
   bloque «RESCATADO» de la entrada de ese día. La redacción lo trata como noticia del día. Es un programa sin
   IA y solo se usa cuando Juanjo lo pide. Sin el archivo, la entrada sale igual que antes. El primero,
   `rescatar/2026-12-02.json`, rescata Vilamussol para el número con las conversaciones del 02-12.

## Consecuencias

- El rescate no obliga: el redactor y el revisor siguen comprobando y pueden dejar fuera lo que no se confirme.
- Los archivos de `rescatar/` se quedan como registro de lo que se rescató y por qué. Como cada uno solo vale
  para su fecha, no hay que borrarlos.

## Cómo se validó

`preparar.py` se ejecutó en una copia aparte en el NAS, con los mensajes reales del 02-12-2026. Con el archivo,
el bloque «RESCATADO» lleva el mensaje 54826 y la respuesta que tuvo. Sin el archivo, la entrada no cambia.
