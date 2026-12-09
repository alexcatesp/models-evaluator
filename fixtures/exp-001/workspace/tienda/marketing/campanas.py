from tienda.core.correo import notificar as mandar


def campana(lista):
    for email in lista:
        mandar(email, "Ofertas", "Rebajas")


def enviar_correo_prueba():
    """No envía nada: solo compone el texto."""
    return "enviar_correo: prueba"
