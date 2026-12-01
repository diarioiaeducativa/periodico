# 112. Suplencia: si Fable llega a su tope semanal, la viñeta la hace Opus

Fecha: 2026-12-01 · Estado: aceptado

## Contexto

La viñeta la escriben el guionista y el juez de humor con Claude Fable (ADR 0086), que tiene un límite semanal propio
dentro de la suscripción. Si ese límite se agota, sus dos pasos fallan y el número sale con una viñeta de reserva
(ADR 0068), que se gasta. El 01-12-2026 Juanjo encargó que los agentes del NAS se comporten más como una sociedad,
con suplencias: si un vecino no puede trabajar porque su modelo ha llegado al tope, lo hace otro del gremio más
cercano (Vilamussol, ADR 0005).

## Decisión

`noche.sh` y `vineta-reserva.sh` miran, después de fijar el modelo de la viñeta, el archivo `agua.json` que el aguador
de Vilamussol deja junto a la configuración de los avisos (`~/.config/avisar-juanjo/agua.json`, que el contenedor ya
tiene montado). Si dice que Fable tiene suplente, la viñeta se hace con ese modelo (hoy, Opus, cuando Fable pasa del
97 % de su límite semanal) y queda anotado en el registro: «suplencia: … la viñeta la hace …». Sin ese archivo, o si
no se puede leer, no cambia nada.

En `noche.sh` va después del `git pull`, no junto a la definición del modelo: bash lee el programa a medida que lo
ejecuta, y añadir líneas por encima de la que trae lo último de GitHub movería lo que está leyendo esa misma noche.

## Consecuencias

- El día de la suplencia, la nota del modelo de `publicar-nas.sh` sigue diciendo «en la viñeta, Claude Fable»: no se
  ha cambiado. Lo que de verdad se usó está en el registro de la noche y en Vilamussol.
- El umbral y el suplente se cambian en el censo de Vilamussol (`vecindad.agua.suplencias`), no aquí.

## Validación

`bash -n` de los dos programas. Con un `agua.json` de prueba que da suplente a Fable, la línea deja `FABLE` en Opus y
escribe la anotación; sin archivo, `FABLE` no cambia. No se ha visto aún con el límite agotado de verdad.
