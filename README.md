# Biombo

**Tapa los datos de tus clientes antes de que lleguen a la IA.**

Trabajas con Claude Code sobre los Excel de tus clientes: conciliaciones, planillas,
cuentas por cobrar. Biombo se pone entre tu computadora y el modelo. Cambia cada RUC,
DNI, cuenta bancaria, CCI, razón social y nombre por un alias (`ruc_3uci`,
`razon_social_y8cv`) antes de que el texto salga. Cuando vuelve la respuesta, cambia
los alias por los datos reales. Claude trabaja con tu información sin ver los datos.

Cada cliente tiene **su propia bóveda, su propia llave y su propio proxy**. El mismo
RUC recibe alias distintos en cada cliente, y lo de un cliente no se puede leer desde
otro.

## Para quién

- Consultoras, contadores y outsourcing administrativo que procesan datos de terceros.
- Cualquier persona que quiera usar IA con datos de clientes sin enviarlos tal cual.

## Qué tapa

| País | Datos |
|---|---|
| Perú | RUC (con dígito de control), DNI (cuando dice «DNI»), cuentas BCP, Interbank, BBVA, Scotiabank y otras con guiones, CCI, celular, razón social SAC, EIRL, SRL, SAA, S.A. |
| México | RFC, CURP, CLABE |
| Colombia | NIT |
| Chile | RUT |
| Argentina | CUIT/CUIL |
| España | DNI y NIE |
| Todos | Correos, tarjetas, IBAN, IP públicas, claves de API (los trae el motor) |
| Nombres de personas | Los aprende de tus Excel: columnas cliente, proveedor, titular, beneficiario |

Los dígitos de control salen de [python-stdnum](https://github.com/arthurdejong/python-stdnum).
Un número que solo se parece a un RUC no se tapa por error.

## Uso

```text
biombo alta "C:\Clientes\Empresa X" --clasificacion confidencial
biombo abrir "C:\Clientes\Empresa X"        # arranca su proxy y abre Claude Code ahí
biombo cerrar "C:\Clientes\Empresa X"
biombo semilla "C:\Clientes\Empresa X"      # volver a leer sus Excel
biombo inventario                           # tus clientes y su estado
biombo baja "C:\Clientes\Empresa X" --motivo "fin de contrato"
```

`alta` lee los Excel de la carpeta, crea la bóveda del cliente en `~/.biombo/clientes/`
(fuera de Drive y OneDrive) y su llave en el almacén seguro del sistema (Administrador
de credenciales de Windows, Llavero de macOS o Secret Service en Linux). La carpeta del
cliente solo guarda una ficha sin secretos (`.biombo.yaml`).

`baja` destruye primero la llave y después la bóveda. Sin llave, lo que quede es ilegible.

### Probar antes de confiar

```text
biombo probar archivo.txt --cliente "C:\Clientes\Empresa X"   # el texto tal como lo vería el modelo
```

Haz esta prueba con un archivo real de cada cliente antes de trabajar. Sin `--cliente`,
solo lista lo que tapan los reconocedores, sin los nombres aprendidos de sus Excel.

## Instalar

Windows: descarga de [Releases](https://github.com/robindiego-boostic/biombo/releases/latest)
el archivo `.whl` y `instalar-windows.ps1`, ponlos en la misma carpeta y ejecuta el script
(clic derecho > Ejecutar con PowerShell). Instala Python si falta, crea el entorno y da de alta la
carpeta que elijas.

Manual (Windows, macOS o Linux, Python 3.11+):

```text
python -m venv ~/biombo-env
~/biombo-env/bin/pip install biombo-0.2.0-py3-none-any.whl
```

Necesitas [Claude Code](https://docs.claude.com/en/docs/claude-code). El chat web de
claude.ai **no** pasa por Biombo.

## Cómo está hecho (y qué no inventamos)

- **Motor:** [veil-proxy](https://github.com/lemonadesaltbagel/veil) (Apache-2.0): proxy
  local, bóveda cifrada, alias y reversión. Biombo no lo modifica: le suma reglas y
  correcciones al cargar.
- **Reconocedores:** escritos en el formato YAML de
  [Microsoft Presidio](https://github.com/microsoft/presidio), el estándar abierto de
  detección de datos personales. El mismo archivo carga en Presidio. Vamos a proponer
  los de Perú para Presidio: hoy no tiene ninguno de Latinoamérica.
- **Cómo se engancha:** un archivo `biombo.pth` corre al iniciar cada Python del entorno,
  pero solo actúa cuando un proceso importa veil. Por eso Biombo va en su propio entorno
  (`biombo-env`), no en el Python general de tu computadora.
- **Correcciones al motor (veil 0.3.2):**
  1. Una sola llave para todas las bóvedas: Biombo usa una por cliente.
  2. Error 502 en cada pedido de Claude Code (un escape `\777` rompía el decodificador).
  3. En Windows, archivos en cp1252: Biombo fuerza UTF-8.

## Alineación con ISO/IEC 27001:2022 e ISO/IEC 42001:2023

Biombo ayuda a implementar controles de referencia: enmascaramiento de datos (A.8.11),
privacidad y datos personales (A.5.34), criptografía con llave fuera de la bóveda
(A.8.24), separación por cliente, registro sin datos (A.8.15), eliminación segura
(A.8.10) y control del canal de IA (A.5.14). Detalle, límites y lo que le toca a cada
organización: [docs/ALINEACION-ISO.md](docs/ALINEACION-ISO.md).

Biombo no está certificado ni certifica a nadie. La certificación aplica a una
organización y su sistema de gestión, no a una herramienta.

## Límites (léelos)

- **Es seudonimización, no anonimización.** Los alias se revierten con la bóveda y su
  llave. Esto protege lo que sale hacia el modelo, no tus archivos.
- **Tapa por forma o por semilla.** Un nombre que no está en tus Excel, o un dato
  escrito de forma rara («cta 191 1234567 0 45» con espacios), puede pasar.
- **Solo Claude Code, solo en la carpeta del cliente.** Otros canales (chat web,
  correo, otras apps) no pasan por Biombo.
- **Prefiere tapar de más.** Un número de 13 a 20 dígitos sin separadores (una referencia,
  un código) puede salir como `cuenta_…`: no tiene dígito de control para distinguirlo.
- **Falla cerrado.** Si Biombo no puede cargar sus reglas o la llave del cliente, el proxy
  no arranca y Claude Code no conecta. Nunca envía sin tapar.
- **Archivos que no lee:** .xls, .pdf, .docx e imágenes. La semilla avisa cuáles. Los
  nombres que estén solo ahí no se tapan.
- **El proveedor del modelo sigue siendo tu proveedor.** Revisa sus términos de
  retención y entrenamiento, y díselo a tus clientes en tu contrato.
- **No es asesoría legal.** Tu obligación frente a la ley de datos personales de tu país
  sigue siendo tuya.

## Contribuir

Un país nuevo es un YAML en `biombo/reconocedores/` y, si tiene dígito de control, una
línea en `biombo/validadores.py`. Con pruebas en `tests/` (solo datos falsos o de
empresas públicas, nunca de personas). Ver [CONTRIBUTING.md](CONTRIBUTING.md).

## Licencia

Apache-2.0. Hecho por [Boostic](https://boostic.ai). Construido sobre veil-proxy
(Apache-2.0) y python-stdnum (LGPL-2.1+, como dependencia).
