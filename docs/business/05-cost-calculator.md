# Cost Calculator

## Tonko

Versión: 2.1

Estado: Aprobado para implementación

---

# Propósito

Este documento define la calculadora oficial de costos de Tonko.

La calculadora se utiliza para generar cotizaciones basadas en datos reales de impresión 3D, configuración operativa del negocio y reglas financieras definidas por el administrador.

Este documento es la fuente oficial para implementar:

* `QuoteCalculatorService`
* `PricingService`
* `POST /api/v1/admin/orders/{order_id}/quote/`
* `POST /api/v1/admin/calculator/calculate/`
* Pruebas unitarias de cotización
* Futuras recomendaciones de IA

---

# Principio Fundamental

La cotización debe basarse en datos reales obtenidos del laminado.

La fuente oficial es:

```text
Bambu Studio
```

---

# Datos Oficiales de Producción

Los siguientes valores deben obtenerse desde Bambu Studio:

```text
weight_grams

print_time_hours
```

---

## weight_grams

Peso real estimado por Bambu Studio.

Unidad:

```text
gramos
```

---

## print_time_hours

Tiempo real estimado por Bambu Studio.

Unidad:

```text
horas
```

---

# Regla Principal

No se debe generar una cotización final sin:

```text
weight_grams
print_time_hours
```

---

# Variables Configurables

Las siguientes variables deben existir en:

```text
business_config
```

---

## material_cost_per_kg

Costo por kilogramo de material.

Unidad:

```text
MXN
```

---

## electricity_rate_kwh

Tarifa eléctrica por kWh según zona CFE del negocio.

Unidad:

```text
MXN por kWh
```

El administrador puede consultar la tarifa de referencia por código postal desde el panel admin (`GET /api/v1/admin/electricity-rate-lookup/?postal_code=29000`).

---

## labor_cost_per_hour

Tarifa por hora **por defecto** que se precarga al capturar mano de obra manual
en una cotización. Ya no participa directamente en la fórmula — ver sección
"Labor Cost" y "Mano de Obra Manual (labor_entries)" más abajo. El admin puede
sobreescribir la tarifa por cotización o por trabajador extra.

Unidad:

```text
MXN
```

---

## post_processing_cost_per_gram

Costo de postprocesado por gramo.

Unidad:

```text
MXN
```

---

## packaging_cost

Costo fijo de empaque por pedido.

Unidad:

```text
MXN
```

---

## failure_percentage

Porcentaje destinado a cubrir riesgo operativo por fallas.

Unidad:

```text
porcentaje
```

---

## profit_margin_percentage

Margen de ganancia. Valor **por defecto** — se precarga al cotizar, pero el
admin puede sobreescribirlo por cotización individual (ver
"Override de Margen por Cotización" más abajo) sin alterar este default
global. Rango permitido: `0.00` a `999.99` (sin piso ni techo de negocio
impuesto — un admin puede cotizar con 0% de ganancia o con 500%, según el
caso).

Unidad:

```text
porcentaje
```

---

## urgent_multiplier

Multiplicador para prioridad urgente.

Valor inicial recomendado:

```text
1.30
```

---

## express_multiplier

Multiplicador para prioridad express.

Valor inicial recomendado:

```text
1.50
```

---

## full_payment_discount_percentage

Descuento aplicado cuando el cliente paga el 100% al aprobar la cotización.

Valor inicial recomendado:

```text
5.00
```

---

## tax_percentage

Porcentaje de impuesto (IVA) aplicado sobre el precio antes de impuestos.

Unidad:

```text
porcentaje
```

Valor inicial recomendado:

```text
16.00
```

Si el régimen fiscal del negocio no requiere cobrar IVA, se configura en `0.00` y el impuesto no se aplica.

---

# Valores Iniciales Recomendados

Estos valores son iniciales y deben poder modificarse desde administración.

