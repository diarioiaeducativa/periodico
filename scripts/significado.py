# SPDX-License-Identifier: AGPL-3.0-or-later
"""El buscador de significados de los agentes (ADR 0104): vectores de EmbeddingGemma, sin cargar el modelo aquí.

- Los textos se los pide al servicio que ya comparten los bots en el NAS (`bot-significado`, ADR 0012 del Bot de
  IA Educativa), por la red de Docker (`SIGNIFICADO_URL`, por omisión http://significado:8000).
- Los vectores de los mensajes de los grupos son los del índice del bot (`$DATOS_BOT/<grupo>/indice/mensajes.npy`
  y `mensajes-ids.json`), el mismo modelo, puestos al día por el bot varias veces al día: aquí no se calcula nada.
  Le faltan los mensajes muy cortos y los de la Biblioteca de ChatGPT-IA-edu, que no hacen falta para buscar temas.
- Los de lo publicado se calculan aquí y se guardan en `cache/significado-publicado.npz` por la huella de su
  texto, con el de un texto fijo (la sonda): si el servicio deja de calcularlo igual, ha cambiado el modelo y se
  rehacen todos.

Se usa junto con el de palabras, fundiendo los puestos (`fundir`, RRF): medido en el diario, juntos aciertan más
que cada uno solo con lo publicado, y casi igual que el de significados con los mensajes (ADR 0103 y 0104). Todo
lo de aquí lanza una excepción si el servicio o el índice no responden: quien lo llama sigue solo con palabras.
"""
import hashlib
import json
import os
import pathlib
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
URL = os.environ.get("SIGNIFICADO_URL", "http://significado:8000")
DATOS = pathlib.Path(os.environ.get("DATOS_BOT", "/bot-datos"))
PUBLICADO = RAIZ / "cache" / "significado-publicado.npz"
SONDA = "Diario de IA Educativa: lo que se habla en los grupos de docentes, explicado cada mañana."
K = 60   # la constante de la fusión de puestos (RRF)


def vectores(ruta, textos, espera=600):
    """Los vectores de unos textos, normalizados (ruta: /consulta para lo que se busca, /pasajes para lo buscado)."""
    import numpy as np
    partes = []
    for i in range(0, len(textos), 16):
        pet = urllib.request.Request(URL + ruta, json.dumps({"textos": textos[i:i + 16]}).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(pet, timeout=espera) as r:
            partes.append(np.frombuffer(r.read(), dtype="<f4").reshape(-1, int(r.headers["X-Dim"])))
    V = np.vstack(partes)
    return V / np.linalg.norm(V, axis=1, keepdims=True)


def consulta(texto):
    return vectores("/consulta", [texto], espera=30)[0]


def pasaje(doc):
    """Lo que se compara de un documento publicado (buscar.documentos()): antetítulo, titular, entradilla y el
    principio del cuerpo."""
    return doc["texto"][:1000]


def publicado(docs):
    """Los vectores de lo publicado, en el orden de `docs`, y cuántos se han calculado ahora."""
    import numpy as np
    huellas = [hashlib.sha1(pasaje(d).encode()).hexdigest() for d in docs]
    guardados = {}
    sonda = None
    if PUBLICADO.exists():
        z = np.load(PUBLICADO)
        guardados = dict(zip(z["huellas"].tolist(), z["V"])) if "sonda" in z.files else {}
        sonda_vieja = z["sonda"] if "sonda" in z.files else None
    nuevos = [i for i, h in enumerate(huellas) if h not in guardados]
    if nuevos or not guardados:
        # Solo cuando hay que calcular algo se comprueba que el modelo sigue siendo el mismo
        sonda = vectores("/pasajes", [SONDA])[0]
        if guardados and not (sonda_vieja.shape == sonda.shape and float(sonda_vieja @ sonda) > 0.999):
            guardados = {}
            nuevos = list(range(len(docs)))
    if nuevos:
        for i, v in zip(nuevos, vectores("/pasajes", [pasaje(docs[i]) for i in nuevos])):
            guardados[huellas[i]] = v
        PUBLICADO.parent.mkdir(exist_ok=True)
        tmp = PUBLICADO.with_name(f"{PUBLICADO.stem}.{os.getpid()}.tmp.npz")   # varios agentes a la vez
        np.savez(tmp, huellas=np.array(list(guardados)), V=np.array(list(guardados.values())), sonda=sonda)
        os.replace(tmp, PUBLICADO)
    return np.array([guardados[h] for h in huellas]), len(nuevos)


def orden_publicado(docs, texto, validos=None):
    """Los índices de `docs` (o de los `validos`), del más parecido a `texto` al menos."""
    V, _ = publicado(docs)
    s = V @ consulta(texto)
    xs = range(len(docs)) if validos is None else validos
    return sorted(xs, key=lambda x: -float(s[x]))


def mensajes(grupo):
    """Los vectores del índice del bot para un grupo (leídos del disco a medida que hacen falta) y sus números."""
    import numpy as np
    carpeta = DATOS / grupo / "indice"
    ids = json.loads((carpeta / "mensajes-ids.json").read_text())
    V = np.load(carpeta / "mensajes.npy", mmap_mode="r")
    if len(ids) != len(V):
        raise ValueError(f"el índice del bot de {grupo} está a medio escribir")
    return V, ids


def orden_mensajes(texto, grupos, vale=None, maximo=500):
    """Los mensajes (grupo, id) más parecidos a `texto`, entre los grupos dados; `vale(grupo, id)` filtra."""
    import numpy as np
    q = consulta(texto)
    candidatos = []
    for g in grupos:
        V, ids = mensajes(g)
        s = np.asarray(V @ q)
        n = 0
        for i in np.argsort(-s):
            if vale is None or vale(g, ids[i]):
                candidatos.append((float(s[i]), g, ids[i]))
                n += 1
                if n >= maximo:
                    break
    candidatos.sort(reverse=True)
    return [(g, i) for _, g, i in candidatos[:maximo]]


def fundir(*ordenes):
    """Varios órdenes de lo mismo, en uno: suma de 1 / (K + puesto) en cada uno (RRF)."""
    nota = {}
    for orden in ordenes:
        for r, x in enumerate(orden):
            nota[x] = nota.get(x, 0) + 1 / (K + r)
    return sorted(nota, key=lambda x: -nota[x])
