"""Semilla: lo que ninguna regla puede adivinar (nombres de personas, empresas sin SAC/EIRL).

Las reglas de `reglas/*.json` tapan documentos y cuentas aunque nunca se hayan visto. Un
nombre propio no tiene forma fija: Veil solo lo tapa si lo conoce. Este modulo barre una
carpeta (xlsx, csv, txt), toma los nombres de las columnas de personas (cliente, proveedor,
titular, beneficiario, razon social...) y escribe `semilla-veil.csv` con los encabezados en
ingles que Veil entiende. Tambien guarda las cuentas y documentos que encuentre, para que el
mismo dato reciba siempre el mismo alias.

Uso:  biombo semilla <carpeta_del_cliente>   (el CSV intermedio se borra al sembrar)
Solo lectura sobre los datos. La salida contiene datos reales: no se comparte ni se sube.
"""

from __future__ import annotations

import csv
import os
import re
import sys
import unicodedata

COLS = ["full_name", "national_id", "tax_id", "iban", "phone", "company_name"]

# Cuentas: BCP 191-1234567-0-12 / 191-12345678-0-12, Interbank 200-3001234567,
# BBVA 0011-0123-0200123456 o 0011-0123-01-00123456, CCI de 20 digitos (con o sin guiones),
# Scotiabank 000-1234567, BanBif/Pichincha largos. Regla: 3-4 digitos, guion, bloques.
CUENTA_GUIONES = re.compile(r"(?<![\d-])\d{3,4}(?:-\d{1,12}){1,4}(?![\d-])")
CUENTA_PLANA = re.compile(r"(?<!\d)\d{13,20}(?!\d)")
RUC = re.compile(r"(?<!\d)(?:10|15|17|20)\d{9}(?!\d)")
DNI_ETIQUETA = re.compile(r"\bDNI\b\s*(?:N[°ºo.]*\s*)?[:#]?\s*(\d{8})(?!\d)", re.I)
CELULAR = re.compile(r"(?<![\d+])(?:\+?51[ -]?)?9\d{2}[ -]?\d{3}[ -]?\d{3}(?!\d)")
SUFIJO = r"S\.?\s?A\.?\s?C\.?|E\.?\s?I\.?\s?R\.?\s?L\.?|S\.?\s?R\.?\s?L\.?|S\.?\s?A\.?\s?A\.?|S\.?\s?A\.?"
PALABRA = r"[A-ZÁÉÍÓÚÑ0-9][\wÁÉÍÓÚÑáéíóúñ&.'-]*"
RAZON = re.compile(rf"((?:{PALABRA}\s+){{1,7}}?)({SUFIJO})(?![\w.])")
CABECERA_NOMBRE = re.compile(r"nombre|cliente|proveedor|beneficiario|titular|raz[oó]n\s*social|deudor|acreedor", re.I)
CABECERA_DNI = re.compile(r"\bdni\b|documento", re.I)
NO_NOMBRE = {"total", "subtotal", "saldo", "varios", "otros", "sunat", "igv", "itf", "comision", "comisión"}


def digitos(s: str) -> str:
    return re.sub(r"\D", "", s)


def es_cuenta(v: str) -> bool:
    d = digitos(v)
    if not 10 <= len(d) <= 20:
        return False
    if re.fullmatch(r"\d{1,3}(?:-\d{3})+", v):  # 1-234-567: miles, no cuenta
        return False
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):  # fecha ISO
        return False
    return True


def variantes_razon(nombre: str) -> set[str]:
    nombre = re.sub(r"\s+", " ", nombre).strip(" ,;:-")
    out = {nombre, nombre.upper()}
    base = re.sub(rf"\s*({SUFIJO})$", "", nombre, flags=re.I).strip(" ,")
    if base and base != nombre:
        for suf in ("SAC", "S.A.C.", "S.A.C", "EIRL", "E.I.R.L.", "SRL", "S.R.L.", "SA", "S.A.", "SAA", "S.A.A."):
            if re.sub(r"\W", "", suf).lower() == re.sub(r"\W", "", nombre[len(base):]).lower():
                for form in (base, base.upper(), base.title()):
                    out.add(f"{form} {suf}")
        if len(base.split()) >= 2:  # «Transportes Andinos» sin sufijo tambien identifica
            out |= {base, base.upper()}
    return {o for o in out if len(o) >= 4}


