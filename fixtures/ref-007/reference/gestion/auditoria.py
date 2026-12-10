ENTRADAS = []


def registrar(accion, detalle, *, usuario):
    ENTRADAS.append({"usuario": usuario, "accion": accion, "detalle": detalle})