| Variable                         | Valor |
| -------------------------------- | ----- |
| material_cost_per_kg             | 25.00 |
| electricity_rate_kwh             | 1.50  |
| labor_cost_per_hour              | 15.00 |
| post_processing_cost_per_gram    | 0.05  |
| packaging_cost                   | 2.00  |
| failure_percentage               | 10.00 |
| profit_margin_percentage         | 30.00 |
| urgent_multiplier                | 1.30  |
| express_multiplier               | 1.50  |
| full_payment_discount_percentage | 5.00  |
| tax_percentage                   | 16.00 |

---

# Nota sobre Valores Iniciales

Los valores iniciales son configurables.

No deben considerarse valores definitivos del negocio.

Especialmente:

```text
material_cost_per_kg
```

debe ajustarse al costo real del filamento utilizado.

---

# Prioridades

## NORMAL

Multiplicador:

```text
1.00
```

---

## URGENT

Multiplicador:

```text
urgent_multiplier
```

Valor inicial:

```text
1.30
```

---

## EXPRESS

Multiplicador:

```text
express_multiplier
```

Valor inicial:

```text
1.50
```

---

# Fórmula Oficial

Todas las variables internas deben estar en inglés.

Los comentarios del código deben estar en español mexicano.

---

# Material Cost

```python
material_cost = (
    weight_grams / Decimal("1000")
) * material_cost_per_kg
```

---

# Energy Cost

```python
# Si se seleccionó una impresora:
energy_cost = (
    Decimal(printer.power_watts) / Decimal("1000")
) * print_time_hours * electricity_rate_kwh

# Si no se seleccionó impresora:
energy_cost = Decimal("0.00")
```

El costo energético depende de la impresora seleccionada al cotizar.
`electricity_rate_kwh` proviene de `BusinessConfig` y es configurable desde el panel admin.

---

# Labor Cost

La mano de obra ya **no** se deriva de `print_time_hours` — ese campo solo
alimenta `energy_cost` (tiempo que la impresora está corriendo). `labor_cost`
representa tiempo humano real: preparar, quitar soportes, empacar, atender al
cliente, etc.

Cada cotización captura una o más líneas de mano de obra manual
(`labor_entries`): "mi tiempo" repartido en categorías configurables
(Post-procesado, Empaque, Soporte al cliente, ...) más, opcionalmente,
trabajadores extra con su propio nombre y tarifa. Ver sección
"Mano de Obra Manual (labor_entries)".

```python
labor_cost = sum(
    (entry.minutes / Decimal("60")) * entry.hourly_rate
    for entry in labor_entries
)
```

Si no se captura ninguna línea de mano de obra, `labor_cost = 0.00` (aplica al
cotizador público, que no tiene forma de estimar tiempo humano desde un STL).

---

# Mano de Obra Manual (labor_entries)

## Categorías (`LaborTaskType`)

Catálogo editable por el admin (`GET/POST /api/v1/admin/labor-task-types/`,
`GET/PUT/DELETE /api/v1/admin/labor-task-types/{id}/`). Cada categoría tiene
`name`, `display_order`, `is_active`. Valores iniciales:

```text
Post-procesado
Empaque
Soporte al cliente
```

---

## Líneas de una cotización (`QuoteLaborEntry`)

Cada línea que se envía en `labor_entries` al calcular o crear una cotización
tiene:

```text
task_type_id   (UUID, opcional — null si es un trabajador extra sin categoría)
worker_name    (opcional — vacío significa "mi tiempo", quien cotiza)
hourly_rate    (MXN por hora)
minutes        (minutos dedicados)
```

El costo de cada línea se calcula y se congela al crear la cotización
(`cost = (minutes / 60) × hourly_rate`) — no se recalcula después aunque
cambien tarifas o categorías. Si se borra una categoría (`LaborTaskType`), las
líneas ya creadas conservan su `worker_name`/`hourly_rate`/`cost` histórico,
solo pierden la referencia a la categoría (`task_type = null`).

---

# Post Processing Cost

```python
post_processing_cost = (
    weight_grams
    * post_processing_cost_per_gram
    * finish_consumable_factor[finish_level]
)
```

Nivel de acabado (`finish_level`, 0–4, decisión del dueño 2026-11-18). Solo cobra
consumibles; el tiempo de aplicarlos va en mano de obra (la UI precarga los minutos
típicos en la categoría "Post-procesado"). Sin `finish_level`, el booleano
`include_post_processing` equivale a nivel 2 (true) o 0 (false).

