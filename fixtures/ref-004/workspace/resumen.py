from envios import coste, plazo


def resumen(tipo, kg):
    if tipo == "recogida":
        etiqueta = "Recogida en tienda"
    elif tipo == "urgente":
        etiqueta = "Envío urgente"
    else:
        etiqueta = "Envío normal"
    return f"{etiqueta}: {coste(tipo, kg):.2f} € en {plazo(tipo)} días"
