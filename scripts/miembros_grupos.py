#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Cuántos miembros tienen los grupos y cuántos entraron en el año, para las cifras de fin de año (ADR 0108).

    ~/.local/share/telegram-cuenta/venv/bin/python scripts/miembros_grupos.py 2026

Los miembros no están en los mensajes del bot: los da Telegram, con la cuenta de Juanjo (que administra
ChatGPT-IA-edu y Vibe Coding Educativo y es miembro de EduMedia-IAG), con la fecha en que entró cada persona.
Se ejecuta en el portátil, con la sesión y el entorno de Python de `~/.claude/skills/telegram/tg.py`, y solo desde la red de casa: Telegram
anula una sesión que ve a la vez desde dos IP. Guarda en `cifras/AÑO/miembros.json` solo totales, sin ningún dato de
nadie (el repositorio es público); `scripts/cifras_ano.py` los añade a las cifras.
"""
import asyncio
import datetime
import json
import pathlib
import subprocess
import sys

from telethon import TelegramClient, functions

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CRED = pathlib.Path.home() / ".config/credenciales/telegram-cuenta.json"
SESION = pathlib.Path.home() / ".config/credenciales/telegram-cuenta.session"
GRUPOS = {"chatgpt": "ChatGPTedu", "vce": "vceduca", "edumedia": "EduMediaIAG"}


def en_casa():
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=3", "jjdeharo@192.168.1.113", "true"],
                       capture_output=True, stdin=subprocess.DEVNULL)
    return r.returncode == 0


async def contar(ano):
    c = json.loads(CRED.read_text())
    cli = TelegramClient(str(SESION), int(c["api_id"]), c["api_hash"],
                         device_model="Claude Code (consultas)", system_version="Linux")
    grupos, ids = {}, {}
    async with cli:
        for clave, alias in GRUPOS.items():
            chat = await cli.get_entity(alias)
            ids[clave] = set()
            entraron = 0
            async for u in cli.iter_participants(chat):
                if u.bot:
                    continue
                ids[clave].add(u.id)
                d = getattr(getattr(u, "participant", None), "date", None)
                entraron += bool(d and d.year == ano)
            total = (await cli(functions.channels.GetFullChannelRequest(chat))).full_chat.participants_count
            grupos[clave] = {"total": total, "en_la_lista": len(ids[clave]), "entraron_en_el_ano": entraron}
    todos = set().union(*ids.values())
    en = [sum(i in s for s in ids.values()) for i in todos]
    return {"fecha": datetime.date.today().isoformat(), "grupos": grupos,
            "conjunto": {"fecha": datetime.date.today().isoformat(), "total": len(todos),
                         "en_dos_o_mas": sum(n >= 2 for n in en), "en_los_tres": sum(n == 3 for n in en)}}


def main():
    ano = int(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today().year
    if not en_casa():
        sys.exit("Fuera de la red de casa: no uso la sesión de Telegram (la anularía).")
    datos = asyncio.run(contar(ano))
    sal = RAIZ / "cifras" / str(ano) / "miembros.json"
    sal.parent.mkdir(parents=True, exist_ok=True)
    sal.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(sal.relative_to(RAIZ), json.dumps(datos, ensure_ascii=False))


if __name__ == "__main__":
    main()
