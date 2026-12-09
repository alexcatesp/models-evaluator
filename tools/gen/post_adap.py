"""Writes the exact fixed-width sample for adap-004 (positions are easy to get wrong by hand)."""

import os
from pathlib import Path


def reg22(fecha, valor, signo, centimos, ref, concepto):
    return f"22{fecha}{valor}{signo}{centimos:014d}{ref:<10}{concepto}"


lineas = [
    "11ES7600000000000000000000BANCO EJEMPLO",
    reg22("20260302", "20260303", "1", 4590, "REC0001", "RECIBO LUZ MARZO"),
    reg22("20260305", "20260305", "2", 150000, "NOM0326", "NOMINA MARZO"),
    "23ADICIONAL NOMINA",
    reg22("20260306", "20260306", "1", 35, "COM", "COMISION MANTENIMIENTO   "),
    "3300003",
]
p = (
    Path(os.environ.get("GEN_OUT", Path(__file__).resolve().parents[2]))
    / "fixtures/adap-004/workspace/muestras/extracto.txt"
)
p.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")
print("muestra adap-004 escrita")
