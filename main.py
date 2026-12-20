"""API que sirve los datos del fichero legacy en JSON.

Esta es la capa puente: por abajo lee ficheros de ancho fijo de los anos
noventa, por arriba habla JSON para que una app Flutter los consuma sin
enterarse de lo que hay debajo.

Arrancar con:
    uvicorn main:app --reload
"""

from datetime import date
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

import legacy
from dinero import desglose, euros, IVA_GENERAL, IRPF_NINGUNO

DATOS = Path(__file__).parent / "datos"

app = FastAPI(
    title="Gestoria sobre AS/400",
    description="Capa de compatibilidad entre ficheros de ancho fijo y una app moderna.",
    version="1.0.0",
)


# --------------------------------------------------------------------- modelos

class Cliente(BaseModel):
    codigo: int
    nif: str
    nombre: str
    direccion: str
    poblacion: str
    codigo_postal: str
    fecha_alta: date
    activo: bool


class Factura(BaseModel):
    serie: str
    numero: int
    referencia: str
    cliente: Optional[int]
    fecha: date
    concepto: str
    tipo: Literal["ingreso", "gasto"]
    cobrada: bool
    base: int
    cuota_iva: int
    retencion_irpf: int
    total: int
    total_legible: str


class LineaPresupuesto(BaseModel):
    concepto: str = Field(min_length=1, max_length=40)
    base: int = Field(gt=0, description="Base imponible en centimos")
    tipo_iva: int = Field(default=IVA_GENERAL, ge=0, le=10000)
    tipo_irpf: int = Field(default=IRPF_NINGUNO, ge=0, le=10000)


class Presupuesto(BaseModel):
    cliente: int
    lineas: list[LineaPresupuesto] = Field(min_length=1)


# --------------------------------------------------------- adaptadores legacy

def _clientes_crudo() -> list:
    return legacy.leer(DATOS / "CLIENTES.DAT", legacy.LAYOUT_CLIENTES)


def _facturas_crudo() -> list:
    return legacy.leer(DATOS / "FACTURAS.DAT", legacy.LAYOUT_FACTURAS)


def _cliente(d: dict) -> Cliente:
    return Cliente(
        codigo=d["CLCODI"],
        nif=d["CLNIFC"],
        nombre=d["CLNOMB"],
        direccion=d["CLDIRE"],
        poblacion=d["CLPOBL"],
        codigo_postal=d["CLCPOS"],
        fecha_alta=d["CLFALT"],
        activo=d["CLESTA"] == "A",
    )


def _factura(d: dict) -> Factura:
    g = desglose(d["FACBAS"], d["FACIVA"], d["FACIRP"])
    return Factura(
        serie=d["FACSER"],
        numero=d["FACNUM"],
        referencia=f"{d['FACSER']}-{d['FACNUM']:06d}",
        # En el fichero no hay nulos: la ausencia de cliente es un 0.
        cliente=d["FACCLI"] or None,
        fecha=d["FACFEC"],
        concepto=d["FACCON"],
        tipo="ingreso" if d["FACTIP"] == "I" else "gasto",
        cobrada=d["FACEST"] == "C",
        base=g["base"],
        cuota_iva=g["cuota_iva"],
        retencion_irpf=g["retencion_irpf"],
        total=g["total"],
        total_legible=euros(g["total"]),
    )


# ------------------------------------------------------------------ endpoints

@app.get("/clientes", response_model=list[Cliente], summary="Listado de clientes")
def listar_clientes(activos: Optional[bool] = None):
    filas = [_cliente(d) for d in _clientes_crudo()]
    if activos is not None:
        filas = [c for c in filas if c.activo == activos]
    return filas


@app.get("/clientes/{codigo}", response_model=Cliente, summary="Un cliente")
def obtener_cliente(codigo: int):
    for d in _clientes_crudo():
        if d["CLCODI"] == codigo:
            return _cliente(d)
    raise HTTPException(status_code=404, detail=f"no existe el cliente {codigo}")


@app.get("/facturas", response_model=list[Factura], summary="Listado de facturas")
def listar_facturas(
    tipo: Optional[Literal["ingreso", "gasto"]] = None,
    cliente: Optional[int] = None,
    trimestre: Optional[int] = Query(default=None, ge=1, le=4),
):
    filas = [_factura(d) for d in _facturas_crudo()]
    if tipo:
        filas = [f for f in filas if f.tipo == tipo]
    if cliente:
        filas = [f for f in filas if f.cliente == cliente]
    if trimestre:
        filas = [f for f in filas if (f.fecha.month - 1) // 3 + 1 == trimestre]
    return filas


@app.get("/resumen", summary="Cifras para el modelo 303")
def resumen(trimestre: Optional[int] = Query(default=None, ge=1, le=4)):
    facturas = [_factura(d) for d in _facturas_crudo()]
    if trimestre:
        facturas = [f for f in facturas if (f.fecha.month - 1) // 3 + 1 == trimestre]

    ingresos = [f for f in facturas if f.tipo == "ingreso"]
    gastos = [f for f in facturas if f.tipo == "gasto"]

    iva_repercutido = sum(f.cuota_iva for f in ingresos)
    iva_soportado = sum(f.cuota_iva for f in gastos)
    base_ingresos = sum(f.base for f in ingresos)
    base_gastos = sum(f.base for f in gastos)

    return {
        "trimestre": trimestre,
        "num_ingresos": len(ingresos),
        "num_gastos": len(gastos),
        "base_ingresos": base_ingresos,
        "base_gastos": base_gastos,
        "iva_repercutido": iva_repercutido,
        "iva_soportado": iva_soportado,
        "iva_a_liquidar": iva_repercutido - iva_soportado,
        "retenciones_soportadas": sum(f.retencion_irpf for f in ingresos),
        "resultado": base_ingresos - base_gastos,
        "legible": {
            "iva_a_liquidar": euros(iva_repercutido - iva_soportado),
            "resultado": euros(base_ingresos - base_gastos),
        },
    }


@app.post("/presupuestos", summary="Calcula un presupuesto")
def calcular_presupuesto(p: Presupuesto):
    existe = any(d["CLCODI"] == p.cliente for d in _clientes_crudo())
    if not existe:
        raise HTTPException(status_code=404, detail=f"no existe el cliente {p.cliente}")

    lineas, total = [], 0
    for linea in p.lineas:
        g = desglose(linea.base, linea.tipo_iva, linea.tipo_irpf)
        total += g["total"]
        lineas.append({"concepto": linea.concepto, **g, "total_legible": euros(g["total"])})

    return {
        "cliente": p.cliente,
        "lineas": lineas,
        "total": total,
        "total_legible": euros(total),
    }
