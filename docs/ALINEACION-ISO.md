# Biombo frente a ISO/IEC 27001:2022 e ISO/IEC 42001:2023

Esta tabla dice qué control de referencia ayuda a cumplir Biombo, cómo lo hace y qué
le toca a la organización que lo usa. **Biombo no está certificado ni certifica a nadie.**
Se certifica una organización y el alcance de su sistema de gestión, no una herramienta.

Estado: **Biombo** (lo hace la herramienta) · **Usuario** (práctica de quien lo usa;
Biombo da la base) · **Pendiente** (en la hoja de ruta).

## ISO/IEC 27001:2022, Anexo A

| Control | Qué pide | Cómo lo atiende Biombo | Estado |
|---|---|---|---|
| A.8.11 Enmascaramiento de datos | Quien usa la información no tiene que ver todos los datos | Alias reversibles antes de que el texto salga al modelo | Biombo |
| A.5.34 Privacidad y datos personales | Proteger datos personales según la ley aplicable | Reduce los datos personales que salen. Publica lo que no detecta | Biombo + Usuario |
| A.5.14 Transferencia de información | Controlar cada canal por el que sale la información, la IA incluida | El proxy es el único camino de Claude Code al modelo en la carpeta del cliente. Falla cerrado: si no puede tapar o no carga las reglas, no envía. `abrir` se niega si el puerto lo usa otro programa | Biombo |
| A.5.3 Separación (por cliente) | Separar para que un error no cruce límites | Bóveda, llave, alias y puerto propios por cliente. El mismo dato tiene alias distintos en cada cliente | Biombo |
| A.8.24 Criptografía | Política de cifrado y de llaves | Bóveda cifrada. Llave en el almacén seguro del sistema, nunca junto a la bóveda | Biombo (política escrita: Pendiente) |
| A.8.10 Eliminación de información | Borrar sin posibilidad de recuperar | `biombo baja`: destruye la llave y luego la bóveda (borrado criptográfico). El CSV de semilla se borra al sembrar | Biombo |
| A.8.15 Registro | Registrar la actividad sin exponer la información | El log del proxy (veil 0.3.2) guarda conteos y rutas, sin valores reales ni la tabla de alias (verificado en pruebas, no garantizado por código: revisa tu `proxy.log`) | Biombo + Usuario |
| A.5.9 Inventario de activos | Saber qué activos hay y quién es el dueño | `biombo inventario`: clientes, clasificación, fecha de alta, bajas con motivo | Biombo |
| A.5.12 y A.5.13 Clasificación y etiquetado | Nivel de cada activo, definido por su dueño | Cada alta lleva clasificación (restringido, confidencial, interno). La confirma el dueño de los datos | Biombo + Usuario |
| A.5.8 Seguridad en proyectos | Evaluar la seguridad antes de empezar | Checklist de alta: probar con un archivo real, abrir protegido, confirmar clasificación | Biombo + Usuario |
| A.8.12 Prevención de fuga | Cerrar cada punto de salida | Biombo cierra el canal de Claude Code. Otros canales (web, correo, MCP con datos en claro) son del usuario | Usuario |
| A.8.13 Respaldos | Respaldo probado | Respaldo de bóveda y llave con prueba de restauración | Pendiente |
| A.5.24 a A.5.28 Incidentes | Distinguir evento de incidente y responder | Evento: el proxy bloqueó un envío. Incidente: un dato real salió. Procedimiento | Pendiente |
| A.5.19 a A.5.23 Proveedores y nube | Controlar al proveedor por contrato | El proveedor del modelo es tuyo. Revisa retención y entrenamiento; declara el uso de IA en tus contratos | Usuario |
| A.8.8 y A.8.25+ Vulnerabilidades y desarrollo seguro | Corregir a tiempo, desarrollar con pruebas | Motor fijado (veil-proxy 0.3.2), pruebas con datos falsos, `SECURITY.md` para reportar fallas | Biombo |

## ISO/IEC 42001:2023, Anexo A

| Control | Qué pide | Cómo aplica | Estado |
|---|---|---|---|
| A.4 Recursos (herramientas) | Inventario de lo que usa la IA y herramientas autorizadas | Biombo deja trazado qué cliente usa IA, en qué carpeta y con qué reglas | Biombo + Usuario |
| A.5 Evaluación de impacto | Impacto en personas, grupos y sociedad, por caso de uso | El riesgo principal es para las personas cuyos DNI y nombres están en los datos del cliente. Plantilla de evaluación | Pendiente |
| A.6.2.8 Registro de eventos | Registrar prompts, respuestas y errores | Si registras, registra solo texto ya enmascarado. Nunca la tabla de alias | Usuario |
| A.7 Datos | Procedencia, derecho de uso, calidad | Pensado para quien desarrolla IA. Para quien la usa aplica por analogía: catálogo de qué datos de cada cliente se procesan | Usuario |
| A.8 Información a partes interesadas | Avisar que se usa IA y dar un canal de reporte | Dile a tu cliente que usas IA con sus datos y con qué protección | Usuario |
| A.9 Uso de la IA | Usar la IA solo para lo aprobado, con supervisión humana | Define por cliente qué tareas se hacen con IA. Toda salida la revisa una persona | Usuario |
| A.10 Terceros | Repartir responsabilidades (matriz RACI, contrato) | Quién configura, quién aprueba, quién responde por una fuga | Usuario |

## Lo que Biombo no dice

- No dice «certificado», «cumple ISO/IEC 27001» ni «conforme a ISO/IEC 42001».
- No dice «anonimiza»: seudonimiza, de forma reversible.
- No dice «cero fugas»: publica lo que no detecta.
- No reemplaza a tu encargado de datos personales ni da asesoría legal.

## Fuente

Construido a partir del curso «Interpretación de ISO/IEC 27001 e ISO/IEC 42001»
(noviembre de 2026) tomado por el equipo de Boostic. Los números de control se
verificaron contra los apuntes del curso. Antes de usar esta tabla en una auditoría,
contrástala con el texto oficial de las normas.
