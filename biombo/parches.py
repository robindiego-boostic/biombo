"""Correcciones a veil-proxy 0.3.2, encontradas en uso real. Cada una es minima y no hace
nada si veil ya cambio esa parte."""

from __future__ import annotations

import hashlib
import os
import re


def raiz() -> str:
    """Donde viven las bovedas de Biombo: fuera de carpetas sincronizadas (Drive, OneDrive)."""
    return os.path.abspath(os.environ.get("BIOMBO_RAIZ", os.path.join(os.path.expanduser("~"), ".biombo")))


def cliente_de(home: str | None) -> str | None:
    """Si VEIL_HOME es la boveda de un cliente de Biombo, devuelve su id."""
    if not home:
        return None
    clientes = os.path.normcase(os.path.abspath(os.path.join(raiz(), "clientes")))
    home = os.path.normcase(os.path.abspath(home))
    if os.path.dirname(home) == clientes:
        return os.path.basename(home)
    return None


def servicio(cid: str) -> str:
    """Nombre del almacen de llaves del cliente. Lleva una huella de la raiz: dos instalaciones
    de Biombo con un cliente del mismo nombre no comparten llave."""
    huella = hashlib.sha256(os.path.normcase(os.path.abspath(raiz())).encode()).hexdigest()[:8]
    return f"biombo-{huella}-{cid}"


def llave_por_cliente(keys_module) -> None:
    """Falla de diseno (ISO/IEC 27001 A.5.3, separacion): veil guarda UNA llave para todas
    las bovedas (Credential Manager «veil:vault-key»). Correccion: cada boveda de cliente usa
    su propio servicio de llaves en el almacen seguro del sistema (nunca junto a la boveda).
    Un proceso de veil con VEIL_HOME de cliente que no pueda aplicarlo NO debe seguir."""
    cid = cliente_de(os.environ.get("VEIL_HOME"))
    if cid is None:
        return
    if getattr(keys_module, "SERVICE", None) not in ("veil", servicio(cid)):
        raise RuntimeError("veil cambio su almacen de llaves: Biombo no puede separar este cliente")
    keys_module.SERVICE = servicio(cid)


_ESC = re.compile(r"\\([0-7]{3})|\\x([0-9a-fA-F]{2})")


def decodificar_escapes(m: re.Match) -> str:
    """Reemplazo de decode._bytes_escapes. Bug de veil: `\\777` (octal 511) no es un byte y
    revienta con ValueError; el proxy devuelve 502 en cada pedido de Claude Code. Correccion:
    se decodifica cada tramo valido y un octal mayor a 377 se deja literal, sin perder los
    bytes validos que lo rodean (un dato escondido en escapes sigue saliendo a la luz)."""
    partes, buf = [], bytearray()

    def vaciar():
        if buf:
            try:
                partes.append(buf.decode("utf-8"))
            except UnicodeDecodeError:
                partes.append(buf.decode("latin-1"))
            buf.clear()

    for esc in _ESC.finditer(m.group()):
        valor = int(esc.group(1), 8) if esc.group(1) else int(esc.group(2), 16)
        if valor > 255:
            vaciar()
            partes.append(esc.group())
        else:
            buf.append(valor)
    vaciar()
    return "".join(partes)


def aplicar() -> None:
    from veil import decode
    if hasattr(decode, "_bytes_escapes"):
        decode._bytes_escapes = decodificar_escapes
