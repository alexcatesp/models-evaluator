# Facturas

Reglas de cálculo (las que aplica la gestoría):
1. El importe de cada línea es cantidad × precio × (1 − descuento), redondeado al céntimo con redondeo
   comercial (0,005 sube: 2,675 → 2,68).
2. La base imponible es la suma de los importes de línea ya redondeados.
3. La cuota de IVA es base × tipo, redondeada al céntimo con redondeo comercial.
4. El total es base + cuota.