| Nivel | Incluye | Factor consumibles | Merma extra | Minutos sugeridos |
|---|---|---|---|---|
| 0 Crudo | Retirar de la cama | 0 | 0% | 2 |
| 1 Básico | Soportes, brim, hilos, rebabas | 0 | 0% | 10 |
| 2 Estándar | Básico + lijado ligero | 1 | 0% | 30 |
| 3 Premium | Lijado completo + primer | 2 | 10% | 120 (+ secado) |
| 4 Pintado | Premium + pintura + barniz | 3 | 10% | 240 (+ 24–48 h de secado) |

---

# Packaging Cost

```python
packaging_cost = packaging_cost
```

---

# Risk Cost

```python
risk_cost = (
    material_cost
    + energy_cost
) * (
    failure_percentage / Decimal("100")
) + (
    material_cost
    + energy_cost
    + post_processing_cost
) * (
    finish_waste_percentage[finish_level] / Decimal("100")
)
```

---

# Depreciation Cost

Desgaste de la impresora seleccionada, prorrateado por las horas que esta
pieza la ocupó. Se captura por impresora en el catálogo (`Printer.purchase_cost`,
`Printer.estimated_lifetime_hours`) — ambos opcionales. Una impresora sin estos
dos datos capturados no aporta costo de depreciación (`$0.00`), no bloquea la
cotización.

```python
if printer and printer.purchase_cost and printer.estimated_lifetime_hours:
    depreciation_cost = (
        printer.purchase_cost / Decimal(printer.estimated_lifetime_hours)
    ) * print_time_hours
else:
    depreciation_cost = Decimal("0.00")
```

No participa en `risk_cost` — el riesgo de fallos es sobre material y energía
desperdiciados en una impresión fallida, no sobre el desgaste del equipo.

---

# Base Cost

```python
base_cost = (
    material_cost
    + energy_cost
    + labor_cost
    + post_processing_cost
    + packaging_cost
    + risk_cost
    + depreciation_cost
)
```

---

# Priority Multiplier

```python
if priority == "NORMAL":
    priority_multiplier = Decimal("1.00")

elif priority == "URGENT":
    priority_multiplier = urgent_multiplier

elif priority == "EXPRESS":
    priority_multiplier = express_multiplier
```

---

# Priority Cost

```python
priority_cost = (
    base_cost
    * priority_multiplier
)
```

---

# Shipping Cost

El costo de envío no se calcula automáticamente.

Debe capturarse manualmente por el administrador.

```python
shipping_cost = manual_shipping_cost
```

---

# Subtotal

```python
subtotal = (
    priority_cost
    + shipping_cost
)
```

---

# Profit Amount

```python
effective_margin = (
    profit_margin_percentage_override
    if profit_margin_percentage_override is not None
    else profit_margin_percentage  # default de BusinessConfig
)

profit_amount = (
    subtotal
    * (
        effective_margin / Decimal("100")
    )
)
```

---

# Override de Margen por Cotización

El admin puede enviar `profit_margin_percentage` en el request de
`/calculator/calculate/` o `/orders/{order_id}/quote/` para usar un margen
distinto al configurado en `business_config`, válido solo para esa
cotización — el default global no cambia. Si no se envía, se usa el de
`business_config` (comportamiento igual al anterior).

El margen efectivamente usado (override o default) se guarda en
`quote_snapshots.profit_margin_percentage` — el snapshot siempre refleja lo
que realmente se cobró, no el default vigente al momento de consultar.

---

# Total Before Discount

```python
total_before_discount = (
    subtotal
    + profit_amount
)
```

---

# Full Payment Discount

Solo aplica si el cliente selecciona:

```text
FULL_PAYMENT
```

---

```python
discount_amount = (
    total_before_discount
    * (
        full_payment_discount_percentage / Decimal("100")
    )
)
```

---

# Price Before Tax

```python
price_before_tax = (
    total_before_discount
    - discount_amount
)
```

---

# Tax Amount (IVA)

