from tienda.core import correo


def avisar_incidencia(email):
    correo.enviar_correo(email, "Incidencia abierta", "Estamos en ello")
