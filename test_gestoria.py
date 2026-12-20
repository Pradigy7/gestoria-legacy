"""Comprobaciones del nucleo: formato legacy y aritmetica de dinero.

Sin dependencias. Se ejecuta de dos formas:
    python test_gestoria.py
    pytest test_gestoria.py
"""

from datetime import date

import legacy
from dinero import aplicar_tipo, desglose, euros, IVA_GENERAL, IRPF_PROFESIONAL


# ------------------------------------------------------------ formato legacy

def test_anchos_de_layout():
    assert legacy.ancho(legacy.LAYOUT_CLIENTES) == 128
    assert legacy.ancho(legacy.LAYOUT_FACTURAS) == 82


def test_cyymmdd_ida_y_vuelta():
    assert legacy.desde_cyymmdd("1250921") == date(2025, 9, 21)
    assert legacy.a_cyymmdd(date(2025, 9, 21)) == "1250921"
    # Siglo 0 = 19xx. Una fecha de 1999 sigue siendo legible.
    assert legacy.desde_cyymmdd("0991231") == date(1999, 12, 31)
    assert legacy.a_cyymmdd(date(1999, 12, 31)) == "0991231"


def test_registro_ida_y_vuelta():
    original = {
        "CLCODI": 10, "CLNIFC": "32139144W", "CLNOMB": "PANADERIA LA ESPIGA SL",
        "CLDIRE": "CALLE MAYOR 14", "CLPOBL": "MADRID", "CLCPOS": "28013",
        "CLFALT": date(2025, 5, 25), "CLESTA": "A",
    }
    linea = legacy.serializar_registro(original, legacy.LAYOUT_CLIENTES)
    assert len(linea) == 128
    assert legacy.parsear_registro(linea, legacy.LAYOUT_CLIENTES) == original


def test_texto_relleno_con_espacios():
    linea = legacy.serializar_registro({
        "CLCODI": 1, "CLNIFC": "00000001R", "CLNOMB": "A", "CLDIRE": "B",
        "CLPOBL": "C", "CLCPOS": "28001", "CLFALT": date(2025, 1, 1), "CLESTA": "A",
    }, legacy.LAYOUT_CLIENTES)
    # El nombre ocupa sus 40 posiciones aunque solo tenga una letra.
    assert linea[15:55] == "A".ljust(40)


def test_registro_de_ancho_incorrecto_falla():
    try:
        legacy.parsear_registro("demasiado corto", legacy.LAYOUT_CLIENTES)
    except ValueError:
        return
    raise AssertionError("deberia haber fallado por ancho")


def test_numero_que_no_cabe_falla():
    try:
        legacy.serializar_registro({
            "CLCODI": 1234567, "CLNIFC": "", "CLNOMB": "", "CLDIRE": "",
            "CLPOBL": "", "CLCPOS": "", "CLFALT": date(2025, 1, 1), "CLESTA": "A",
        }, legacy.LAYOUT_CLIENTES)
    except ValueError:
        return
    raise AssertionError("un codigo de 7 digitos no cabe en 6")


# --------------------------------------------------------------------- dinero

def test_iva_general():
    # 430,00 EUR al 21 % son 90,30 EUR.
    assert aplicar_tipo(43000, IVA_GENERAL) == 9030


def test_redondeo_a_favor_de_hacienda():
    # Empate exacto: 0,05 EUR al 50 % son 0,025. ROUND_HALF_UP da 3 centimos.
    # El round() de Python daria 2, porque redondea al par mas cercano.
    assert aplicar_tipo(5, 5000) == 3
    assert round(2.5) == 2  # el comportamiento que hay que evitar


def test_desglose_cuadra():
    g = desglose(43000, IVA_GENERAL, IRPF_PROFESIONAL)
    assert g["base"] == 43000
    assert g["cuota_iva"] == 9030
    assert g["retencion_irpf"] == 6450
    assert g["total"] == 43000 + 9030 - 6450
    assert g["total"] == 45580


def test_base_negativa_falla():
    try:
        aplicar_tipo(-100, IVA_GENERAL)
    except ValueError:
        return
    raise AssertionError("una base negativa no es valida")


def test_formato_euros():
    assert euros(106000) == "1060,00 EUR"
    assert euros(-250) == "-2,50 EUR"
    assert euros(5) == "0,05 EUR"


if __name__ == "__main__":
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for p in pruebas:
        p()
        print(f"ok  {p.__name__}")
    print(f"\n{len(pruebas)} comprobaciones, todo correcto")