```python
tax_amount = (
    price_before_tax
    * (
        tax_percentage / Decimal("100")
    )
)
```

Si `tax_percentage = 0`, el impuesto es `0.00`.

Al aceptar una cotización con pago completo, el IVA se recalcula sobre la base con descuento aplicado.

---

# Total Price

```python
total_price = (
    price_before_tax
    + tax_amount
)
```

---

# Rounding Adjustment (redondeo a peso entero)

Decisión explícita del usuario (2026-10-06, reemplaza el precio psicológico
terminado en `.99` usado del 2026-09-18 al 2026-10-06): con pago mixto
efectivo/transferencia, los centavos no aportan nada y en efectivo generan
fricción real (nadie trae monedas de 90 centavos). El total que se cobra
sube al peso entero siguiente, nunca cobra menos de lo calculado, y el
salto máximo es de `$0.99`.

```python
def round_up_to_whole_peso(value: Decimal) -> Decimal:
    return value.to_integral_value(rounding=ROUND_CEILING).quantize(Decimal("0.01"))


rounding_adjustment = round_up_to_whole_peso(total_price) - total_price
total_price = round_up_to_whole_peso(total_price)
```

Ejemplo: `total_price = 4114.27` → `rounding_adjustment = 0.73` →
`total_price final = 4115.00`. Si `total_price` ya es un peso entero,
`rounding_adjustment = 0.00` y no cambia.

`rounding_adjustment` se guarda como su propia columna (`quotes.rounding_adjustment`)
y aparece como línea propia en el desglose (solo si es mayor a `$0.00`) —
así `Subtotal + Ganancia − Descuento + IVA + Ajuste de precio` siempre
suma exacto al `TOTAL`, en vez de dejar una diferencia de centavos sin
explicar. Al aceptar una cotización con descuento (pago completo y/o código),
el ajuste se recalcula sobre el nuevo total con descuento — el total que
el cliente termina pagando también queda en peso entero.

---

# Fórmula Completa

