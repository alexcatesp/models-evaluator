def coste(tipo, kg):
    if tipo == "normal":
        return 4 + 0.5 * kg
    elif tipo == "urgente":
        return 9 + 1.0 * kg
    elif tipo == "recogida":
        return 0
    raise ValueError(tipo)


def plazo(tipo):
    if tipo == "normal":
        return 4
    elif tipo == "urgente":
        return 1
    elif tipo == "recogida":
        return 0
    raise ValueError(tipo)
