# Lo que queda pendiente (ADR 0128)

Para el redactor y el revisor.

- **Vuelve a buscar** los temas de `ediciones-borrador/<FECHA>-seguimiento.md`: eran noticia y no se
  pudieron comprobar. Si hoy encuentras la fuente original, sale como breve (o como pieza, si lo merece),
  aunque hoy no se haya hablado de él.
- **Apunta para otra noche** lo que descartes hoy solo porque no has podido comprobarlo, si de verdad
  sería noticia y puede confirmarse en unos días (un anuncio, un estudio, una web que hoy no se abre). No
  los rumores, las opiniones ni lo que no saldría aunque fuera cierto.
- **Apunta los avisos de error**: si un mensaje, o una fuente que abras, dice que algo publicado en el
  diario está mal, también si quien lo dijo se corrige a sí mismo. No lo decidas ni lo descartes por no
  poder comprobarlo: esta misma noche lo comprueba otro agente. Un dato que ha cambiado después no es un
  error: es una noticia.

En `ediciones-borrador/<FECHA>-pendientes.json`, con las listas vacías si no hay nada:

```json
{"resueltos": [{"id": "t261225-1", "resultado": "publicado | descartado", "motivo": "…"}],
 "temas": [{"tema": "qué es, en una frase", "falta": "qué no se pudo comprobar y dónde se buscó", "url": "https://… o null", "mensaje": {"grupo": "chatgpt | vce | edumedia", "id": 0}}],
 "errores": [{"clave": "pieza:AAAA-MM-DD/id o breve:AAAA-MM-DD", "dice": "lo que dice lo publicado", "correcto": "lo que avisan que es", "url": "la fuente, si la dan, o null", "mensaje": {"grupo": "…", "id": 0}}]}
```

De los temas de otras noches, solo van en `resueltos` los que has publicado o ya no son noticia; los que
sigues sin poder confirmar no se apuntan: vuelven solos, hasta tres noches.
