# gestoria-legacy

Capa de compatibilidad entre ficheros de ancho fijo estilo **AS/400** y una
aplicación moderna. Por abajo lee registros de los años noventa, por arriba
habla JSON.

El dominio es una gestoría pequeña: clientes, facturas de ingreso y gasto,
presupuestos y las cifras del modelo 303.

> **Los datos son inventados.** Replican la *forma* de los datos de un IBM i,
> no los datos de ningún sistema real. La semilla es fija, así que los
> ficheros salen idénticos en cualquier máquina.

---

## Por qué existe

Casi todo el código que se enseña en un portfolio empieza en una base de
datos limpia. En la vida real, muchas veces empieza en un sistema que lleva
treinta años funcionando y que nadie quiere tocar.

Este proyecto es lo segundo: el puente.

---

## El formato legacy

Así llega un registro de factura. 82 caracteres, sin un solo separador:

```
FA0000220000301250106CUENTAS ANUALES Y DEPOSITO              0000002500021001500IC
```

Y así se descompone:

| Posición | Campo    | Ancho | Contenido        | Significado                |
|----------|----------|-------|------------------|----------------------------|
| 1–2      | `FACSER` | 2     | `FA`             | Serie                      |
| 3–8      | `FACNUM` | 6     | `000002`         | Número de factura          |
| 9–14     | `FACCLI` | 6     | `000030`         | Código de cliente          |
| 15–21    | `FACFEC` | 7     | `1250106`        | Fecha, **CYYMMDD**         |
| 22–61    | `FACCON` | 40    | `CUENTAS ANU...` | Concepto, relleno a 40     |
| 62–72    | `FACBAS` | 11    | `00000025000`    | Base imponible en céntimos |
| 73–76    | `FACIVA` | 4     | `2100`           | IVA en puntos básicos      |
| 77–80    | `FACIRP` | 4     | `1500`           | IRPF en puntos básicos     |
| 81       | `FACTIP` | 1     | `I`              | Ingreso / Gasto            |
| 82       | `FACEST` | 1     | `C`              | Cobrada / Pendiente        |

### Las rarezas, y por qué están ahí

**`1250106` es el 6 de enero de 2025.** El formato es CYYMMDD: un dígito de
siglo (`0` = 19xx, `1` = 20xx) y seis de fecha. Se inventó para ahorrar un
byte y sobrevivir al efecto 2000, y sigue en producción hoy.

**Los nombres de campo tienen 6 caracteres** y un prefijo de dos por fichero
(`CL` clientes, `FAC` facturas). Es el límite del DDS, el lenguaje con el que
se definían los ficheros físicos.

**El texto se rellena con espacios y los números con ceros.** No hay nulos:
la ausencia de cliente en una factura de gasto es un `000000`, no un vacío.

**No hay claves ajenas.** `FACCLI` apunta a `CLCODI` por convenio, nada más.
La integridad la garantizaba el programa RPG que escribía los registros.

**El salto de línea es LF explícito.** En un fichero de ancho fijo no puedes
dejar que el sistema operativo decida: en Windows, el modo texto por defecto
mete CRLF y descuadra cualquier lectura por posición.

---

## El dinero

**Todo entero, en céntimos. Nunca `float`.** `0.1 + 0.2 != 0.3` en coma
flotante, y una factura que descuadra un céntimo es una factura mal hecha.

Los tipos impositivos van en puntos básicos (1 % = 100 bp) por lo mismo:
el 21 % es `2100`, un entero exacto.

Y el redondeo es `ROUND_HALF_UP`, que es lo que espera la AEAT:

```python
round(2.5)   # 2  <- Python redondea al par más cercano
aplicar_tipo(5, 5000)  # 3  <- lo correcto para Hacienda
```

Hay un test dedicado solo a ese empate.

---

## Cómo se ejecuta

```bash
pip install -r requirements.txt
python generar_datos.py        # crea datos/CLIENTES.DAT y datos/FACTURAS.DAT
uvicorn main:app --reload      # API en http://127.0.0.1:8000
```

Documentación interactiva en `http://127.0.0.1:8000/docs`.

Las comprobaciones corren sin dependencias:

```bash
python test_gestoria.py        # o: pytest test_gestoria.py
```

---

## Endpoints

| Método | Ruta                | Qué hace                                              |
|--------|---------------------|-------------------------------------------------------|
| `GET`  | `/clientes`         | Listado. `?activos=true\|false`                       |
| `GET`  | `/clientes/{codigo}`| Un cliente. 404 si no existe                          |
| `GET`  | `/facturas`         | Listado. `?tipo=ingreso\|gasto&cliente=&trimestre=1-4` |
| `GET`  | `/resumen`          | Cifras del modelo 303. `?trimestre=1-4`               |
| `POST` | `/presupuestos`     | Calcula un presupuesto a partir de sus líneas         |

Ejemplo de respuesta de `/resumen?trimestre=1`:

```json
{
  "trimestre": 1,
  "num_ingresos": 7,
  "num_gastos": 2,
  "iva_repercutido": 34650,
  "iva_soportado": 14100,
  "iva_a_liquidar": 20550,
  "legible": { "iva_a_liquidar": "205,50 EUR" }
}
```

---

## Estructura

```
legacy.py           Layouts, parser y serializador de ancho fijo
dinero.py           Céntimos, IVA, IRPF y redondeo AEAT
main.py             API FastAPI
generar_datos.py    Genera los .DAT (semilla fija, reproducible)
test_gestoria.py    11 comprobaciones, sin dependencias
datos/              12 clientes, 45 facturas
app/                Hueco para el cliente Flutter
```

---

## Pendiente

- [ ] App Flutter que consuma la API (ver `app/README.md`)
- [ ] Escritura: dar de alta facturas en el fichero, no solo leerlas
- [ ] Exportar el resumen trimestral a PDF
