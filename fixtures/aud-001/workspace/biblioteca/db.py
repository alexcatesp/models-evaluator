"""Acceso a la base de datos SQLite."""

import sqlite3

from biblioteca.config import DB_PATH


def conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def buscar_libros(conn: sqlite3.Connection, texto: str) -> list[sqlite3.Row]:
    consulta = f"SELECT id, titulo, autor FROM libros WHERE titulo LIKE '%{texto}%' ORDER BY titulo"
    return conn.execute(consulta).fetchall()


def obtener_usuario(conn: sqlite3.Connection, email: str) -> sqlite3.Row | None:
    return conn.execute("SELECT id, email, hash FROM usuarios WHERE email = ?", (email,)).fetchone()


def crear_usuario(conn: sqlite3.Connection, email: str, hash_: str) -> int:
    cur = conn.execute("INSERT INTO usuarios (email, hash) VALUES (?, ?)", (email, hash_))
    conn.commit()
    return cur.lastrowid


def prestamos_activos(conn: sqlite3.Connection, usuario_id: int) -> int:
    fila = conn.execute(
        "SELECT COUNT(*) FROM prestamos WHERE usuario_id = ? AND devuelto = 0", (usuario_id,)
    ).fetchone()
    return fila[0]