```python
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP


def calculate_quote_price(
    weight_grams: Decimal,
    print_time_hours: Decimal,
    material_cost_per_kg: Decimal,
    electricity_rate_kwh: Decimal,
    labor_entries: list[dict],
    post_processing_cost_per_gram: Decimal,
    packaging_cost: Decimal,
    failure_percentage: Decimal,
    profit_margin_percentage: Decimal,
    priority: str,
    urgent_multiplier: Decimal,
    express_multiplier: Decimal,
    shipping_cost: Decimal,
    full_payment_discount_percentage: Decimal,
    full_payment_selected: bool,
    tax_percentage: Decimal,
    printer_power_watts: int | None = None,
    printer_purchase_cost: Decimal | None = None,
    printer_estimated_lifetime_hours: int | None = None,
    profit_margin_percentage_override: Decimal | None = None,
) -> dict:
    """
    Calcula el precio final de una cotización usando
    datos reales de Bambu Studio y configuración del negocio.
    """

    material_cost = (
        weight_grams / Decimal("1000")
    ) * material_cost_per_kg

    # Costo energético basado en watts de la impresora seleccionada.
    # Si no hay impresora, el costo es cero.
    if printer_power_watts is not None:
        energy_cost = (
            Decimal(printer_power_watts) / Decimal("1000")
        ) * print_time_hours * electricity_rate_kwh
    else:
        energy_cost = Decimal("0.00")

    # Depreciación de la impresora seleccionada, prorrateada por las horas
    # que esta pieza la ocupó. $0 si la impresora no tiene ambos datos
    # capturados en su catálogo (compra opcional al registrar la impresora).
    if printer_purchase_cost and printer_estimated_lifetime_hours:
        depreciation_cost = (
            printer_purchase_cost / Decimal(printer_estimated_lifetime_hours)
        ) * print_time_hours
    else:
        depreciation_cost = Decimal("0.00")

    # Mano de obra manual: cada entry = {hourly_rate, minutes, ...}.
    # print_time_hours NO participa aquí — solo alimenta energy_cost y depreciation_cost.
    labor_cost = sum(
        (entry["minutes"] / Decimal("60")) * entry["hourly_rate"]
        for entry in labor_entries
    ) if labor_entries else Decimal("0.00")

    post_processing_cost = (
        weight_grams
        * post_processing_cost_per_gram
    )

    risk_cost = (
        material_cost
        + energy_cost
    ) * (
        failure_percentage / Decimal("100")
    )

    base_cost = (
        material_cost
        + energy_cost
        + labor_cost
        + post_processing_cost
        + packaging_cost
        + risk_cost
        + depreciation_cost
    )

    if priority == "NORMAL":
        priority_multiplier = Decimal("1.00")
    elif priority == "URGENT":
        priority_multiplier = urgent_multiplier
    elif priority == "EXPRESS":
        priority_multiplier = express_multiplier
    else:
        raise ValueError("Invalid priority")

    priority_cost = (
        base_cost
        * priority_multiplier
    )

    subtotal = (
        priority_cost
        + shipping_cost
    )

    # Override opcional: válido solo para esta cotización, no cambia el
    # default guardado en business_config.
    effective_margin = (
        profit_margin_percentage_override
        if profit_margin_percentage_override is not None
        else profit_margin_percentage
    )

    profit_amount = (
        subtotal
        * (
            effective_margin / Decimal("100")
        )
    )

    total_before_discount = (
        subtotal
        + profit_amount
    )

    discount_amount = Decimal("0.00")

    if full_payment_selected:
        discount_amount = (
            total_before_discount
            * (
                full_payment_discount_percentage
                / Decimal("100")
            )
        )

    price_before_tax = (
        total_before_discount
        - discount_amount
    )

    tax_amount = (
        price_before_tax
        * (tax_percentage / Decimal("100"))
    )

    total_price = round_money(
        price_before_tax
        + tax_amount
    )

    # El total sube al peso entero siguiente — nunca cobra menos de lo
    # calculado, máximo +$0.99.
    rounded_total_price = round_up_to_whole_peso(total_price)
    rounding_adjustment = rounded_total_price - total_price
    total_price = rounded_total_price

    return {
        "material_cost": round_money(material_cost),
        "energy_cost": round_money(energy_cost),
        "labor_cost": round_money(labor_cost),
        "post_processing_cost": round_money(
            post_processing_cost
        ),
        "packaging_cost": round_money(packaging_cost),
        "risk_cost": round_money(risk_cost),
        "depreciation_cost": round_money(depreciation_cost),
        "base_cost": round_money(base_cost),
        "priority_multiplier": priority_multiplier,
        "priority_cost": round_money(priority_cost),
        "shipping_cost": round_money(shipping_cost),
        "subtotal": round_money(subtotal),
        "profit_amount": round_money(profit_amount),
        "discount_amount": round_money(discount_amount),
        "tax_amount": round_money(tax_amount),
        "rounding_adjustment": rounding_adjustment,
        "total_price": total_price,
        "profit_margin_percentage_used": effective_margin,
    }


def round_money(value: Decimal) -> Decimal:
    """
    Redondea importes monetarios a dos decimales.
    """

    return value.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def round_up_to_whole_peso(value: Decimal) -> Decimal:
    """
    Redondea hacia arriba al peso entero siguiente.
    """

    return value.to_integral_value(rounding=ROUND_CEILING).quantize(Decimal("0.01"))
```

---

# Regla de Redondeo

Todos los importes monetarios deben redondearse a:

```text
2 decimales
```

---

## Método Recomendado

Usar:

```python
Decimal
```

No usar:

```python
float
```

---

## Redondeo

```python
ROUND_HALF_UP
```

---

# Campos Guardados en quotes

El resultado de la calculadora debe almacenarse en:

```text
quotes
```

---

## Campos

```text
weight_grams

print_time_hours

material_cost

energy_cost

labor_cost

post_processing_cost

packaging_cost

risk_cost

depreciation_cost

shipping_cost

subtotal

profit_amount

discount_amount

tax_amount

rounding_adjustment

total_price
```

---

## Líneas de mano de obra

