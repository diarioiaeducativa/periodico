# 120. Los avisos de los grupos que no valen no se pierden en silencio

Fecha: 2026-12-10 · Estado: aceptado

## Contexto

El 10-12-2026 el número 39 salió a su hora, pero el bot no lo anunció en los grupos. El agente de los avisos había
escrito `avisos/2026-12-10.json` sin cerrar el apartado de los grupos (le faltaba una llave antes de `instagram`). La
noche lo vio y lo repitió una vez, pero el segundo salió con el mismo fallo y nadie lo volvió a mirar. A las 6:50,
`publicar-nas.sh` no pudo ponerle la cabecera ni la lista de privados, lo dejó en el registro como un AVISO más y se
lo dio al bot tal cual. El bot no puede leerlo, lo toma por «no hay avisos» y no dice nada. Juanjo se dio cuenta a las
7:09; se arregló a mano y salió a las 7:10. Juanjo: «no quiero que algo así se repita».

Había además un hueco general: `agente()` guarda antes una copia de los JSON del número y, si el agente rompe uno,
vuelve a ella y lo repite (ADR 0076); pero un JSON que el agente crea, como los avisos, que son nuevos cada noche, no
estaba en la copia, y si salía roto se quedaba así.

Los agentes de la noche no tienen terminal (ADR 0061), así que no pueden comprobar ellos mismos que su JSON se lee: lo
tiene que comprobar un programa.

## Decisión

Tres redes, de la noche a la publicación:

1. **`agente()` mira también los JSON que crea** (`scripts/noche.sh`): uno nuevo que no se lee se borra, que es como
   estaba antes del agente, y el agente se repite una vez, como con los que ya existían. Vale para todos los agentes de
   la noche. Antes de darlo por roto se vuelve a mirar a los 10 segundos, porque la traducción va a la vez que los
   avisos y su agente puede estar escribiendo el suyo justo entonces.
2. **`comprobar_avisos`**, tras escribir los avisos (también en los días sin piezas de la redacción): si no valen
   (`scripts/avisos-comprobar.py`: se leen, están los tres grupos y cada uno lleva saludo y de dos a tres puntos), el
   agente los escribe otra vez; si siguen sin valer, `incidencia` al reparador (ADR 0087), que los arregla antes de las
   6:40 sin cambiar lo que dicen.
3. **A las 6:50, `publicar-nas.sh` no le da al bot unos avisos que no valen**, o que faltan: abre una incidencia. El
   reparador avisa a Juanjo enseguida (ya no le da tiempo antes de publicar), espera a que salga el número, los
   arregla y, al aplicarlo, se los da al bot (`entregar_avisos()` en `scripts/reparador.py`) con su cabecera y sus
   privados, si el bot aún no ha anunciado el número y es antes de las 12:00, que es hasta cuando los publica.
   También si el reparador lo pide en su informe (`reintentar: avisos`).

`scripts/avisos-comprobar.py` está entre lo que el reparador no puede tocar, para que no lo afloje para darse por
bueno.

## Alternativas descartadas

- **Cerrar las llaves que falten con un programa**: el 10-12-2026 la llave que faltaba iba en medio; cerrarla al final
  habría dejado el texto de Instagram dentro de los grupos. Arreglar un JSON roto sin entenderlo es frágil: lo hace el
  reparador, que sí lo entiende, y un programa comprueba el resultado.
- **Que el bot avise cuando no puede leer los avisos**: es otro proyecto y llegaría a las 7:00, tarde para arreglarlo
  con calma; con estas redes, un aviso roto no llega al bot.

## Cómo se comprobó

- `avisos-comprobar.py` con el archivo roto del 10-12-2026, el arreglado, uno vacío, uno que falta, sin un grupo, con
  un solo punto, sin saludo y con `instagram` dentro de los grupos: solo pasa el arreglado.
- `agente()` y `comprobar_avisos` con un agente simulado en una copia: roto y luego bueno (se repite y vale); roto
  cuatro veces (dos agentes con su repetición y la incidencia, con el motivo «no existe»); `instagram` dentro y luego
  bueno (lo repite `comprobar_avisos`); un JSON de otro agente que está a medio escribir al acabar (no se toca); bueno
  a la primera (una sola llamada).
- `entregar_avisos()` con una carpeta de bot de prueba y la hora simulada: lo entrega arreglado a las 7:20; no, si el
  bot ya lo había publicado, a las 12:30, al día siguiente, si sigue roto, si lo cambiado es otra cosa o antes de
  publicar.
