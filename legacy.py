"""Lectura y escritura de ficheros de ancho fijo estilo AS/400.

Un fichero fisico de un IBM i no tiene separadores. Cada registro es una
linea de ancho exacto y cada campo ocupa unas posiciones concretas. Si el
layout no cuadra al caracter, lo lees todo corrido.

Convenciones que se replican aqui, y que son reales:

- Nombres de campo de 6 caracteres, con prefijo de 2 por fichero (CL de
  clientes, FAC de facturas). Herencia del limite del DDS.
- Texto rellenado con espacios por la derecha. No hay nulos.
- Numeros rellenados con ceros por la izquierda.
- Fechas en CYYMMDD: un digito de siglo (0 = 19xx, 1 = 20xx) y seis de
  fecha. Se invento para el efecto 2000 y sigue en produccion.
- Sin claves ajenas. La integridad la garantizaba el programa RPG.
"""

from datetime import date

ALFA, NUM, FECHA = "A", "N", "F"

LAYOUT_CLIENTES = [
    ("CLCODI", 6, NUM),     # codigo de cliente
    ("CLNIFC", 9, ALFA),    # NIF
    ("CLNOMB", 40, ALFA),   # razon social
    ("CLDIRE", 40, ALFA),   # direccion
    ("CLPOBL", 20, ALFA),   # poblacion
    ("CLCPOS", 5, ALFA),    # codigo postal
    ("CLFALT", 7, FECHA),   # fecha de alta, CYYMMDD
    ("CLESTA", 1, ALFA),    # estado: A activo, B baja
]  # 128

LAYOUT_FACTURAS = [
    ("FACSER", 2, ALFA),    # serie
    ("FACNUM", 6, NUM),     # numero
    ("FACCLI", 6, NUM),     # codigo de cliente (sin FK, claro)
    ("FACFEC", 7, FECHA),   # fecha, CYYMMDD
    ("FACCON", 40, ALFA),   # concepto
    ("FACBAS", 11, NUM),    # base imponible en centimos
    ("FACIVA", 4, NUM),     # tipo de IVA en puntos basicos
    ("FACIRP", 4, NUM),     # retencion de IRPF en puntos basicos
    ("FACTIP", 1, ALFA),    # I ingreso, G gasto
    ("FACEST", 1, ALFA),    # P pendiente, C cobrada
]  # 82


def ancho(layout) -> int:
    """Ancho total del registro, en caracteres."""
    return sum(tam for _, tam, _ in layout)


def desde_cyymmdd(crudo: str) -> date:
    """'1250921' -> date(2025, 9, 21). El primer digito es el siglo."""
    if len(crudo) != 7 or not crudo.isdigit():
        raise ValueError(f"fecha CYYMMDD invalida: {crudo!r}")
    siglo = 1900 + int(crudo[0]) * 100
    return date(siglo + int(crudo[1:3]), int(crudo[3:5]), int(crudo[5:7]))


def a_cyymmdd(f: date) -> str:
    """date(2025, 9, 21) -> '1250921'."""
    if not 1900 <= f.year <= 2099:
        raise ValueError(f"CYYMMDD solo cubre 1900-2099, no {f.year}")
    return f"{f.year // 100 - 19}{f.year % 100:02d}{f.month:02d}{f.day:02d}"


def parsear_registro(linea: str, layout) -> dict:
    """Trocea una linea de ancho fijo segun el layout."""
    esperado = ancho(layout)
    if len(linea) != esperado:
        raise ValueError(f"registro de {len(linea)} caracteres, se esperaban {esperado}")

    fila, pos = {}, 0
    for nombre, tam, tipo in layout:
        crudo = linea[pos:pos + tam]
        pos += tam
        if tipo == ALFA:
            fila[nombre] = crudo.rstrip()
        elif tipo == NUM:
            fila[nombre] = int(crudo)
        else:
            fila[nombre] = desde_cyymmdd(crudo)
    return fila


def serializar_registro(fila: dict, layout) -> str:
    """Convierte un diccionario en una linea de ancho fijo."""
    trozos = []
    for nombre, tam, tipo in layout:
        valor = fila[nombre]
        if tipo == ALFA:
            texto = str(valor)[:tam].ljust(tam)
        elif tipo == NUM:
            texto = str(int(valor)).zfill(tam)
            if len(texto) > tam:
                raise ValueError(f"{nombre}={valor} no cabe en {tam} digitos")
        else:
            texto = a_cyymmdd(valor)
        trozos.append(texto)
    return "".join(trozos)


def leer(ruta, layout) -> list:
    """Lee un fichero de ancho fijo completo."""
    with open(ruta, "r", encoding="latin-1") as fh:
        return [parsear_registro(l.rstrip("\n"), layout) for l in fh if l.strip()]


def escribir(ruta, filas, layout) -> None:
    lineas = [serializar_registro(f, layout) for f in filas]
    # LF explicito: en un fichero de ancho fijo no puedes dejar que el
    # sistema operativo decida el salto de linea. En Windows, el modo texto
    # por defecto mete CRLF y te descuadra cualquier lectura por offset.
    with open(ruta, "w", encoding="latin-1", newline="\n") as fh:
        fh.write("\n".join(lineas) + "\n")
