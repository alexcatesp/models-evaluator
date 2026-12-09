def precio_con_iva(base, iva=0.21):
    return round(base * (1 + iva), 2)
