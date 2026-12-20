# 119. La experiencia de los agentes

Fecha: 2026-12-06 · Estado: aceptado

## Contexto

Cada agente de la noche empieza de cero. El corrector de estilo apunta cada noche qué cambia y por qué, pero nadie lo
leía: en veinte noches, 234 correcciones al redactor (11,7 por noche), casi siempre de lo mismo. Juanjo pidió que los
agentes «mejoren con el tiempo basado en su experiencia, como una persona», sin que «la experiencia crezca sin control»,
y aprobó empezar por el diario.

## Decisión

Para el agente, tres capas: sus instrucciones (`encargos/`), que mandan siempre, y dos de experiencia.

- **La hoja**: 300 palabras de lecciones y ejemplos, y 150 de costumbres (lecciones que ya funcionan). Va en cada encargo,
  delante, para leerla antes de empezar (ADR 0125); el redactor recibe además sus últimas correcciones.
- **El cuaderno** (`experiencia/cuadernos/`): hasta 2.000 palabras, con casos. En el encargo va su índice y el agente lo
  abre si le hace falta. Juanjo pidió que fuera consultable: «300 palabras me parece poco como experiencia».
- Fuera de su vista, **el archivo** (`experiencia/archivo.jsonl`): lo equivocado, lo que ya no hace falta y las redacciones
  anteriores. De ahí se recupera.

Los topes los hace cumplir `scripts/experiencia.py`: lo que no cabe no se guarda.

Cómo se aprende:

1. **Apuntar.** Quien repasa a otro lo dice al final de su respuesta (`CORRIGE · tipo · qué`); el corrector de estilo, en su
   archivo, con su tipo; los programas, lo que no pasa sus comprobaciones. Cada agente puede apuntar además hasta dos
   problemas suyos (`APUNTE · …`), y Juanjo, lo que quiera.
2. **Decidir.** Una vez por semana un programa cuenta. Lo repetido tres veces en 28 días, o lo que haya dicho Juanjo una, lo
   estudia el Mochuelo, el agente del NAS (`nas/NORMAS-experiencia.md`), que lo convierte en una lección o, si se puede
   buscar con un programa, propone una comprobación. Lo convoca el cartero de Vilamussol.
3. **Medir.** Cada lección se compara con los 28 días anteriores a ponerla: en fallos por semana de su tipo o, el guionista, en
   la nota del juez. A los 28 días, si ha mejorado, pasa a costumbre; si no, se reescribe, baja al cuaderno o se quita. Lo que funciona no se olvida por llevar tiempo sin fallar.

4. **Cambiar las reglas.** Juanjo pidió que, con la experiencia, cambien también las reglas fijas, «como en la memoria
   extendida que ya usamos conmigo». El Mochuelo las cambia y lo cuenta después, con el antes y el después. Pregunta antes
   de quitar o contradecir una regla de Juanjo, y no toca las de seguridad, privacidad, personas, licencias ni rigor. Cada
   encargo tiene un tope de palabras (`experiencia/topes.json`: lo que medía el 06-12-2026 y un 10 % más). Los agentes de
   la noche no cambian reglas, porque leen mensajes de terceros.

El reparador recibe además hasta tres reparaciones anteriores parecidas a la de ahora (`registro/reparador.jsonl`).

**Seguridad.** Los agentes leen mensajes de terceros. Sus apuntes son una línea saneada que solo lee quien revisa, como
datos; no pueden escribir en `experiencia/` ni leer los apuntes; y la hoja dice que no cambia las normas. Los apuntes en
bruto no se publican.

**Nunca impide el número**: dentro de la noche, si el programa falla, no hace nada y sale con 0.

## Alternativas descartadas

- Retocar los encargos con cada lección: crecerían sin fin. A los encargos llega solo lo que ya ha demostrado que funciona o
  el arreglo de una regla que falla.
- Quitar una lección a los dos meses sin fallos: puede que no falle gracias a ella.

## Evidencia

`pruebas/test_experiencia.py`. La primera hoja del redactor sale de las correcciones del 16-11 al 05-12-2026,
clasificadas por cómo las explica el corrector; el tipo exacto lo pone él desde hoy.

## Validación

