"""Corre al arrancar Python (biombo.pth). No carga nada: deja un gancho que actua solo
cuando un proceso importa veil.keys (llave por cliente) o veil.detect (reglas)."""

import os
import sys


def _arrancar() -> None:
    import importlib.abc
    import importlib.machinery

    pendientes = {"veil.keys", "veil.detect"}

    def al_cargar(nombre, modulo):
        # Falla CERRADA: si Biombo no puede aplicar sus reglas o la llave del cliente, veil no
        # arranca. Mejor un Claude Code que no conecta que un RUC que sale sin tapar.
        try:
            if nombre == "veil.keys":
                from biombo.parches import llave_por_cliente
                llave_por_cliente(modulo)
            elif os.environ.get("BIOMBO_REGLAS", "").strip().lower() != "off":
                from biombo import activar
                activar()
        except Exception as e:
            print(f"biombo: ERROR al aplicar {nombre} ({type(e).__name__}: {e}). "
                  "Se detiene veil para no enviar datos sin tapar.", file=sys.stderr)
            raise

    class _Gancho(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path, target=None):
            if name not in pendientes:
                return None
            pendientes.discard(name)
            if not pendientes:
                sys.meta_path.remove(self)
            spec = importlib.machinery.PathFinder.find_spec(name, path)
            if spec is None:
                return None
            original = spec.loader.exec_module

            def exec_module(module, _original=original, _nombre=name):
                _original(module)
                al_cargar(_nombre, module)

            spec.loader.exec_module = exec_module
            return spec

    sys.meta_path.insert(0, _Gancho())


_arrancar()
