# Cambios

## 0.2.2 (23 dic 2026)

- Windows: el proxy que enciende `abrir` ya no abre una ventana negra de terminal. Corre en una consola oculta
  y sigue encendido al cerrar el chat. Medido en Windows 11 con Windows Terminal.

## 0.2.1 (21 dic 2026)

- `abrir <carpeta> --solo-proxy`: enciende el proxy sin abrir Claude Code. Lo usa el aviso de inicio del kit de
  Boostic, que protege la carpeta del sistema entera.
- `semilla <carpeta> --datos <otra carpeta>`: aprende nombres de una carpeta de clientes que vive fuera.
- Probado con Claude Code 2.1.330 y una cuenta Claude por suscripción: el modelo recibió `ruc_…` y `company_…`.

## 0.2.0 (14 dic 2026)

- Nombre: Biombo (antes «veil-reglas»).
- Un cliente = bóveda, llave y proxy propios: `alta`, `abrir`, `cerrar`, `semilla`, `baja`, `inventario`.
- Llave por cliente en el almacén seguro del sistema. La baja destruye llave y bóveda.
- Reconocedores en formato YAML de Microsoft Presidio. Dígitos de control con python-stdnum.
- El CSV de semilla se borra apenas se siembra.
- Documento de alineación con ISO/IEC 27001:2022 e ISO/IEC 42001:2023.
- Falla cerrada: si no cargan las reglas o la llave del cliente, el proxy no arranca.
- `abrir` confirma que el puerto es del proxy de ese cliente (línea de comando y dueño del socket); si no, se niega.
- `baja` en orden verificado: detener proxy, desconectar Claude Code, destruir llave, borrar bóveda. Si un paso falla, no sigue.
- Ficha validada (id y puerto) antes de usarla en rutas.
- La semilla avisa qué archivos no pudo leer (.xls, .pdf, rotos).
- Revisado por Codex en 2 rondas.

### Pendiente conocido
- Cuentas de 13 a 20 dígitos sin separadores no tienen dígito de control: puede tapar de más.
- Respaldo de bóveda y llave con prueba de restauración (ISO A.8.13).
- Procedimiento de incidentes y plantilla de evaluación de impacto (ISO 42001 A.5).
- Rangos abiertos en python-stdnum, PyYAML y openpyxl.

## 0.1.0 (14 dic 2026)

- Reglas de Perú y Latinoamérica para veil-proxy 0.3.2.
- Corrección: error 502 en cada pedido de Claude Code (escape octal fuera de rango).
- Corrección: UTF-8 forzado en Windows.
