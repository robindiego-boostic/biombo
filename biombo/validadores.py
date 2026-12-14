"""Digito de control por entidad. Usa python-stdnum (mantenido, probado) donde existe;
solo se escribe a mano lo que stdnum no trae (CLABE de Mexico, cuentas peruanas).
Un validador evita tapar montos o codigos que solo se parecen a un documento."""

from __future__ import annotations

import re

from stdnum.ar import cuit
from stdnum.cl import rut
from stdnum.co import nit
from stdnum.es import nie, dni
from stdnum.mx import curp, rfc
from stdnum.pe import ruc


def _d(v: str) -> str:
    return re.sub(r"\D", "", v)


def clabe_mx(v: str) -> bool:
    """CLABE: 18 digitos, pesos 3-7-1, modulo 10 (no esta en python-stdnum)."""
    d = _d(v)
    if len(d) != 18:
        return False
    s = sum((int(a) * (3, 7, 1)[i % 3]) % 10 for i, a in enumerate(d[:17]))
    return int(d[17]) == (10 - s % 10) % 10


def cuenta_pe(v: str) -> bool:
    """Bloques de digitos con guiones: 10 a 22 digitos. Descarta fechas y miles con guion."""
    if "-" not in v:
        return 13 <= len(_d(v)) <= 20
    d = _d(v)
    if not 10 <= len(d) <= 22:
        return False
    return not (re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) or re.fullmatch(r"\d{1,3}(?:-\d{3})+", v))


def _rfc(v: str) -> bool:
    # validate_check_digits: el RFC de persona moral no siempre trae digito verificable
    try:
        rfc.validate(v.upper(), validate_check_digits=False)
        return True
    except Exception:
        return False


VALIDADORES = {
    "PE_RUC": ruc.is_valid,
    "PE_CUENTA": cuenta_pe,
    "MX_RFC": _rfc,
    "MX_CURP": lambda v: curp.is_valid(v.upper()),
    "MX_CLABE": clabe_mx,
    "CO_NIT": nit.is_valid,
    "CL_RUT": rut.is_valid,
    "AR_CUIT": cuit.is_valid,
    "ES_NIF": lambda v: dni.is_valid(v.upper()) or nie.is_valid(v.upper()),
}
