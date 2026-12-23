"""Un cliente = una carpeta de trabajo + su propia boveda, su propia llave y su propio puerto.

  ~/.biombo/registro.json              inventario de clientes (sin datos personales)
  ~/.biombo/clientes/<id>/             boveda de veil del cliente (VEIL_HOME), fuera de Drive
  <carpeta>/.biombo.yaml               ficha del cliente (id, clasificacion, puerto). Sin secretos.
  <carpeta>/.claude/settings.local.json  la escribe veil init: Claude Code -> proxy del cliente

La llave de cada boveda vive en el almacen seguro del sistema con el nombre
«biombo-<id>» (ver parches.llave_por_cliente). La baja destruye boveda y llave.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import unicodedata

from .parches import raiz, servicio

CLASIFICACIONES = ("restringido", "confidencial", "interno")
PUERTO_BASE = 8800


def _veil() -> str:
    carpeta = os.path.dirname(sys.executable)
    for c in ("veil.exe", os.path.join("Scripts", "veil.exe"), "veil"):
        if os.path.exists(os.path.join(carpeta, c)):
            return os.path.join(carpeta, c)
    return shutil.which("veil") or "veil"


def _slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40] or "cliente"


def _registro() -> dict:
    ruta = os.path.join(raiz(), "registro.json")
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    return {"clientes": {}, "bajas": []}


def _guardar_registro(reg: dict) -> None:
    os.makedirs(raiz(), exist_ok=True)
    ruta = os.path.join(raiz(), "registro.json")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    os.replace(ruta + ".tmp", ruta)


def _ficha(carpeta: str) -> dict:
    ruta = os.path.join(carpeta, ".biombo.yaml")
    if not os.path.exists(ruta):
        raise SystemExit(f"biombo: {carpeta} no esta dada de alta (falta .biombo.yaml). Usa: biombo alta")
    import yaml
    with open(ruta, encoding="utf-8") as f:
        ficha = yaml.safe_load(f)
    # La ficha vive en una carpeta que otros pueden tocar: el id se valida antes de usarlo
    # en rutas (un «id: ..» haria que baja() borre fuera de la boveda).
    if not isinstance(ficha, dict) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", str(ficha.get("id", ""))):
        raise SystemExit(f"biombo: ficha invalida en {ruta} (id con caracteres no permitidos)")
    if not isinstance(ficha.get("puerto"), int) or not 1024 < ficha["puerto"] < 65536:
        raise SystemExit(f"biombo: ficha invalida en {ruta} (puerto)")
    return ficha


def _env(cid: str) -> dict:
    env = dict(os.environ)
    env["VEIL_HOME"] = os.path.join(raiz(), "clientes", cid)
    env["PYTHONUTF8"] = "1"  # veil en Windows escribe en cp1252 sin esto
    return env


def _puerto_libre(usados: set[int]) -> int:
    p = PUERTO_BASE
    while p in usados or _escuchando(p):
        p += 1
    return p


def _escuchando(puerto: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


def _correr(args, env) -> int:
    return subprocess.call(args, env=env)


def alta(carpeta: str, nombre: str | None, clasificacion: str, datos: str | None) -> int:
    carpeta = os.path.abspath(carpeta)
    if clasificacion not in CLASIFICACIONES:
        raise SystemExit(f"clasificacion debe ser una de: {', '.join(CLASIFICACIONES)}")
    reg = _registro()
    nombre = nombre or os.path.basename(carpeta)
    cid = _slug(nombre)
    if cid in reg["clientes"]:
        raise SystemExit(f"biombo: el cliente «{cid}» ya existe. Usa: biombo semilla {carpeta}")
    puerto = _puerto_libre({c["puerto"] for c in reg["clientes"].values()})
    home = os.path.join(raiz(), "clientes", cid)
    os.makedirs(home, exist_ok=True)
    env = _env(cid)

    print(f"== alta de «{nombre}» (id {cid}, puerto {puerto}, {clasificacion})")
    import yaml
    ficha = {"id": cid, "nombre": nombre, "clasificacion": clasificacion, "puerto": puerto,
             "alta": dt.date.today().isoformat(), "reglas": os.environ.get("BIOMBO_REGLAS", "todas")}
    with open(os.path.join(carpeta, ".biombo.yaml"), "w", encoding="utf-8") as f:
        f.write("# Ficha de Biombo. Sin secretos: la boveda y la llave viven fuera de esta carpeta.\n")
        yaml.safe_dump(ficha, f, allow_unicode=True, sort_keys=False)
    reg["clientes"][cid] = {"nombre": nombre, "carpeta": carpeta, "puerto": puerto,
                            "clasificacion": clasificacion, "alta": ficha["alta"]}
    _guardar_registro(reg)

    if semilla(carpeta, datos) != 0:
        return 1
    _correr([_veil(), "quasi", "redact"], env)
    if _correr([_veil(), "init", carpeta, "--port", str(puerto), "--no-detect"], env) != 0:
        return 1
    print("\nListo. Antes de usarlo con datos reales (checklist de alta):")
    print("  1. biombo probar <un archivo del cliente>   -> revisa que no quede nada sin tapar")
    print(f"  2. biombo abrir \"{carpeta}\"                -> abre Claude Code protegido")
    print("  3. Confirma la clasificacion con el dueno de los datos (el cliente), no solo tu.")
    return 0


def semilla(carpeta: str, datos: str | None = None) -> int:
    """Lee los Excel del cliente, ensena a veil los nombres y BORRA el CSV intermedio."""
    from .semilla import barrer, escribir, COLS
    ficha = _ficha(carpeta)
    env = _env(ficha["id"])
    csv_tmp = os.path.join(env["VEIL_HOME"], "semilla.tmp.csv")
    _borrar_csv_huerfano(ficha["id"])
    omitidos: list = []
    filas = barrer(datos or carpeta, omitidos)
    n = escribir(filas, csv_tmp)
    print(f"semilla: {n} valores ({', '.join(f'{c}={len(filas[c])}' for c in COLS)})")
    try:
        r = _correr([_veil(), "seed", "--no-remember", csv_tmp], env)
    finally:
        os.remove(csv_tmp)  # A.8.10: el CSV tiene datos reales; la boveda cifrada ya los guardo
    if omitidos:
        print(f"\nAVISO: {len(omitidos)} archivo(s) NO se leyeron. Los nombres de personas que esten ahi")
        print("NO se taparan (RUC, DNI con etiqueta, cuentas y razon social si, por regla):")
        for ruta, motivo in omitidos:
            print(f"  - {os.path.relpath(ruta, carpeta)}: {motivo}")
    return r


def _borrar_csv_huerfano(cid: str) -> None:
    """Si un corte de luz dejo el CSV de semilla, se borra antes de cualquier operacion."""
    resto = os.path.join(raiz(), "clientes", cid, "semilla.tmp.csv")
    if os.path.exists(resto):
        os.remove(resto)


def _pid(cid: str) -> int | None:
    ruta = os.path.join(raiz(), "clientes", cid, "proxy.pid")
    try:
        return int(open(ruta).read().strip())
    except (OSError, ValueError):
        return None


def _es_nuestro(cid: str, puerto: int, pid: int | None) -> bool:
    """El PID es el proxy de ESTE cliente: su linea de comando trae `proxy`, `--port <puerto>`
    y el pid-file de su boveda, y (en Windows) es el dueno del socket que escucha en el puerto.
    Ante cualquier duda devuelve False: abrir() se niega y baja() no destruye nada."""
    if not pid or pid <= 0:
        return False
    pid_file = os.path.normcase(os.path.join(raiz(), "clientes", cid, "proxy.pid"))
    if sys.platform == "win32":
        cmd = (f"$p=Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}';"
               f"$c=Get-NetTCPConnection -LocalPort {int(puerto)} -State Listen -ErrorAction SilentlyContinue;"
               "Write-Output (($c | Select-Object -First 1).OwningProcess);Write-Output $p.CommandLine")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           capture_output=True, text=True, errors="replace")
        lineas = r.stdout.splitlines()
        if len(lineas) < 2:
            return False
        dueno, linea = lineas[0].strip(), os.path.normcase(" ".join(lineas[1:]))
        return dueno == str(pid) and "proxy" in linea and f"--port {puerto}" in linea and pid_file in linea
    r = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], capture_output=True, text=True)
    linea = os.path.normcase(r.stdout)
    return r.returncode == 0 and "proxy" in linea and f"--port {puerto}" in linea and pid_file in linea


def abrir(carpeta: str, lanzar_claude: bool = True) -> int:
    ficha = _ficha(carpeta)
    cid, puerto = ficha["id"], int(ficha["puerto"])
    env = _env(cid)
    _borrar_csv_huerfano(cid)
    pid = _pid(cid)
    if _escuchando(puerto):
        if not _es_nuestro(cid, puerto, pid):
            print(f"biombo: el puerto {puerto} lo usa OTRO programa. No se abre Claude Code: tus datos")
            print("irian a ese programa. Cierra ese programa o da de alta de nuevo con otro puerto.")
            return 1
    else:
        log = open(os.path.join(env["VEIL_HOME"], "proxy.log"), "a", encoding="utf-8")
        # NO_WINDOW | NEW_PROCESS_GROUP, sin DETACHED: con DETACHED el lanzador veil.exe queda sin consola y el
        # python que arranca abre una consola NUEVA, visible (la ventana negra; medido 23 dic en Windows 11).
        # Con NO_WINDOW toda la cadena comparte una consola oculta y el proxy sigue vivo al cerrar el chat.
        flags = 0x08000000 | 0x00000200 if sys.platform == "win32" else 0
        subprocess.Popen([_veil(), "proxy", "--port", str(puerto),
                          "--pid-file", os.path.join(env["VEIL_HOME"], "proxy.pid")],
                         env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                         creationflags=flags, start_new_session=sys.platform != "win32")
        import time
        for _ in range(50):
            if _escuchando(puerto):
                break
            time.sleep(0.2)
        pid = _pid(cid)
        if not (_escuchando(puerto) and _es_nuestro(cid, puerto, pid)):
            print(f"biombo: el proxy de «{cid}» no arranco. Revisa {env['VEIL_HOME']}{os.sep}proxy.log")
            return 1
    print(f"biombo: proxy de «{cid}» activo en 127.0.0.1:{puerto} (pid {pid})")
    if lanzar_claude:
        # con VEIL_HOME del cliente: todo hijo (hooks, Python) usa SU boveda y SU llave
        return subprocess.call(["claude"], cwd=os.path.abspath(carpeta), env=env, shell=sys.platform == "win32")
    return 0


def cerrar(carpeta: str) -> int:
    ficha = _ficha(carpeta)
    cid, puerto = ficha["id"], int(ficha["puerto"])
    pid = _pid(cid)
    pid_file = os.path.join(raiz(), "clientes", cid, "proxy.pid")
    if not _es_nuestro(cid, puerto, pid):
        if _escuchando(puerto):
            # no sabemos quien escucha: no se mata nada y se avisa (baja() no seguira)
            print(f"biombo: ERROR, algo escucha en el puerto {puerto} y no se puede confirmar que sea")
            print(f"el proxy de «{cid}». Cierralo a mano y vuelve a intentar.")
            return 1
        if os.path.exists(pid_file):
            os.remove(pid_file)
        print(f"biombo: el proxy de «{cid}» no esta corriendo")
        return 0
    if sys.platform == "win32":
        subprocess.call(["taskkill", "/PID", str(pid), "/T", "/F"], stdout=subprocess.DEVNULL)
    else:
        import signal
        os.kill(pid, signal.SIGTERM)
    import time
    for _ in range(20):
        if not _es_nuestro(cid, puerto, pid) and not _escuchando(puerto):
            break
        time.sleep(0.25)
    else:
        print(f"biombo: ERROR, el proxy de «{cid}» (pid {pid}) sigue corriendo")
        return 1
    os.remove(pid_file)
    print(f"biombo: proxy de «{cid}» detenido")
    return 0


def _llaves_existen(cid: str) -> list[str]:
    srv = servicio(cid)
    if sys.platform == "win32":
        r = subprocess.run(["cmdkey", "/list"], capture_output=True, text=True, errors="replace")
        return [n for n in ("vault-key", "token-secret") if f"{srv}:{n}" in r.stdout]
    if sys.platform == "darwin":
        return [n for n in ("vault-key", "token-secret")
                if subprocess.call(["security", "find-generic-password", "-s", srv, "-a", n],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0]
    if shutil.which("secret-tool"):
        return [n for n in ("vault-key", "token-secret")
                if subprocess.run(["secret-tool", "lookup", "service", srv, "account", n],
                                  capture_output=True).stdout]
    return []


def _borrar_llaves(cid: str) -> bool:
    srv = servicio(cid)
    for nombre in _llaves_existen(cid):
        if sys.platform == "win32":
            subprocess.call(["cmdkey", f"/delete:{srv}:{nombre}"], stdout=subprocess.DEVNULL)
        elif sys.platform == "darwin":
            subprocess.call(["security", "delete-generic-password", "-s", srv, "-a", nombre],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.call(["secret-tool", "clear", "service", srv, "account", nombre])
    return not _llaves_existen(cid)


def _desconectar_claude(carpeta: str, puerto: int) -> None:
    """Quita de .claude/settings.local.json lo que puso veil init. Si falla, lanza error ANTES
    de destruir nada: una carpeta apuntando a un proxy muerto deja a Claude Code sin servicio."""
    ajustes = os.path.join(carpeta, ".claude", "settings.local.json")
    if not os.path.exists(ajustes):
        return
    with open(ajustes, encoding="utf-8") as f:
        cfg = json.load(f)
    # solo se quita lo que apunta a ESTE proxy (otro gateway del usuario se respeta)
    if cfg.get("env", {}).get("ANTHROPIC_BASE_URL", "").endswith(f"127.0.0.1:{puerto}"):
        cfg["env"].pop("ANTHROPIC_BASE_URL")
    for evento in ("PreToolUse", "PostToolUse"):
        ganchos = cfg.get("hooks", {}).get(evento)
        if ganchos:
            cfg["hooks"][evento] = [g for g in ganchos if f"--port {puerto}" not in json.dumps(g)]
            if not cfg["hooks"][evento]:
                cfg["hooks"].pop(evento)
    with open(ajustes + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    os.replace(ajustes + ".tmp", ajustes)


def baja(carpeta: str, motivo: str) -> int:
    """Fin de contrato. Orden: desconectar Claude Code, detener el proxy, destruir la llave
    (borrado criptografico, A.8.10), borrar la boveda, registrar. Cada paso se verifica; si
    uno falla, se detiene y lo dice. Los archivos del cliente en su carpeta NO se tocan."""
    carpeta = os.path.abspath(carpeta)
    ficha = _ficha(carpeta)
    cid = ficha["id"]
    if cerrar(carpeta) != 0:
        print("biombo: no se borro nada: primero hay que detener el proxy.")
        return 1
    try:
        _desconectar_claude(carpeta, int(ficha["puerto"]))
    except (OSError, ValueError) as e:
        print(f"biombo: ERROR, no pude editar .claude/settings.local.json ({e}). No se borro nada.")
        return 1
    if not _borrar_llaves(cid):
        print(f"biombo: ERROR, la llave «{servicio(cid)}» sigue en el sistema. No se borro la boveda.")
        return 1
    boveda = os.path.join(raiz(), "clientes", cid)
    import time
    errores: list = []
    for _ in range(20):  # Windows libera los archivos del proxy con retraso
        errores.clear()
        shutil.rmtree(boveda, onerror=lambda f, ruta, e: errores.append(f"{ruta}: {e[1]}"))
        if not os.path.exists(boveda):
            break
        time.sleep(0.5)
    else:
        print(f"biombo: AVISO, la llave ya se destruyo (la boveda es ilegible) pero no pude borrar {boveda}:")
        for e in errores[:5]:
            print(f"  {e}")
        print("Borrala a mano. El cliente sigue en el inventario hasta que se borre.")
        return 1
    os.remove(os.path.join(carpeta, ".biombo.yaml"))
    reg = _registro()
    reg["clientes"].pop(cid, None)
    reg["bajas"].append({"id": cid, "fecha": dt.date.today().isoformat(), "motivo": motivo})
    _guardar_registro(reg)
    print(f"biombo: baja de «{cid}» hecha. Llave y boveda destruidas, Claude Code desconectado.")
    print("Los archivos del cliente en su carpeta NO se borraron: eso es decision tuya.")
    return 0


def inventario() -> int:
    reg = _registro()
    if not reg["clientes"]:
        print("biombo: no hay clientes dados de alta")
        return 0
    print(f"{'cliente':<24} {'clasificacion':<13} {'puerto':<7} {'proxy':<8} {'alta':<11} carpeta")
    for cid, c in sorted(reg["clientes"].items()):
        estado = "activo" if _es_nuestro(cid, c["puerto"], _pid(cid)) else "-"
        print(f"{cid:<24} {c['clasificacion']:<13} {c['puerto']:<7} {estado:<8} {c['alta']:<11} {c['carpeta']}")
    if reg["bajas"]:
        print(f"\n{len(reg['bajas'])} baja(s) registradas")
    return 0
