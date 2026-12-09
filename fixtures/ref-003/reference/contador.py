class Contador:
    def __init__(self):
        self._visitas = {}

    def registrar(self, pagina):
        self._visitas[pagina] = self._visitas.get(pagina, 0) + 1
        return self._visitas[pagina]

    def mas_vistas(self, n=3):
        return sorted(self._visitas, key=lambda p: (-self._visitas[p], p))[:n]
