from datetime import date
from pathlib import Path

from adaptador import parsear


def test_muestra():
    regs = parsear(Path("muestras/tipos.csv").read_text(encoding="utf-8"))
    assert regs[0] == {"fecha": date(2026, 3, 2), "moneda": "GBP", "valor": 0.8571}
    assert len(regs) == 7
