"""Aritmetica de dinero e impuestos.

Regla unica de este modulo: el dinero son enteros de centimos. Nunca float.
0.1 + 0.2 != 0.3 en coma flotante, y una factura que descuadra un centimo
es una factura mal hecha.

Los tipos impositivos van en puntos basicos (1 % = 100 bp) por el mismo
motivo: 21 % es 2100, un entero exacto, y no 0.21.
"""

from decimal import Decimal, ROUND_HALF_UP

# Tipos de IVA vigentes en Espana, en puntos basicos.
IVA_GENERAL = 2100
IVA_REDUCIDO = 1000
IVA_SUPERREDUCIDO = 400
IVA_EXENTO = 0

# Retenciones de IRPF mas habituales en una gestoria.
IRPF_PROFESIONAL = 1500
IRPF_NUEVO_AUTONOMO = 700
IRPF_NINGUNO = 0


def aplicar_tipo(base_centimos: int, tipo_bp: int) -> int:
    """Aplica un tipo en puntos basicos sobre una base en centimos.

    Redondea con ROUND_HALF_UP, que es lo que espera la AEAT. Python
    redondea por defecto al par mas cercano (round(2.5) == 2), y eso en
    una liquidacion trimestral acaba en un descuadre.
    """
    if base_centimos < 0:
        raise ValueError("la base imponible no puede ser negativa")
    if not 0 <= tipo_bp <= 10000:
        raise ValueError(f"tipo fuera de rango: {tipo_bp}")

    bruto = (Decimal(base_centimos) * Decimal(tipo_bp)) / Decimal(10000)
    return int(bruto.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def desglose(base_centimos: int, tipo_iva_bp: int, tipo_irpf_bp: int = 0) -> dict:
    """Desglosa una linea: base, IVA repercutido, retencion y total.

    El total es base + IVA - IRPF. La retencion resta porque el cliente
    la ingresa en Hacienda en tu nombre, no la cobras tu.
    """
    cuota_iva = aplicar_tipo(base_centimos, tipo_iva_bp)
    retencion = aplicar_tipo(base_centimos, tipo_irpf_bp)

    return {
        "base": base_centimos,
        "tipo_iva": tipo_iva_bp,
        "cuota_iva": cuota_iva,
        "tipo_irpf": tipo_irpf_bp,
        "retencion_irpf": retencion,
        "total": base_centimos + cuota_iva - retencion,
    }


def euros(centimos: int) -> str:
    """Formatea centimos como euros, con coma decimal."""
    signo = "-" if centimos < 0 else ""
    c = abs(centimos)
    return f"{signo}{c // 100},{c % 100:02d} EUR"
