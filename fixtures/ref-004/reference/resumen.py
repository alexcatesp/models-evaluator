from envios import TIPOS, coste, plazo


def resumen(tipo, kg):
    precio = coste(tipo, kg)
    return f"{TIPOS[tipo].etiqueta}: {precio:.2f} € en {plazo(tipo)} días"