Además de `quotes`, cada línea de `labor_entries` enviada al crear la
cotización se guarda en `quote_labor_entries` (una fila por línea — ver
"Mano de Obra Manual (labor_entries)"). `quotes.labor_cost` es la suma ya
calculada; `quote_labor_entries` es el detalle auditable de cómo se llegó a
ese total.

---

# Snapshot de Configuración

Cada cotización debe guardar un snapshot en:

```text
quote_snapshots
```

---

# Campos del Snapshot

```text
material_cost_per_kg

electricity_rate_kwh

labor_cost_per_hour

post_processing_cost_per_gram

packaging_cost

failure_percentage

profit_margin_percentage

urgent_multiplier

express_multiplier

full_payment_discount_percentage

tax_percentage

printer_name        (nombre de la impresora al cotizar, o NULL)

printer_power_watts (watts de la impresora al cotizar, o NULL)

printer_purchase_cost           (costo de compra de la impresora al cotizar, o NULL)

printer_estimated_lifetime_hours (vida útil estimada en horas al cotizar, o NULL)
```

---

# Regla de Snapshot

Cada vez que se cree una cotización:

1. Se consulta `business_config`.
2. Se calcula la cotización.
3. Se guarda el registro en `quotes`.
4. Se guarda el registro en `quote_snapshots`.
5. Se genera un evento `QUOTE_CREATED` en `order_events`.

---

# Endpoint Administrativo

## Calculate Without Saving

Este endpoint sirve para simular una cotización sin crearla.

```http
POST /api/v1/admin/calculator/calculate/
```

---

## Request

```json
{
  "weight_grams": 250.00,
  "print_time_hours": 12.50,
  "priority": "NORMAL",
  "shipping_cost": 120.00,
  "printer_id": "uuid-de-la-impresora-o-null",
  "full_payment_selected": false,
  "include_post_processing": true,
  "labor_entries": [
    {
      "task_type_id": "uuid-de-la-categoria-o-null",
      "worker_name": "",
      "hourly_rate": 15.00,
      "minutes": 750.00
    }
  ],
  "profit_margin_percentage": 30.00
}
```

`labor_entries` es opcional (default `[]` → `labor_cost = 0.00`).
`worker_name` vacío significa "mi tiempo" (quien cotiza); con nombre es un
trabajador extra. Se puede repetir una línea por cada categoría con minutos
capturados, más una por cada trabajador extra agregado.

`profit_margin_percentage` es opcional (rango `0.00`–`999.99`). Si se omite,
se usa el default de `business_config`. Si se envía, reemplaza el default
solo para esta cotización — ver "Override de Margen por Cotización".

---

## Response

```json
{
  "material_cost": 6.25,
  "energy_cost": 6.25,
  "labor_cost": 187.50,
  "post_processing_cost": 12.50,
  "packaging_cost": 2.00,
  "risk_cost": 1.25,
  "depreciation_cost": 0.00,
  "base_cost": 215.75,
  "priority_multiplier": 1.00,
  "priority_cost": 215.75,
  "shipping_cost": 120.00,
  "subtotal": 335.75,
  "profit_amount": 100.73,
  "discount_amount": 0.00,
  "tax_amount": 69.84,
  "rounding_adjustment": 0.69,
  "total_price": 507.00
}
```

---

# Endpoint para Crear Cotización

```http
POST /api/v1/admin/orders/{order_id}/quote/
```

---

## Request

```json
{
  "weight_grams": 250.00,
  "print_time_hours": 12.50,
  "shipping_cost": 120.00,
  "printer_id": "uuid-de-la-impresora-o-null",
  "include_post_processing": true,
  "labor_entries": [
    { "task_type_id": "uuid-de-la-categoria-o-null", "worker_name": "", "hourly_rate": 15.00, "minutes": 750.00 }
  ],
  "profit_margin_percentage": 30.00
}
```

Al crear la cotización, cada línea de `labor_entries` se guarda además como
una fila en `quote_labor_entries` (ver "Mano de Obra Manual"). El margen
efectivo (override o default) se guarda en `quote_snapshots.profit_margin_percentage`.

---

## Regla

Este endpoint sí debe guardar:

* `quotes`
* `quote_snapshots`
* `order_events`

---

