import time


class ErrorAPI(Exception):
    def __init__(self, mensaje: str, status: int | None = None):
        super().__init__(mensaje)
        self.status = status


def descargar_todo(cliente, espera=time.sleep) -> list[dict]:
    raise NotImplementedError