def celda(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def tablas(ruta: str):
    """Devuelve filas (listas de texto) por hoja/archivo. xlsx necesita openpyxl."""
    ext = os.path.splitext(ruta)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        for ws in wb.worksheets:
            yield [[celda(c) for c in fila] for fila in ws.iter_rows(values_only=True)]
    elif ext == ".csv":
        with open(ruta, encoding="utf-8-sig", errors="replace", newline="") as f:
            muestra = f.read(4096)
            f.seek(0)
            try:
                dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t|")
            except csv.Error:
                dialecto = csv.excel
            yield [list(map(celda, fila)) for fila in csv.reader(f, dialecto)]
    elif ext in (".txt", ".md"):
        with open(ruta, encoding="utf-8", errors="replace") as f:
            yield [[linea.rstrip("\n")] for linea in f]


def extraer(texto: str, filas: dict[str, set]) -> None:
    for m in CUENTA_GUIONES.finditer(texto):
        v = m.group(0)
        if es_cuenta(v):
            filas["iban"] |= {v, digitos(v)}
    for m in CUENTA_PLANA.finditer(texto):
        v = m.group(0)
        if not RUC.fullmatch(v):
            filas["iban"].add(v)
    for m in RUC.finditer(texto):
        filas["tax_id"].add(m.group(0))
    for m in DNI_ETIQUETA.finditer(texto):
        filas["national_id"].add(m.group(1))
    for m in CELULAR.finditer(texto):
        v = m.group(0)
        d = digitos(v)[-9:]
        filas["phone"] |= {v, d, f"{d[:3]} {d[3:6]} {d[6:]}", f"+51 {d[:3]} {d[3:6]} {d[6:]}"}
    for m in RAZON.finditer(texto):
        filas["company_name"] |= variantes_razon(m.group(0))


LEIBLES = (".xlsx", ".xlsm", ".csv", ".txt", ".md")
NO_LEIBLES = (".xls", ".xlsb", ".ods", ".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg")


def barrer(carpeta: str, omitidos: list | None = None) -> dict[str, set]:
    """omitidos recibe (archivo, motivo) de lo que NO se pudo leer: ahi los nombres no se aprenden."""
    omitidos = [] if omitidos is None else omitidos
    filas = {c: set() for c in COLS}
    for raiz, dirs, archivos in os.walk(carpeta):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for nombre in archivos:
            if nombre.startswith(("~$", ".")) or nombre == "semilla-veil.csv":
                continue
            ruta = os.path.join(raiz, nombre)
            ext = os.path.splitext(nombre)[1].lower()
            if ext in NO_LEIBLES:
                omitidos.append((ruta, f"formato {ext} no se lee: conviertelo a .xlsx o .csv"))
                continue
            if ext not in LEIBLES:
                continue
            try:
                for tabla in tablas(ruta):
                    cab_nombre, cab_dni, cabecera_vista = set(), set(), False
                    for i, fila in enumerate(tabla):
                        # Cabecera = primera fila (de las 10 primeras) con 2+ celdas de texto
                        # corto, sin numeros, y al menos una que nombre una columna de personas.
                        llenas = [v for v in fila if v]
                        if (not cabecera_vista and i < 10 and len(llenas) >= 2
                                and all(len(v) < 40 and not re.search(r"\d", v) for v in llenas)
                                and any(CABECERA_NOMBRE.search(v) or CABECERA_DNI.search(v) for v in llenas)):
                            cabecera_vista = True
                            for j, v in enumerate(fila):
                                if CABECERA_NOMBRE.search(v):
                                    cab_nombre.add(j)
                                if CABECERA_DNI.search(v):
                                    cab_dni.add(j)
                            continue
                        for j, v in enumerate(fila):
                            if not v:
                                continue
                            extraer(v, filas)
                            if j in cab_dni and re.fullmatch(r"\d{8}", v):
                                filas["national_id"].add(v)
                            if j in cab_nombre and not CABECERA_NOMBRE.search(v):
                                limpio = re.sub(r"\s+", " ", v).strip()
                                if re.search(rf"({SUFIJO})$", limpio):
                                    filas["company_name"] |= variantes_razon(limpio)
                                elif (2 <= len(limpio.split()) <= 6 and not re.search(r"\d", limpio)
                                      and limpio.lower() not in NO_NOMBRE):
                                    filas["full_name"] |= {limpio, limpio.upper(), limpio.title()}
            except ImportError:
                omitidos.append((ruta, "falta openpyxl: pip install openpyxl"))
            except Exception as e:  # un archivo roto no frena el resto, pero se reporta
                omitidos.append((ruta, f"no se pudo leer ({type(e).__name__})"))
    return filas


def escribir(filas: dict[str, set], salida: str) -> int:
    n = 0
    with open(salida, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for col in COLS:
            for v in sorted(filas[col]):
                w.writerow([v if c == col else "" for c in COLS])
                n += 1
    return n


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    carpeta = sys.argv[1]
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(carpeta, "semilla-veil.csv")
    filas = barrer(carpeta)
    n = escribir(filas, salida)
    resumen = ", ".join(f"{c}={len(filas[c])}" for c in COLS)
    print(f"semilla: {n} valores -> {salida}\n  {resumen}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