# Ejemplo de Cálculo

## Datos

```text
weight_grams = 250.00

print_time_hours = 12.50

material_cost_per_kg = 25.00

electricity_rate_kwh = 1.50

printer_power_watts = 200  (o NULL si no se seleccionó impresora)

labor_entries = [{ hourly_rate: 15.00, minutes: 750.00 }]  (750 min = 12.5h, solo para reproducir el ejemplo)

post_processing_cost_per_gram = 0.05

packaging_cost = 2.00

failure_percentage = 10.00

profit_margin_percentage = 30.00

priority = NORMAL

shipping_cost = 120.00

full_payment_selected = false
```

---

## Resultado

```text
material_cost = 6.25

energy_cost = 6.25

labor_cost = 187.50

post_processing_cost = 12.50

packaging_cost = 2.00

risk_cost = 1.25

depreciation_cost = 0.00  (impresora sin purchase_cost/estimated_lifetime_hours capturados)

base_cost = 215.75

priority_multiplier = 1.00

priority_cost = 215.75

subtotal = 335.75

profit_amount = 100.73

discount_amount = 0.00

rounding_adjustment = 0.52

total_price = 437.00
```

---

# Ejemplo con Pago Completo

## Datos

```text
total_before_discount = 436.48

full_payment_discount_percentage = 5.00
```

---

## Resultado

```text
discount_amount = 21.82

rounding_adjustment = 0.34

total_price = 415.00
```

---

# Validaciones

## weight_grams

Debe ser mayor que:

```text
0
```

---

## print_time_hours

Debe ser mayor que:

```text
0
```

---

## shipping_cost

Debe ser mayor o igual a:

```text
0
```

---

## labor_entries

`hourly_rate` y `minutes` deben ser mayores o iguales a:

```text
0
```

`labor_entries` en sí es opcional — una lista vacía es válida y da
`labor_cost = 0.00`.

---

## percentages

Deben ser mayores o iguales a:

```text
0
```

---

## priority

Debe ser uno de:

```text
NORMAL
URGENT
EXPRESS
```

---

# Errores Esperados

## Peso Inválido

```json
{
  "success": false,
  "message": "Validation error",
  "errors": {
    "weight_grams": [
      "Weight must be greater than zero."
    ]
  }
}
```

---

## Tiempo Inválido

```json
{
  "success": false,
  "message": "Validation error",
  "errors": {
    "print_time_hours": [
      "Print time must be greater than zero."
    ]
  }
}
```

---

# Pruebas Unitarias Requeridas

Se deben probar al menos:

* Cálculo normal.
* Cálculo urgente.
* Cálculo express.
* Cálculo con envío.
* Cálculo sin envío.
* Cálculo con pago completo.
* Cálculo con peso inválido.
* Cálculo con tiempo inválido.
* Redondeo correcto.
* Uso correcto de `Decimal`.
* Cálculo sin `labor_entries` → `labor_cost = 0.00`.
* Cálculo con varias líneas de `labor_entries` (mano de obra propia + trabajador extra).
* `print_time_hours` no afecta `labor_cost` (solo `energy_cost`).
* Sin `profit_margin_percentage` en el request, se usa el default de `business_config`.
* Con `profit_margin_percentage` en el request, reemplaza el default solo para esa cotización.
* `profit_margin_percentage` acepta 0% y 500% sin error de validación.
* El margen efectivo (override o default) queda guardado en `quote_snapshots`.

---

# Reglas para IA Futura

La IA podrá sugerir valores.

La IA no podrá modificar la fórmula oficial.

La IA no podrá aprobar precios.

La IA no podrá cambiar configuración financiera.

---

# Objetivo

Garantizar que toda cotización de Tonko sea:

* Reproducible.
* Auditable.
* Explicable.
* Consistente.
* Basada en datos reales.
* Independiente de IA durante el MVP.

---

# Estado del Documento

Versión: 2.1

Estado:

Aprobado para implementación.

Fuente oficial para:

* QuoteCalculatorService
* PricingService
* Tests
* Admin Calculator
* Quote Creation Endpoint
* Futuras integraciones de IA

Fin del documento.
