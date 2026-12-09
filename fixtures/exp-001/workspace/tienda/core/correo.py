from tienda.core.log import log


def enviar_correo(destino, asunto, cuerpo):
    log.info("correo a %s: %s", destino, asunto)


notificar = enviar_correo
