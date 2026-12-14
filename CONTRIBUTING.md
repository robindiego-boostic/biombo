# Contribuir a Biombo

## Agregar un país o un documento

1. Escribe el reconocedor en `biombo/reconocedores/<pais>.yaml`, en el formato YAML de
   Microsoft Presidio (`recognizers:` con `name`, `supported_language`,
   `supported_entity`, `patterns` y `context`). La entidad va con prefijo de país:
   `PE_RUC`, `MX_CURP`. El alias que ve el modelo sale de ahí: `ruc`, `curp`.
2. Si el documento tiene dígito de control, agrégalo en `biombo/validadores.py`. Usa
   [python-stdnum](https://github.com/arthurdejong/python-stdnum) si ya lo trae. Escribe
   el tuyo solo si no existe.
3. Agrega casos en `tests/test_reglas.py`: uno que debe taparse y uno parecido que no.
   Solo datos inventados o de empresas públicas, nunca de personas.
4. `python tests/test_reglas.py` tiene que pasar.

## Cambios al motor

Biombo no modifica veil-proxy: suma reglas y correcciones al cargar (`biombo/parches.py`).
Cada corrección explica el fallo, cómo se encontró y qué control de seguridad toca. Si
el motor arregla el fallo, la corrección debe dejar de actuar sola.

## Registro de cambios

Cada cambio de reglas va al `CHANGELOG.md` con su versión. Una regla nueva puede tapar
algo que antes pasaba: quien usa Biombo tiene que saberlo.
