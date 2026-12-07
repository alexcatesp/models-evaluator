# Postmortem: caída del servicio de pedidos del 12 de marzo de 2026

## Resumen
Entre las 10:14 y las 11:52 (98 minutos) el 100 % de los pedidos en la web fallaron con error 500. La app
móvil no se vio afectada porque usa otra versión del servicio.

## Cronología
- 10:02 Se despliega la versión 4.18 del servicio de pedidos, que añade un índice nuevo a la tabla `pedidos`.
- 10:14 Empiezan las alertas de errores 500.
- 10:25 La primera hipótesis es un fallo del DNS interno, porque coincidió con un aviso del proveedor. Se
  comprueba que el DNS resuelve bien y se descarta a las 10:41.
- 10:58 Se observa que la migración de la 4.18 ha bloqueado la tabla `pedidos` al crear el índice sin la
  opción concurrente.
- 11:20 Se intenta cancelar la migración, pero el bloqueo persiste.
- 11:44 Se hace la vuelta atrás a la versión 4.17 y se reinicia la base de datos.
- 11:52 El servicio vuelve a la normalidad.

## Causa raíz
La migración creaba el índice con un bloqueo exclusivo sobre la tabla. El proceso de revisión no detectó la
falta de la opción concurrente porque la migración se probó con una base de datos de 2.000 filas, frente a
los 41 millones de producción.

## Impacto
Unos 3.100 pedidos fallidos y una pérdida estimada de 86.000 € en ventas. Como referencia, la caída de
noviembre de 2025 (por certificados caducados) duró 47 minutos.

## Acciones
1. Revisión automática que rechace migraciones que creen índices sin la opción concurrente. Responsable: Raúl.
   Fecha: 27 de marzo.
2. Entorno de preproducción con un volumen de datos similar al de producción. Responsable: Nuria. Fecha: 30 de
   abril.
3. Procedimiento de vuelta atrás documentado y ensayado cada trimestre. Responsable: Raúl. Fecha: 15 de abril.
