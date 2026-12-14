"""Pruebas con datos FALSOS o publicos de empresas (nunca de personas reales).
Correr:  python tests/test_reglas.py   (sale 1 si algo falla)"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from biombo import alias, cargar  # noqa: E402
from biombo.parches import cliente_de, raiz  # noqa: E402
from biombo.validadores import VALIDADORES as V  # noqa: E402

FALLAS = []


def ok(cond, msg):
    if not cond:
        FALLAS.append(msg)


# Validadores (stdnum y propios): un valido conocido y uno alterado
ok(V["PE_RUC"]("20100047218") and not V["PE_RUC"]("20100047219"), "RUC")
ok(V["CL_RUT"]("11.111.111-1") and not V["CL_RUT"]("11.111.111-2"), "RUT")
ok(V["ES_NIF"]("12345678Z") and not V["ES_NIF"]("12345678A"), "DNI ES")
ok(V["MX_CLABE"]("032180000118359719") and not V["MX_CLABE"]("032180000118359718"), "CLABE")
ok(V["CO_NIT"]("800197268-4") and not V["CO_NIT"]("800197268-5"), "NIT")
ok(V["PE_CUENTA"]("191-12345678-0-12") and V["PE_CUENTA"]("200-3001234567"), "cuentas PE")
ok(not V["PE_CUENTA"]("2026-09-15") and not V["PE_CUENTA"]("1-234-567"), "fecha y miles no son cuenta")
ok(alias("PE_RAZON_SOCIAL") == "razon_social", "alias")

# Llave por cliente: solo bovedas bajo ~/.biombo/clientes/<id>
ok(cliente_de(os.path.join(raiz(), "clientes", "acme")) == "acme", "cliente_de reconoce boveda")
ok(cliente_de(os.path.expanduser("~/.veil")) is None, "cliente_de ignora veil global")

# Escapes: un octal fuera de rango no esconde los bytes validos de al lado
import re  # noqa: E402
from biombo.parches import decodificar_escapes  # noqa: E402
_m = re.match(r"(?:\\[0-7]{3}|\\x[0-9a-fA-F]{2})+", r"\303\251\777")
ok(decodificar_escapes(_m) == "é\\777", "escape: é + 777 literal")

# Minusculas en documentos con letras
ok(V["MX_CURP"]("hegg560427mveglr05".upper()) == V["MX_CURP"]("hegg560427mveglr05"), "CURP sin importar mayusculas")
ok(V["ES_NIF"]("12345678z"), "NIF en minuscula")


def tipos(texto):
    out = []
    for tipo, rx, val in cargar(["pe", "latam"]):
        for m in rx.finditer(texto):
            if val is None or val(m.group()):
                out.append((tipo, m.group()))
    return out


t = ("Transportes Andinos SAC (RUC 20100047218) pago a Ferreteria del Sur E.I.R.L. "
     "cta BCP 191-12345678-0-12, Interbank 200-3001234567, BBVA 0011-0123-0200456789, "
     "CCI 00219100234567804512, DNI 45678912, cel 987 654 321, +51 912345678. "
     "Monto S/ 200,000.00 el 2026-09-15, factura F001-245, 3 soles de capital.")
valores = {v for _, v in tipos(t)}
for esperado in ["20100047218", "191-12345678-0-12", "200-3001234567", "0011-0123-0200456789",
                 "00219100234567804512", "45678912", "987 654 321", "+51 912345678"]:
    ok(esperado in valores, f"debio tapar {esperado}")
ok(any(v.endswith("Andinos SAC") for v in valores), "razon social SAC")
ok(any("E.I.R.L." in v for v in valores), "razon social EIRL")
for no in ["200,000.00", "2026-09-15", "F001-245", "001-245"]:
    ok(no not in valores, f"no debio tapar {no}")

if FALLAS:
    print("FALLAS:\n  " + "\n  ".join(FALLAS))
    sys.exit(1)
print("OK: todas las pruebas pasan")