Pendiente. El 14-12-2026, con siete noches, se mira cuántas correcciones hace el corrector de estilo al redactor **por
texto escrito** (piezas, breves y piezas de reserva del número; `experiencia.py informe` lo da): con 1,5 o menos, mejora;
con 2 o más, no, y se cambian las lecciones; en medio, se mira otra semana. Antes de las lecciones, 2,15 por texto (del
17-11 al 06-12-2026). Leer una lección no garantiza cumplirla, y una bajada puede deberse a otra cosa (otro modelo,
otros temas).

**Por texto y no por noche** (10-12-2026, Juanjo: «hazlo así»). La medida acordada al principio era la media por noche
(antes, 11,7; con 8 o menos, mejora). En las cuatro primeras noches con lecciones subió a 14,3, pero esas noches el
redactor escribió 7,3 textos por número frente a 5,5: por texto bajó de 2,15 a 1,97. Las correcciones del revisor, que
empezó a apuntarlas el 07-12, no entran, porque antes no se contaban.

**Las lecciones vagas, convertidas en comprobaciones** (10-12-2026). En esas cuatro noches, las lecciones que se pueden
comprobar al pie de la letra («quien», sujeto y verbo, «el grupo» a secas, titular de 90 caracteres) bajaron de 0,74
fallos por texto a 0,10; las generales («explica la jerga», «una idea por frase») no se movieron (jerga, de 0,72 a 0,79;
frases comprimidas, 0,38 y 0,38), y son dos tercios de lo que se corrige. Se reescribieron las lecciones 2, 3 y 4 como
lo que funciona: una búsqueda concreta antes de entregar (una lista de palabras técnicas sacada de lo que se corrigió;
cada nombre de programa, web, organismo o sigla con lo que es al lado; cadenas de «de», frases de más de 30 palabras o
con tres «que», y metáforas). Lección que no se pueda comprobar así, mejor como comprobación que como consejo.

**Resultado del 14-12-2026**: 2,10 correcciones por texto en ocho noches, frente a 2,15. No mejora. Las lecciones
concretas siguen funcionando; la jerga (0,65) y las frases comprimidas (0,61) no bajan. El redactor no abría el cuaderno,
leía la hoja al final del encargo y casi nunca hacía el repaso que le pedía: se cambia cómo le llega la experiencia
(ADR 0125).

**Cómo se mide, corregido** (20-12-2026, aprobado por Juanjo). Había dos errores:

- **El «antes» salía demasiado bajo.** Se repartían entre cuatro semanas los pocos días en que una fuente llevaba apuntando
  (el juez, el revisor y el verificador empezaron el 07-12; el corrector tiene apuntes desde el 17-11). La lección del remate
  flojo pasaba así de 2,2 a 9,3 fallos por semana, cuando por noche eran casi los mismos (1,6 y 1,3). Ahora cada fuente se
  reparte entre los días en que ya apuntaba, el «ahora» solo cuenta las que ya apuntaban antes, y las dos cifras se calculan
  al mirarlas, no se guardan. La lección 13, del cronista, pasa de «1,4 → 1,6» a «7,0 → 1,6»: sí funciona. El informe da las
  correcciones por semana y cuenta también las noches sin ninguna.
- **Al guionista no se le podía medir por fallos.** El juez explica cada noche por qué descarta cuatro de sus cinco guiones:
  son unas cuatro correcciones por noche, escriba como escriba. Se mide con la nota media que el juez da a los cinco (remate,
  claridad o gracia, según la lección), que ya se guardaba en `vinetas/FECHA.json`. Es sensible: al pasar de Opus a Fable
  (ADR 0086), el remate subió de 6,15 a 6,72. Con las primeras lecciones, de 6,65 a 6,78: sin cambio claro.

Los tipos de las correcciones anteriores al 06-12 están deducidos de la explicación del corrector: el «antes» de los que casi
no reconocía (el titular que dice más que el cuerpo, la IA como persona) puede quedarse corto.

**La lección del remate, rehecha con datos** (20-12-2026). En las 165 propuestas puntuadas del 17-11 al 19-12-2026, la última
frase de seis palabras o menos saca un 7,2 de media en remate (52 propuestas); la de siete a nueve, un 6,9 (43); la de diez o
más, un 6,4 (40), y el remate mudo, un 6,2 (30). La lección pedía tapar la última viñeta; ahora pide además una medida que se
puede contar, como las que le funcionaron al redactor. El encargo deja de obligar a los remates mudos (ADR 0024). Es una
relación, no una prueba de causa: se valida a los 28 días (17-01-2027) con la nota media del remate, que tiene que subir
medio punto desde 6,7; si no, se cambia el enfoque.
