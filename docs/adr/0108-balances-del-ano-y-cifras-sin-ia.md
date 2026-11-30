# 108. Los balances del año de cada grupo, con cifras calculadas sin IA

Fecha: 2026-11-30 · Estado: aceptado

## Contexto

El 21-11-2026 Juanjo acordó cerrar el año del diario con un balance de cada grupo y un número especial el 31 de
diciembre («de acuerdo lo haremos así»). Pidió que los tres balances salgan antes del 31, para que el especial cierre
el año de verdad, y eligió el orden: EduMedia-IAG el domingo 13, Vibe Coding Educativo el 20 y ChatGPT-IA-edu, el
grupo más grande, el 27. Añadió estadísticas del año («los miembros, los mensajes, la conversación que más
discusiones llevó»). El agente propuso calcularlas por programa, sin clasificaciones de personas, y repartirlas: las
de cada grupo en su balance y las de los tres juntos en el especial. El 30-11-2026 Juanjo aprobó también la forma del
especial («si»), que irá en su propio ADR cuando se construya.

## Decisión

- **Los balances sustituyen al reportaje de esos tres domingos.** `scripts/reportaje.sh` pregunta a
  `scripts/cifras_ano.py balance FECHA` si el sábado es de balance (el calendario, en `BALANCES`). Si lo es, el
  material de `semanas/FECHA.md` no son los mensajes de la semana, sino las cifras del año del grupo y un mapa del año
  (las conversaciones que reunieron a más personas, mes a mes, con su enlace); el resto lo buscan los agentes en el
  historial con los buscadores del diario (ADR 0061). Los mismos agentes del reportaje, con un añadido cada uno: el
  jefe elige de tres a cinco hilos del año, el reportero sigue `encargos/balance.md` (con más tiempo: 90 minutos) y el
  verificador comprueba las cifras contra el material, valor a valor. Un balance no compite con los reportajes de
  reserva (ADR 0028): el juez no se llama. Si el balance falla, sale el de reserva, como cualquier domingo.
- **Las cifras, por programa** (`scripts/cifras_ano.py AÑO --hasta FECHA`, en `cifras/AÑO/`): mensajes por mes, día
  y hora; personas distintas que han escrito y cuántas por primera vez; el mismo tramo del año anterior, o desde que
  existe el grupo si es más joven; las conversaciones con más respuestas y con más personas (un mensaje y todo lo que
  le responde, directa o indirectamente); las webs y los enlaces que más personas distintas han compartido; los
  mensajes por tema del grupo; y lo de los tres juntos. Las personas se cuentan por su cuenta de Telegram y sin los
  bots, y ninguna cifra dice quién escribe más.
- **Los miembros los da Telegram**, que no está en los mensajes del bot: `scripts/miembros_grupos.py`, con la cuenta
  de Juanjo y la sesión de su herramienta de Telegram, cuenta los miembros de cada grupo, cuántos de ellos entraron en
  el año (solo de quien sigue: quien entró y se fue no aparece) y cuántas personas distintas suman los tres. Corre en
  su portátil, porque la sesión no puede usarse desde dos IP, y su crontab lo lanza las tardes de los balances y el
  30-12 (`scripts/miembros-grupos.sh`), que lo sube al repositorio antes de la noche. Si el portátil está apagado, el
  balance usa el último recuento, que lleva su fecha. Al repositorio, público, solo van totales.
- **Solo `cifras/AÑO/miembros.json` se guarda en git**; lo demás de `cifras/` lo rehace el programa cada vez y se
  ignora, para que lo generado en el NAS no choque con el `git pull` de cada noche.

## Validación

- El 30-11-2026, con los mensajes de ese día: las cifras de los tres grupos y el mapa del año salen en el portátil y
  dentro del contenedor del NAS (Python 3.11), y los miembros, con la cuenta de Juanjo (4.088, 1.850 y 799; 5.241
  personas distintas entre los tres). Los meses cuadran con los recuentos directos del archivo del bot.
- Pendiente: una prueba completa de un balance con sus agentes, en una copia, antes del 12-12-2026.

## Consecuencias

- Los mensajes que no responden a nadie no entran en ninguna conversación: el recuento de respuestas se queda corto en
  los grupos donde se conversa sin citar. Es una medida de lo que se enlaza, y el encargo la llama así.
- Para otro año basta con cambiar `BALANCES` y el crontab del portátil.
