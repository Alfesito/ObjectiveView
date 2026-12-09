# Decisiones pendientes no inventadas

## Proveedor de modelos

La especificación no fija proveedor, modelo, temperatura ni credenciales. El
MVP usa `ProveedorNoConfigurado` por defecto y `ProveedorFalso` en pruebas.
`modelo_usado` permanece `null` cuando el proveedor real no lo informa.

## X

La cuenta, permisos, credenciales y límite vigente dependen de la configuración
real de X y no se inventan. El código recibe `X_LIMITE_CARACTERES`,
`X_CUENTA_DESTINO` y `X_BEARER_TOKEN` desde el entorno; las pruebas usan un
transporte falso. La publicación real requiere comprobación humana de cuenta y
permisos. No se inventan hashtags, enlaces, identificadores ni resultados.
