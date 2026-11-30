# 52. Aviso privado a quien ha aportado algo que sale en el número

Fecha: 2026-11-13 · Estado: aceptado

## Contexto

Quien ve su trabajo en el diario suele compartirlo, y eso trae lectores; pero nadie avisaba a las
personas cuyo recurso o documento salía en un número. Juanjo lo pidió el 13-11-2026 «para fomentar su
lectura y el interés», por privado y con un mensaje corto. Descartó la alternativa del agente de
mencionarlas en el aviso de cada grupo.

## Decisión

- **El diario dice a quién avisar; el bot escribe.** `scripts/avisos-personas.py`, que lanza
  `publicar-nas.sh` tras la cabecera de los avisos, añade a `avisos/<fecha>.json` una lista `personas`:
  el id de Telegram de cada una y las piezas que la cuentan, con su titular y su enlace en los cinco
  idiomas. Sin IA, con los datos del bot (`/bot-datos`):
  - Biblioteca: quien subió el documento (el «Aportado por Nombre (@usuario)» del mensaje del bot, o
    quien lo publicó si fue una persona). El diario no la nombra, pero el aviso le dice que su aportación
    tiene artículo.
  - Recursos del repositorio de VCE, en los artículos del repositorio o entre las fuentes de una pieza
    del redactor: quien lo dio de alta con el bot (`catalogo.json`).
  - Piezas del redactor: quien escribió el mensaje, solo si la pieza lo nombra en lo que se publica
    (titular, entradilla o cuerpo), es decir, si es el autor del recurso. A quien opina o pregunta el
    diario no lo nombra, así que no se le avisa. También el autor que nombra un anuncio de alta del bot.
    Vale el nombre completo de Telegram o el nombre con el primer apellido («Felip Sarroca i Gil» o «Felip
    Sarroca»), porque el redactor suele firmar así. Si el mensaje es el anuncio del bot de un recurso nuevo, que
    empieza por su autor («Nombre (@usuario) ha creado…»), se avisa a esa cuenta sin mirar el nombre: el bot solo
    anuncia así a quien lo creó.
  - Siempre que se puede, por el número de Telegram y no por el nombre: el catálogo del bot dice quién dio de alta
    cada recurso, y sus enlaces cortos (ja.cat…) se siguen hasta la dirección final, que es la que enlaza la pieza
    (`con_destinos()`, guardados en `cache/enlaces-catalogo.json`). (30-11-2026: Felip Sarroca se quedó sin aviso por
    la agencia de viajes en tren y por Traces, que dio de alta con su enlace corto y que el anuncio y la pieza
    nombraban de forma distinta. Probado contra todos los avisos mandados hasta ese día: solo cambian esos dos.)
  - «Hace un año» no avisa: cuenta lo que pasó entonces.
- **Un mensaje por persona y día**, con todas sus piezas, y un botón para no recibirlos más (ADR 0036 del bot).
- **Solo a quien ha hablado alguna vez con el bot**: Telegram no deja a un bot escribir primero a nadie.
  Quien sube documentos o da de alta recursos ya lo ha hecho, por privado con el bot.

- **Los recursos antiguos del repositorio** (15-11-2026). Los que se dieron de alta en la hoja y no con el bot no
  están en su catálogo, así que, al salir «del fondo» o como pieza de reserva, nadie recibía el aviso (ese día, los
  autores de GeoBreath y de un editor de cromos; se les avisó a mano). Juanjo: «sí, arréglalo así». Ahora, si un
  recurso no está en el catálogo, `avisos-personas.py` busca en los grupos quién compartió su enlace (también escrito
  sin https://) y lo da por autor solo si su nombre coincide con la autoría de la ficha; o la cuenta cuyo usuario es el
  de la web (usuario.github.io). Si no sale exactamente una cuenta, no avisa a nadie. Comprobado con todo lo publicado
  y la reserva: encuentra a los dos de ese día y a ninguno equivocado; a uno de la reserva (Pablo G. Guízar) no lo
  encuentra, porque su enlace no está en los grupos con su nombre.

## Consecuencias

- El diario sigue sin nombrar a quien solo sube un documento.
- Un nombre de Telegram distinto del que firma en el diario impide reconocer al autor de una pieza del
  redactor, salvo que el recurso esté en el catálogo; para Juan José de Haro hay una equivalencia fija. El nombre
  con el primer apellido sí se reconoce (`nombre_corto()`).
