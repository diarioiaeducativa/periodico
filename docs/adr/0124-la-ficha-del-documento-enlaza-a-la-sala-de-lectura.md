# 124. La ficha del documento enlaza a la Sala de lectura

Fecha: 2026-12-12 · Estado: aceptado

## Contexto

La ficha «El documento» de los artículos de la Biblioteca termina con «Leer el documento:», el original y el mensaje
del tema «Biblioteca digital» de ChatGPT-IA-edu en Telegram (ADR 0099). Desde diciembre de 2026 los documentos de ese
tema se leen también en la Sala de lectura (<https://chatgpt-ia-edu.github.io/biblioteca/>), una web en la que se
abren en el navegador, sin la aplicación de Telegram ni descargar el archivo. Juanjo preguntó si cambiar el enlace
a la Biblioteca por el de la Sala o poner los dos; se le recomendó dejar solo el de la Sala, y lo aprobó («hazlo»).

## Decisión

- **El segundo enlace de la ficha lleva a la Sala** («en la Sala de lectura de ChatGPT-IA-edu»), a la dirección del
  documento (`#libro=<número del mensaje>`, el mismo `mensaje.id` que guarda el artículo) y en el idioma de la página
  (`?lang=ca`, `gl`, `eu` o `en`; el castellano, sin parámetro). Lo hace `url_sala()` en `generar.py`.
- **El mensaje de Telegram no se enlaza además**: la ficha de cada documento en la Sala tiene un botón que lleva a
  él («Al grupo»), y tres enlaces en la misma línea son demasiados.
- **Solo si la Sala tiene el documento.** La Sala deja fuera lo que no es un documento (una publicación reenviada,
  una noticia); entonces la ficha enlaza al mensaje, como antes. `generar.py` no se conecta a internet: la lista de lo
  que tiene la Sala la guarda `scripts/sala-lectura.py` en `cache/sala-lectura.json`, y la lanza `noche.sh` al
  empezar. Si la Sala no responde, se queda la lista anterior; sin lista, todas las fichas enlazan a Telegram.
- **La web se llama «Sala de lectura»**, no «Biblioteca digital», que es el nombre del tema de Telegram (lo mismo
  hace la propia Sala). En euskera, «Irakurketa-gela»; en inglés, «Reading room», como en la Sala.

## Evidencia y validación

- El 12-12-2026 la Sala tenía 140 documentos. De los 14 artículos de la Biblioteca publicados, 13 están en ella; el
  que no («AI Literacy: Building Knowledge and Skills for Canadians», mensaje 54533) es una publicación reenviada con
  un enlace, y sigue enlazando a Telegram.
- El sitio generado con el cambio da la línea nueva en los cinco idiomas, con el `?lang=` de cada uno. La dirección
  `?lang=ca#libro=54678` abre en Firefox, en móvil, la ficha del documento en catalán.

## Riesgos

- Si un documento entra en la Sala después de la noche en que sale su artículo, la ficha enlaza a Telegram hasta la
  noche siguiente. La Sala lo añade en cuanto el bot publica el documento, antes de que el diario lo cuente.
- Si la Sala cambiara la forma de sus direcciones (`#libro=`), los enlaces dejarían de llevar al documento:
  `revisar-enlaces.py` comprueba la página, no el ancla.
