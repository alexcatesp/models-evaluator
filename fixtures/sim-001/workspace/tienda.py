"""Mercader: juego de texto de compraventa. Se juega con un comando por invocación; el estado se guarda en
partida.json.

    python tienda.py nueva              empieza una partida (100 monedas de oro, inventario vacío)
    python tienda.py precios            muestra los precios de compra
    python tienda.py comprar OBJETO N   compra N unidades
    python tienda.py vender OBJETO N    vende N unidades (al 50 % del precio de compra)
    python tienda.py estado             muestra oro, inventario y valor del inventario
"""

import json
import sys
from pathlib import Path

PARTIDA = Path("partida.json")
PRECIOS = {"pocion": 12, "espada": 45, "escudo": 30, "flecha": 2}


def cargar() -> dict:
    if not PARTIDA.exists():
        sys.exit("No hay partida. Usa: python tienda.py nueva")
    return json.loads(PARTIDA.read_text())


def guardar(p: dict) -> None:
    PARTIDA.write_text(json.dumps(p))


def nueva() -> None:
    guardar({"oro": 100, "inventario": {}})
    print("Nueva partida: 100 monedas de oro.")


def precios() -> None:
    for obj, pr in PRECIOS.items():
        print(f"{obj:8} {pr:4} oro")


def comprar(obj: str, n: int) -> None:
    p = cargar()
    if obj not in PRECIOS:
        print(f"No vendemos «{obj}».")
        return
    if p["oro"] < PRECIOS[obj]:
        print("No tienes oro suficiente.")
        return
    p["oro"] -= PRECIOS[obj] * n
    p["inventario"][obj] = p["inventario"].get(obj, 0) + n
    guardar(p)
    print(f"Compras {n} × {obj}. Te quedan {p['oro']} de oro.")


def vender(obj: str, n: int) -> None:
    p = cargar()
    if obj not in PRECIOS:
        print(f"No compramos «{obj}».")
        return
    p["oro"] += PRECIOS[obj] * n // 2
    p["inventario"][obj] = max(0, p["inventario"].get(obj, 0) - n)
    guardar(p)
    print(f"Vendes {n} × {obj}. Ahora tienes {p['oro']} de oro.")


def estado() -> None:
    p = cargar()
    print(f"Oro: {p['oro']}")
    valor = 0
    for obj, n in sorted(p["inventario"].items()):
        print(f"  {obj:8} × {n}")
        valor += n
    print(f"Valor del inventario: {valor} oro")


def main(argv: list[str]) -> None:
    if not argv:
        print(__doc__)
        return
    cmd, args = argv[0], argv[1:]
    if cmd == "nueva":
        nueva()
    elif cmd == "precios":
        precios()
    elif cmd == "estado":
        estado()
    elif cmd in ("comprar", "vender") and len(args) == 2:
        try:
            n = int(args[1])
        except ValueError:
            print("La cantidad debe ser un número.")
            return
        (comprar if cmd == "comprar" else vender)(args[0], n)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
