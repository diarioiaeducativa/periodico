# 119. La experiencia de los agentes

Fecha: 2026-12-06 · Estado: aceptado

## Contexto

Cada agente de la noche empieza de cero. El corrector de estilo apunta cada noche qué cambia y por qué, pero nadie lo
leía: en veinte noches, 234 correcciones al redactor (11,7 por noche), casi siempre de lo mismo. Juanjo pidió que los
agentes «mejoren con el tiempo basado en su experiencia, como una persona», sin que «la experiencia crezca sin control»,
y aprobó empezar por el diario.

## Decisión

Para el agente, tres capas: sus instrucciones (`encargos/`), que mandan siempre, y dos de experiencia.

- **La hoja**: 300 palabras de lecciones y ejemplos, y 150 de costumbres (lecciones que ya funcionan). Va en cada encargo.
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
3. **Medir.** Cada lección guarda los fallos por semana de su tipo. A los 28 días, si han bajado, pasa a costumbre; si no,
   se reescribe, baja al cuaderno o se quita. Lo que funciona no se olvida por llevar tiempo sin fallar.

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

Pendiente. El 14-12-2026, con siete noches, se mira la media de correcciones al redactor (antes, 11,7): con 8 o menos,
mejora; con 12 o más, no, y se cambian las lecciones; en medio, se mira otra semana. Leer una lección no garantiza cumplirla, y una bajada puede deberse a otra cosa (otro modelo, otros temas).
