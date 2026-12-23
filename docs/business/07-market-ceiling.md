# Regla de techo de mercado

Complementa la fórmula de costo de [05-cost-calculator.md](05-cost-calculator.md): el costo dice
lo **mínimo** que se cobra; el techo de mercado dice lo **máximo** a lo que se vende. Está en
Tonko desde el 2026-12-22: los techos se registran en **Catálogo → Techos de mercado** (sección 11)
y al cotizar el panel "Techo de mercado" calcula origen (A/B/D, o C si lo escribes a mano), caso
1/2/3 y el margen para cobrar justo al techo (`MarketCeilingCheck.vue`, `evaluateCeiling()` en
`frontend/src/utils/pricingRules.ts`).

Valores pendientes de definir por el dueño están marcados con **[POR DEFINIR]**.

---

## 1. Definiciones

- **Costo total:** todo lo que calcula `QuoteCalculatorService`. Incluye material, luz,
  depreciación, empaque, riesgo de fallas y **mano de obra** (quitar soportes, limpiar, empacar,
  atender). Una cotización sin minutos de mano de obra tiene el piso más bajo de lo real.
- **Techo de mercado:** precio al que la gente compra ese producto en Tuxtla Gutiérrez, sin
  importar el costo.
- **Precio comparable:** el **total que ve el cliente**, con IVA y redondeo al peso. Nunca se
  compara el techo contra un precio sin IVA.

## 2. Cómo obtener el techo (usar la primera fuente disponible)

| Origen | Cuándo | Qué hacer |
|---|---|---|
| **A** | Hay un techo registrado (sección 9) de hace menos de 3 meses | Usarlo directo |
| **B** | Hay un techo registrado de hace más de 3 meses | Usarlo y marcarlo **POR ACTUALIZAR** |
| **C** | No hay techo registrado | Buscarlo (ver abajo) |
| **D** | No hay datos ni forma de buscar | Usar el techo por categoría (sección 4), **extremo bajo**, marcado **ESTIMADO, SIN VALIDAR** |

**Búsqueda (origen C):**
- Facebook Marketplace como fuente principal; Mercado Libre solo como referencia.
- Tomar 5–10 publicaciones de un **producto equivalente** (sección 3).
- Techo = **mediana** de los precios (con tan pocas muestras, la moda no es confiable).
- Si solo hay precios de Mercado Libre, restar ~20 % (ahí suelen ser más caros).

## 3. Producto equivalente

Solo se compara contra publicaciones con:
- **Tamaño** parecido (±20 % en la medida más grande).
- **Mismo número de colores** (un color, multicolor con AMS o pintado).
- **Mismo tipo de acabado** (crudo, lijado, tipo resina, pintado).

Si el acabado propio es claramente mejor que el de las publicaciones (por ejemplo, tipo resina
contra crudo), el precio puede quedar **hasta 30 % arriba** del techo encontrado.

## 4. Techo estimado por categoría (provisional, origen D)

Con origen D se usa siempre el **extremo bajo** del rango.

| Categoría | Techo estimado |
|---|---|
| Piezas pequeñas en serie (fichas, llaveros simples) | $2–5 por pieza |
| Llaveros / figuras chicas (≤ 5 cm) | $30–60 |
| Figuras medianas (5–15 cm) | $80–250 |
| Figuras grandes (> 15 cm) | $250–600 |
| Piezas funcionales (soportes, organizadores, repuestos) | Sin estimado: buscar siempre (origen C) |
| Productos de temporada | +20–30 % sobre su categoría durante la temporada |
| Personalizados (nombre, logo, diseño propio) | +30–50 % sobre su categoría |

## 5. Precio por tipo de cliente

- **Público:** el **mayor** entre "costo × 3" (margen 200 %) y "un poco abajo del techo", sin pasar
  el techo. El ×3 es el **piso** del precio a público, no su tope: si el techo da más, se cobra
  cerca del techo.
- **Amigos / Familiares / Escuelas:** margen de Configuración (100 % hoy).
- **Mayoreo:** margen de Configuración (**75 %**). Solo en el caso 2 (sección 6) se puede bajar a
  40–70 %.

## 6. Regla de decisión (en cada cotización)

| Caso | Condición | Qué hacer |
|---|---|---|
| **1** | Costo × 3 ≤ techo | Vender a público cerca del techo (sección 5) |
| **2** | Costo × 3 > techo, pero costo ≤ techo ÷ 2 | Vender a público **al techo**. El mayoreo va abajo del techo (40–70 % de margen si hace falta) |
| **3** | Costo > techo ÷ 2 | No es rentable así. Optimizar (más piezas por placa, menos cambios de color en el AMS, menos tiempo por pieza) o descartar |

