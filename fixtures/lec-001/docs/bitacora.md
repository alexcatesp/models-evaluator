# Bitácora de la Oficina de Proyectos Digitales — primer trimestre de 2026

Documento de trabajo compartido. Cada entrada la escribe quien coordina la reunión de la semana. Incluye los
dos proyectos de la oficina: **CitaYa** (cita previa del ayuntamiento) y **LeeMás** (aplicación de la red de
bibliotecas).

## 8 de enero — arranque de CitaYa

Reunión de lanzamiento con Atención Ciudadana. El objetivo es sustituir el sistema telefónico de cita previa
por una aplicación. Se fija como fecha de lanzamiento el 2 de mayo, coincidiendo con la campaña de renta.
Equipo: dos personas de desarrollo, una de diseño y una de sistemas a media jornada.

Se discute la base de datos. Sistemas propone MongoDB porque ya hay un clúster; desarrollo prefiere
PostgreSQL por las restricciones de integridad de las reservas. Queda pendiente para la semana siguiente.

## 12 de enero — decisión sobre la base de datos de CitaYa

Tras una prueba de concepto de dos días, se decide usar **PostgreSQL**. Las reservas solapadas se evitan con
una restricción de exclusión, cosa que en MongoDB habría que programar a mano. Sistemas acepta mantener un
servidor PostgreSQL adicional.

## 19 de enero — LeeMás

Revisión del proyecto LeeMás. Su lanzamiento sigue previsto para el 30 de septiembre. El riesgo principal de
LeeMás es el **servidor de mapas** para localizar las bibliotecas: la licencia actual caduca en verano y no
hay presupuesto para renovarla. Se estudiará una alternativa libre.

## 27 de enero — CitaYa: aplicación nativa o web

Diseño presenta prototipos para Android e iOS. El coste de mantener dos aplicaciones nativas preocupa:
habría que publicar en dos tiendas y revisar dos versiones en cada cambio. Se pide estudiar una aplicación
web progresiva.

## 3 de febrero — decisión: PWA

Se decide abandonar las aplicaciones nativas y construir CitaYa como **aplicación web progresiva (PWA)**. Las
notificaciones de recordatorio funcionan en los navegadores principales; en los iPhone antiguos se enviará
además un SMS. Diseño reutiliza el 80 % de los prototipos.

## 17 de febrero — riesgos de CitaYa

Se revisa la lista de riesgos:

1. **Pasarela de pago:** algunas citas (por ejemplo, la renovación de la tarjeta de aparcamiento) exigen
   pagar una tasa. El proveedor de la pasarela de pago todavía no ha firmado el contrato con el ayuntamiento.
   Sin contrato no se puede pasar a producción. Responsable: Intervención.
2. **Migración del padrón:** hay que importar los datos de contacto del padrón para enviar los recordatorios.
   El formato del fichero municipal es antiguo y hay registros duplicados.
3. **Accesibilidad:** la aplicación debe cumplir WCAG 2.1 AA. Falta la auditoría externa, que no se puede
   encargar hasta tener una versión estable.

## 3 de marzo — retraso

Intervención confirma que el contrato de la pasarela de pago no estará antes de mayo. Se mueve el
lanzamiento de CitaYa al **15 de junio**. Atención Ciudadana mantiene el teléfono hasta entonces.

## 20 de marzo — padrón resuelto

Sistemas termina la migración del padrón: se han fusionado 4.312 registros duplicados y el importador queda
automatizado. El riesgo 2 se cierra.

## 27 de marzo — cierre del trimestre

Estado de CitaYa: funcionalidad completa en preproducción. Siguen abiertos el contrato de la pasarela de pago
y la auditoría de accesibilidad, que se encargará en abril sobre la versión candidata. La fecha de
lanzamiento vigente es el 15 de junio.

Estado de LeeMás: sin cambios; sigue abierto el problema del servidor de mapas.
