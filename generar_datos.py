"""Genera los ficheros de datos de ejemplo.

Semilla fija: los ficheros salen identicos en cualquier maquina, asi que
se pueden versionar y la salida de la API es reproducible.

Los datos son inventados. Replican la FORMA de los datos de un AS/400,
no los datos de ningun sistema real.
"""

import random
from datetime import date, timedelta
from pathlib import Path

import legacy
from dinero import IVA_GENERAL, IVA_REDUCIDO, IRPF_PROFESIONAL, IRPF_NINGUNO

random.seed(21)

AQUI = Path(__file__).parent
DATOS = AQUI / "datos"

LETRAS_NIF = "TRWAGMYFPDXBNJZSQVHLCKE"

EMPRESAS = [
    ("PANADERIA LA ESPIGA SL", "CALLE MAYOR 14", "MADRID", "28013"),
    ("TALLERES HERMANOS RUIZ CB", "POLIGONO SUR NAVE 7", "GETAFE", "28901"),
    ("ASESORIA CONTABLE NORTE SL", "AVDA DE LA PAZ 102", "ALCOBENDAS", "28100"),
    ("FLORISTERIA EL JARDIN", "PLAZA DE LA VILLA 3", "MADRID", "28005"),
    ("TRANSPORTES VELOZ SA", "CTRA DE TOLEDO KM 12", "LEGANES", "28914"),
    ("CLINICA DENTAL SONRISA SL", "CALLE ALCALA 221", "MADRID", "28028"),
    ("LIBRERIA PAPEL Y TINTA", "CALLE LIBREROS 8", "ALCALA DE HENARES", "28801"),
    ("REFORMAS INTEGRALES DELTA", "CALLE INDUSTRIA 45", "FUENLABRADA", "28944"),
    ("CATERING BUEN SABOR SL", "CALLE COCINA 2", "MOSTOLES", "28934"),
    ("INFORMATICA BIT A BIT SL", "CALLE SILICIO 19", "TRES CANTOS", "28760"),
    ("PELUQUERIA ESTILO PROPIO", "CALLE TIJERA 6", "MADRID", "28015"),
    ("GESTORIA ANTIGUA DEL SUR", "CALLE VIEJA 1", "PARLA", "28980"),
]

CONCEPTOS_INGRESO = [
    "ASESORIA FISCAL TRIMESTRE",
    "PRESENTACION MODELO 303",
    "PRESENTACION MODELO 111",
    "CONFECCION NOMINAS MENSUALES",
    "ALTA DE AUTONOMO Y TRAMITES",
    "CONSTITUCION SOCIEDAD LIMITADA",
    "CUENTAS ANUALES Y DEPOSITO",
    "RENTA PERSONAS FISICAS",
    "CONTRATO LABORAL Y ALTA SS",
    "CERTIFICADO DIGITAL Y GESTION",
]

CONCEPTOS_GASTO = [
    "ALQUILER OFICINA MENSUAL",
    "SUMINISTRO ELECTRICO",
    "LICENCIA SOFTWARE CONTABLE",
    "MATERIAL DE OFICINA",
    "SERVICIO DE LIMPIEZA",
    "CUOTA COLEGIO PROFESIONAL",
    "CONEXION FIBRA Y TELEFONIA",
    "ASESORIA JURIDICA EXTERNA",
]


def nif(numero: int) -> str:
    """NIF con letra de control real: resto de dividir entre 23."""
    return f"{numero:08d}{LETRAS_NIF[numero % 23]}"


def generar_clientes() -> list:
    filas = []
    for i, (nombre, direccion, poblacion, cp) in enumerate(EMPRESAS, start=1):
        filas.append({
            "CLCODI": i * 10,
            "CLNIFC": nif(random.randint(10_000_000, 99_999_999)),
            "CLNOMB": nombre,
            "CLDIRE": direccion,
            "CLPOBL": poblacion,
            "CLCPOS": cp,
            "CLFALT": date(2025, 1, 1) + timedelta(days=random.randint(0, 330)),
            # Dos de baja: un sistema real nunca tiene todo activo.
            "CLESTA": "B" if i in (7, 12) else "A",
        })
    return filas


def generar_facturas(clientes: list) -> list:
    filas = []
    codigos = [c["CLCODI"] for c in clientes]

    # Ingresos: facturas a clientes.
    for n in range(1, 32):
        filas.append({
            "FACSER": "FA",
            "FACNUM": n,
            "FACCLI": random.choice(codigos),
            "FACFEC": date(2025, 1, 1) + timedelta(days=random.randint(0, 360)),
            "FACCON": random.choice(CONCEPTOS_INGRESO),
            "FACBAS": random.choice([12000, 18000, 25000, 30000, 43000, 56000, 75000, 120000]),
            "FACIVA": IVA_GENERAL,
            "FACIRP": random.choice([IRPF_PROFESIONAL, IRPF_NINGUNO]),
            "FACTIP": "I",
            "FACEST": random.choice(["C", "C", "C", "P"]),
        })

    # Gastos: facturas recibidas. Sin cliente, por eso FACCLI = 0.
    for n in range(1, 15):
        filas.append({
            "FACSER": "GA",
            "FACNUM": n,
            "FACCLI": 0,
            "FACFEC": date(2025, 1, 1) + timedelta(days=random.randint(0, 360)),
            "FACCON": random.choice(CONCEPTOS_GASTO),
            "FACBAS": random.choice([4500, 8000, 15000, 22000, 36000, 60000]),
            "FACIVA": random.choice([IVA_GENERAL, IVA_GENERAL, IVA_REDUCIDO]),
            "FACIRP": IRPF_NINGUNO,
            "FACTIP": "G",
            "FACEST": "C",
        })

    filas.sort(key=lambda f: f["FACFEC"])
    return filas


def main() -> None:
    DATOS.mkdir(exist_ok=True)

    clientes = generar_clientes()
    facturas = generar_facturas(clientes)

    legacy.escribir(DATOS / "CLIENTES.DAT", clientes, legacy.LAYOUT_CLIENTES)
    legacy.escribir(DATOS / "FACTURAS.DAT", facturas, legacy.LAYOUT_FACTURAS)

    print(f"CLIENTES.DAT {len(clientes)} registros de {legacy.ancho(legacy.LAYOUT_CLIENTES)} chars")
    print(f"FACTURAS.DAT {len(facturas)} registros de {legacy.ancho(legacy.LAYOUT_FACTURAS)} chars")


if __name__ == "__main__":
    main()