Reglas que aplican siempre:
- **Nunca** vender abajo del costo total.
- **Ganancia mínima por hora de impresora:** ganancia ÷ horas de impresión ≥ **$30/h**.
  Si no se alcanza, el producto cae en el caso 3 aunque el techo lo permita: la A1 es un recurso
  limitado y esas horas valen más en otro trabajo. Ejemplo: PokeTreeDeco (placas 1, 2 y 4) a $95
  deja $54.47 en 2.92 h = $18.65/h → no alcanza a precio de costo × 3; a precio de techo sí.
- **Pedido mínimo: $100, solo para pedidos por encargo** (hay que laminar e imprimir algo nuevo).
  No es para rechazar al cliente:
  - **Productos ya impresos (en existencia):** sin mínimo; se venden sueltos a cualquier precio
    arriba del costo.
  - **Encargo menor a $100:** ofrecer completar con otra pieza (llavero, figura) o cobrar $100.
    Cubre el tiempo fijo de atender, laminar, preparar la impresora y entregar.
  - **Clientes frecuentes:** se puede perdonar, a criterio del dueño.
- **Producto único en la zona** (0 publicaciones equivalentes en Marketplace Tuxtla en los
  últimos 30 días): se puede subir hasta 30 % sobre el techo de su categoría.
- Envío, entrega a domicilio y comisiones van como **línea aparte**.

## 7. Canal de venta

| Canal | Ajuste |
|---|---|
| Facebook Marketplace | Precio público normal |
| Mercado Libre | Sumar la comisión (~15–20 %) y el envío **antes** de comparar con el techo |
| Pedido personalizado por WhatsApp | Precio público + recargo de personalizado (sección 4) |
| Escuelas / eventos | Margen de su tipo de cliente; aplica el pedido mínimo |

## 8. Descuentos y cupones

Ningún descuento, ni sumado con otros (códigos de descuento, 10 % por pago completo, precio de
mayoreo), puede dejar el precio final abajo del **costo total**. Si un cupón lo haría, se limita
hasta el costo.

## 9. Personajes con licencia

Pokémon, Grogu y cualquier personaje con derechos de autor:
- Se venden **solo por pedido directo** (WhatsApp), nunca en publicación abierta en Marketplace o
  Mercado Libre: pueden bajar la publicación o reportar la cuenta.
- Sus techos se registran igual, marcados como "licencia".
- Los productos propios (diseños originales) no tienen esta restricción.

## 10. Salida en cada cotización

- Costo total por pieza (con mano de obra)
- Precio sugerido por tipo de cliente (público / amigos / familiares / escuelas / mayoreo)
- Techo usado, su origen (A / B / C / D) y su fecha
- Caso de decisión (1 / 2 / 3)
- Ganancia por hora de impresora contra el mínimo
- Aviso si el encargo queda abajo del pedido mínimo ($100)

En el dashboard, "Ganancia real del mes" y "Ganancia real por mes" miden lo mismo con pedidos ya
entregados: cobrado − IVA − costo (ya con descuentos), y la ganancia por hora de impresora del mes
contra el mínimo de $30/h.

Los dos mínimos ($30/h y pedido mínimo de $100) se editan en Configuración → "Ganancia, descuentos
e impuestos"; los valores de este documento son los de fábrica.
- Aviso si el techo es **ESTIMADO** o **POR ACTUALIZAR**, o si el producto es de licencia

## 11. Techos registrados

Se registran en Tonko (Catálogo → Techos de mercado), no aquí. La tabla queda como historial del
primer techo, que ya se cargó en el sistema.

| Producto | Techo por pieza | Techo por juego | Licencia | Fuente | Fecha |
|---|---|---|---|---|---|
| Fichas (juego de 16 para tabla) | $2 con competencia; $5 sin competencia local | ~$32 / $80 | No | Comentarios en grupo de Facebook | 2026-12-19 |

## 12. Registro de ventas reales

Cada venta es un dato para ajustar el techo. Anotar:

| Fecha | Producto | Canal | Precio | Días en venderse | Notas |
|---|---|---|---|---|---|
| | | | | | |

- Se vendió rápido → el techo puede subir.
- No se vendió en 2 semanas **estando publicado de verdad** (Marketplace activo, historias) → el
  precio está arriba del techo. Sin publicar no cuenta como dato.

## 13. Actualización

Revisar los techos registrados cada 3 meses y antes de cada temporada: Día de Muertos, Navidad,
14 de febrero y Día de las Madres.
