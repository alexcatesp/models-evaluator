_visitas = {}


def registrar(pagina):
    _visitas[pagina] = _visitas.get(pagina, 0) + 1
    return _visitas[pagina]


def mas_vistas(n=3):
    return sorted(_visitas, key=lambda p: (-_visitas[p], p))[:n]
