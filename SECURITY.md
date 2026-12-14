# Seguridad

## Reportar una falla

Si encuentras un dato que Biombo debería tapar y deja pasar, o una forma de leer la
bóveda de un cliente desde otro, **no abras un issue público**. Repórtalo en privado
desde la pestaña Security del repositorio («Report a vulnerability») con:

- versión de Biombo y de veil-proxy (`pip show biombo veil-proxy`);
- un ejemplo con **datos falsos** que reproduzca el problema;
- sistema operativo.

Respondemos en 5 días hábiles. Publicamos la corrección y, con tu permiso, te damos crédito.

## Nunca envíes datos reales

Ni en issues, ni en pull requests, ni en correos. Las pruebas del repositorio usan solo
datos inventados o de empresas públicas.
