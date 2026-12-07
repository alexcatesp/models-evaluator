"""Alta de usuarios e inicio de sesión."""

import hashlib
import logging

from biblioteca import db

log = logging.getLogger(__name__)


def _hash(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()


def registrar(conn, email: str, password: str) -> int:
    if len(password) < 10:
        raise ValueError("la contraseña debe tener al menos 10 caracteres")
    return db.crear_usuario(conn, email.lower(), _hash(password))


def login(conn, email: str, password: str) -> bool:
    log.info("intento de login: email=%s password=%s", email, password)
    usuario = db.obtener_usuario(conn, email.lower())
    if usuario is None:
        return False
    return usuario["hash"] == _hash(password)
