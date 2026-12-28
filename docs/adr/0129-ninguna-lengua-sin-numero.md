# 129. Ninguna lengua se queda sin número

Fecha: 2026-12-28 · Estado: aceptado

## Contexto

La edición gallega salió sin los números con fecha de conversaciones 02-12-2026 y, hasta que se arregló a mano antes de
publicar, 27-12-2026. En los dos casos la traducción estaba entera, pero el traductor se había dejado el campo
`hay_edicion`, y el generador trataba ese día como si no hubiera edición, sin decirlo. La comprobación de las
traducciones (ADR 0026) no miraba ese campo. El revisor de dibujos sí falló («esa página usa el castellano») y retiró
los dibujos gallegos, pero nadie supo que faltaba el número. Juanjo: «no puede ser que una edicion de un idioma no
salga, hay qeu hacer lo posible por evitarlo y que no vuelva a pasar».

## Decisión

1. **El generador nunca descarta un número por su traducción** (`leer_traducido()` en `generar.py`). Las marcas `hay_…`
   son siempre las del original. Si la traducción no se puede leer o no trae las mismas piezas, los mismos breves o los
   mismos apartados, sale ese contenido en castellano, con un AVISO en el registro, que llega al reparador.
2. **La comprobación de las traducciones repone esas marcas** en el archivo traducido (`idiomas.py comprobar`).
3. **Un control del resultado** (`idiomas.py salen FECHA`): en el sitio ya generado, cada lengua tiene que tener el
   número, las mismas páginas que el castellano y el número en su portada. Se pasa de madrugada (`noche.sh`), con horas
   para que el reparador lo arregle, y otra vez antes de subir (`publicar-nas.sh`). Si aun así falta algo, se publica lo
   que hay y se abre una incidencia: retener las cinco por una dejaría a todas sin número.

El número del 02-12-2026 se ha recuperado en gallego, con sus seis dibujos. Los números gallegos posteriores suben uno.

## Cómo se validó

- En una copia, con el último número y tres traducciones estropeadas a propósito (JSON cortado en euskera, sin
  `hay_edicion` en gallego y una pieza de menos en inglés): el número sale entero en las cinco, y el gallego, traducido.
- Al borrar una página de número del sitio, `idiomas.py salen` lo dice y termina con 1.
- Con los datos reales, castellano, catalán, euskera e inglés quedan idénticos a antes, y `salen`, sin fecha, no
  encuentra faltas en ningún número.
- Pendiente: la primera noche real, la del número del 29-12-2026.
