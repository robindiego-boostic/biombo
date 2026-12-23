"""biombo: tapa los datos de tus clientes antes de que lleguen a la IA.

Por cliente (cada uno con su boveda, su llave y su puerto):
  biombo alta <carpeta> [--nombre N] [--clasificacion restringido|confidencial|interno] [--datos <carpeta>]
  biombo abrir <carpeta> [--solo-proxy]   arranca su proxy (y abre Claude Code, salvo --solo-proxy)
  biombo cerrar <carpeta>       detiene su proxy
  biombo semilla <carpeta> [--datos <carpeta>]   vuelve a leer sus Excel (nombres nuevos)
  biombo baja <carpeta> --motivo "fin de contrato"   destruye boveda y llave
  biombo inventario             clientes, clasificacion, puerto, proxy activo

Utilidades:
  biombo probar [archivo]       que taparian los reconocedores (sin enviar nada)
  biombo reconocedores          paquetes disponibles
"""

from __future__ import annotations

import sys

from . import cargar, paquetes_disponibles


def _opt(argv, nombre, defecto=None):
    if nombre in argv:
        i = argv.index(nombre)
        valor = argv[i + 1]
        del argv[i:i + 2]
        return valor
    return defecto


def _ocultar(v: str) -> str:
    return v[:2] + "*" * max(0, len(v) - 4) + v[-2:] if len(v) > 4 else "****"


def probar(argv) -> int:
    carpeta = _opt(argv, "--cliente")
    texto = open(argv[0], encoding="utf-8").read() if argv else sys.stdin.read()
    if carpeta:
        # Prueba completa: el motor con la boveda del cliente (reglas + nombres aprendidos)
        import subprocess
        from .clientes import _env, _ficha, _veil
        env = _env(_ficha(carpeta)["id"])
        r = subprocess.run([_veil(), "redact"], input=texto, capture_output=True, text=True,
                           encoding="utf-8", env=env)
        print("Lo que veria el modelo:\n")
        print(r.stdout)
        return r.returncode
    hallazgos = []
    for tipo, rx, val in cargar():
        for m in rx.finditer(texto):
            if val is None or val(m.group()):
                hallazgos.append((m.start(), tipo, m.group()))
    for _, tipo, v in sorted(hallazgos):
        print(f"  {tipo:<14} {_ocultar(v)}")
    print(f"{len(hallazgos)} dato(s) que los reconocedores tapan. Nombres de personas: los tapa la semilla.")
    return 0


def main() -> int:
    from . import clientes
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, argv = argv[0], argv[1:]
    if cmd == "reconocedores":
        print("paquetes: " + ", ".join(paquetes_disponibles()) + "   (BIOMBO_REGLAS=pe,latam; off apaga)")
        return 0
    if cmd == "probar":
        return probar(argv)
    if cmd == "inventario":
        return clientes.inventario()
    if cmd == "alta":
        nombre = _opt(argv, "--nombre")
        clasif = _opt(argv, "--clasificacion", "confidencial")
        datos = _opt(argv, "--datos")
        return clientes.alta(argv[0], nombre, clasif, datos) if argv else _uso()
    if cmd == "baja":
        motivo = _opt(argv, "--motivo", "sin motivo")
        return clientes.baja(argv[0], motivo) if argv else _uso()
    if cmd == "abrir" and argv:
        # --solo-proxy: lo usa el hook de inicio del kit (la app de Claude ya está abierta)
        return clientes.abrir(argv[0], lanzar_claude="--solo-proxy" not in argv)
    if cmd == "semilla" and argv:
        return clientes.semilla(argv[0], _opt(argv, "--datos"))
    acciones = {"cerrar": clientes.cerrar}
    if cmd in acciones and argv:
        return acciones[cmd](argv[0])
    return _uso()


def _uso() -> int:
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
