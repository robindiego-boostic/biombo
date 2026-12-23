"""Biombo: tapa los datos de tus clientes antes de que lleguen a la IA.

Capa sobre veil-proxy (motor de seudonimizacion local, Apache-2.0):
  - reconocedores de Peru y Latinoamerica en formato Presidio (reconocedores/*.yaml);
  - una boveda y una llave por cliente (clientes.py);
  - correcciones a veil 0.3.2 (parches.py).
Las reglas se suman a `veil.detect.PATTERNS` cuando un proceso importa veil (biombo.pth),
sin modificar el codigo de veil. BIOMBO_REGLAS=pe,latam elige paquetes; =off los apaga.
"""

from __future__ import annotations

import glob
import os
import re

__version__ = "0.2.2"
_DIR = os.path.join(os.path.dirname(__file__), "reconocedores")


def paquetes_disponibles() -> list[str]:
    return sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(_DIR, "*.yaml")))


def alias(entidad: str) -> str:
    """PE_RUC -> ruc, PE_RAZON_SOCIAL -> razon_social: el prefijo que vera el modelo."""
    return entidad.split("_", 1)[1].lower() if "_" in entidad else entidad.lower()


def cargar(paquetes=None) -> list[tuple[str, re.Pattern, object]]:
    """Lee los YAML (formato Presidio) y devuelve reglas en el formato de veil."""
    import yaml
    from .validadores import VALIDADORES
    if paquetes is None:
        env = os.environ.get("BIOMBO_REGLAS", "").strip()
        paquetes = [p for p in env.split(",") if p.strip()] if env else paquetes_disponibles()
    reglas = []
    for p in paquetes:
        ruta = p if p.endswith((".yaml", ".yml")) and os.path.exists(p) else os.path.join(_DIR, f"{p.strip()}.yaml")
        if not os.path.exists(ruta):
            raise FileNotFoundError(f"biombo: no existe el paquete de reconocedores «{p}»")
        with open(ruta, encoding="utf-8") as f:
            doc = yaml.safe_load(f)
        for r in doc["recognizers"]:
            ent = r["supported_entity"]
            for pat in r["patterns"]:
                reglas.append((alias(ent), re.compile(pat["regex"]), VALIDADORES.get(ent)))
    return reglas


def activar(paquetes=None) -> int:
    """Suma las reglas a veil.detect.PATTERNS (una vez por proceso). Devuelve cuantas."""
    from veil import detect
    if getattr(detect, "_biombo_activas", None) is not None:
        return detect._biombo_activas
    from .parches import aplicar
    aplicar()
    nuevas = cargar(paquetes)
    detect.PATTERNS.extend(nuevas)
    detect._biombo_activas = len(nuevas)
    return len(nuevas)
