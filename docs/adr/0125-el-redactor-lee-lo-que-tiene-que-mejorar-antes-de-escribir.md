# 125. El redactor lee lo que tiene que mejorar antes de escribir y repasa su borrador

Fecha: 2026-12-14 · Estado: aceptado

## Contexto

La medida del ADR 0119, a las ocho noches con lecciones (del 7 al 14 de diciembre): el corrector de estilo hizo al
redactor 2,10 correcciones por texto, frente a 2,15 antes. Las lecciones que se comprueban al pie de la letra
funcionaban (de 0,74 a 0,10 por texto); la jerga sin explicar (de 0,72 a 0,65) y las frases comprimidas (de 0,38 a 0,61),
dos tercios de lo que se corrige, no. Juanjo no lo dio por bueno: «es imposible que el redactor no aprenda y repita
siempre los mismos errores. hay que optimizar el asunto de las lecciones». Y al aprobar el cambio: «sobre todo que lea
lo que tiene que mejorar antes de empezar a escribir».

Lo que se vio en sus ocho conversaciones de esas noches:

- **No abrió nunca su cuaderno**, donde estaban los ejemplos de antes y después: la hoja solo decía «ábrelo si te hace falta».
- **El repaso «antes de entregar» casi no lo hacía**: cuatro noches de ocho entregó sin retocar nada. Él mismo lo apuntó
  («Dejé términos poco corrientes sin repasarlos contra la lista», 08-12; «Tuve que corregir tres "quien" después de
  escribir el JSON, en vez de comprobarlos al redactar», 12-12).
- **La hoja iba al final del encargo**, después de unas 4.600 palabras de instrucciones, y antes de ella leía los
  mensajes del día: la leía cuando ya había decidido cómo escribir.
- **La jerga no cabe en una lista**: de unas 25 correcciones de jerga del 10 al 14, solo seis eran palabras de la lista de la
  lección (y aun así se le escaparon); el resto, términos nuevos cada noche (FedRAMP, «canciller de Educación»,
  «acciones personalizadas», «entorno aislado», «720p», «scripts»). Le faltaba el criterio del corrector, no más palabras.

## Decisión

1. **Lo que tiene que mejorar va delante del encargo**, en todos los agentes (`experiencia.py hoja PASO antes`, en cada
   lanzador): «Antes de empezar: lo que tienes que mejorar. Léelo ahora, antes de ponerte a trabajar». Cómo dejar apuntes
   sigue al final (`hoja PASO despues`).
2. **El redactor lee la pregunta del corrector** («¿lo entendería a la primera un docente de cualquier materia que no está
   en los grupos ni sabe de IA?») **y sus últimas correcciones**: hasta 10 de los últimos siete números, con lo que escribió y
   lo que quedó, recortado al trozo que cambió, y más de los tipos que más se le corrigen (`correcciones_recientes()`,
   450 palabras como mucho). Se renuevan solas cada noche y no pasan por la revisión semanal.
3. **Repasa él mismo su borrador** antes del revisor (`1-redaccion-repaso`), en la misma conversación (`--resume`), así que
   tiene delante sus fuentes y su hoja. Recibe las sospechas de `scripts/marcas-estilo.py`: «quien» relativo, titular de
   más de 90 caracteres, siglas y nombres de programas en su primera mención, términos que ya le corrigió el corrector
   (los saca solo de sus explicaciones de los últimos 60 días, además de una lista de partida), frases de más de 30 palabras
   o con tres «que», «de» encadenados, frases que empiezan por el verbo y «el grupo» a secas. Son sospechas: decide él. Si
   el repaso falla o rompe el JSON, sigue el borrador como estaba.

## Alternativas descartadas

- **Más lecciones o más palabras en la lista**: la jerga cambia cada noche.
- **Que el programa corrija solo**: casi todo lo que marca necesita criterio (explicar qué es algo según la fuente).
- **Un agente nuevo para el repaso**: no tendría las fuentes leídas, y no sería el redactor quien aprende.
- **Meter el cuaderno entero en el encargo**: sus ejemplos se quedan viejos; las correcciones recientes son de sus textos.

## Consecuencias

Una vuelta más de Sonnet cada noche, de pocos minutos, sobre una conversación que ya está en la memoria del servicio.
El encargo del redactor crece unas 500 palabras. El orden nuevo de la hoja vale para todos los agentes.

## Evidencia

`pruebas/test_experiencia.py` (la hoja partida, las correcciones recientes y las marcas). Retomar una conversación con
`claude -p --resume` y el encargo por la entrada, probado en el contenedor el 14-12-2026. Las marcas, probadas con los
borradores del 7 al 13 de diciembre: entre 13 y 50 sospechas por noche, entre ellas casos que el corrector corrigió
después (el titular de 92 caracteres del 12-12, el «quien» de la entradilla, «el grupo» a secas, «scripts»).

## Riesgos y limitaciones

- El corrector trabaja con Opus y puede encontrar siempre algo que retocar: puede que la medida no baje de un mínimo.
- Las correcciones del corrector se hacen sobre el texto ya repasado por el revisor: alguna de las que lee el redactor
  puede ser de una frase que no escribió él.
- Las marcas dan avisos falsos (frases largas que se entienden bien); el encargo le pide que corrija solo lo que haga falta.

## Validación

El 21-12-2026, con siete noches, `experiencia.py informe`: correcciones del corrector al redactor por texto. Con 1,5 o
menos, funciona; si no, se mira por tipos cuál no baja. También a los catorce días (28-12-2026).

**Resultado a las catorce noches (15 a 28 de diciembre)**: 146 correcciones en 107 textos, 1,36 por texto (1,38 la primera
semana y 1,35 la segunda; antes, 2,15 y 2,10). También baja por cada mil palabras (de 11,6 y 9,9 a 7,1), así que no es
porque los textos sean más cortos; los modelos del redactor y del corrector no han cambiado. Funciona, según el límite de 1,5.

- La jerga sin explicar baja de 0,72 a 0,31 por texto.
- Las frases comprimidas no bajan: 0,41 por texto, igual que del 17 de noviembre al 14 de diciembre. Leídas las 44, en
  cerca de la mitad el problema es que no se sabe a qué se refiere una palabra o la frase se puede entender de dos maneras
  («su algoritmo», «el propio», «cinco al día»), y la lección busca otra cosa: «de» encadenados, frases largas y metáforas.
