<template>
  <div class="p-4 sm:p-6 w-full">
    <div class="flex flex-wrap items-center justify-between gap-3 mb-6">
      <div>
        <h1 class="text-xl font-semibold text-fg">Catálogo de temporada</h1>
        <p class="text-line text-sm mt-0.5">Tus productos, su costo real y sus tres precios por pieza</p>
      </div>
      <button
        class="px-4 py-2 rounded-lg bg-brand text-accent-ink text-sm font-medium hover:bg-brand/90 transition-colors"
        @click="openCreateModal"
      >+ Nuevo producto</button>
    </div>

    <!-- Próximas fechas -->
    <section class="mb-6" aria-labelledby="upcoming-title">
      <h2 id="upcoming-title" class="flex items-center gap-1 text-sm font-semibold text-fg mb-2">
        Próximas fechas
        <InfoTooltip text="Las siguientes fechas comerciales y cuántos productos tienes para cada una. 6 semanas antes te avisa 'Ya deberías estar produciendo'. Toca una tarjeta para ver solo sus productos." />
      </h2>
      <div v-if="upcoming.length === 0 && loading" class="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div v-for="i in 4" :key="i" class="h-24 bg-surface rounded-xl animate-pulse" />
      </div>
      <div v-else class="grid grid-cols-2 md:grid-cols-4 gap-3">
        <button
          v-for="s in upcoming.slice(0, 4)"
          :key="s.season"
          type="button"
          :aria-pressed="seasonFilter === s.season"
          :class="[
            'text-left bg-surface border rounded-xl px-3 py-2.5 transition-colors',
            seasonFilter === s.season ? 'border-brand' : 'border-line/20 hover:border-line/40',
          ]"
          @click="seasonFilter = seasonFilter === s.season ? '' : s.season"
        >
          <p class="text-fg text-sm font-medium">{{ s.label }}</p>
          <p class="text-line text-xs">{{ formatShortDate(s.date) }} · faltan {{ s.days_left }} días</p>
          <p v-if="s.should_be_producing" class="text-warning text-xs mt-1">Ya deberías estar produciendo</p>
          <p v-else class="text-line/70 text-xs mt-1">Empieza a producir el {{ formatShortDate(s.start_production_on) }}</p>
          <p class="text-line/70 text-xs">{{ s.product_count }} producto{{ s.product_count === 1 ? '' : 's' }}</p>
        </button>
      </div>
      <p class="text-line/70 text-xs mt-2">Aviso con {{ leadDays / 7 }} semanas de anticipación para producir, fotografiar y publicar.</p>
    </section>

    <!-- Filtro por temporada -->
    <div class="flex flex-wrap items-center gap-1.5 mb-4">
      <InfoTooltip text="Muestra solo los productos de una fecha de venta. 'Todas' los muestra todos." />
      <button
        v-for="opt in [{ value: '', label: 'Todas' }, ...seasons]"
        :key="opt.value"
        type="button"
        :aria-pressed="seasonFilter === opt.value"
        :class="[
          'px-3 py-1 rounded-lg text-xs font-medium transition-colors',
          seasonFilter === opt.value ? 'bg-brand text-accent-ink' : 'bg-surface text-line border border-line/20 hover:text-fg',
        ]"
        @click="seasonFilter = opt.value"
      >{{ opt.label }}</button>
    </div>

    <div v-if="loading" class="space-y-3">
      <div v-for="i in 3" :key="i" class="h-20 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="products.length === 0" class="text-center py-16">
      <IconCalendar class="w-10 h-10 mx-auto mb-3 text-line/40" aria-hidden="true" />
      <p class="text-line">{{ seasonFilter ? 'No hay productos para esta fecha' : 'Todavía no tienes productos en el catálogo' }}</p>
      <p class="text-line/70 text-xs mt-1">Agrega uno subiendo el .gcode.3mf de Bambu Studio.</p>
    </div>

    <!-- Dos columnas en pantallas anchas: aprovecha todo el ancho -->
    <div v-else class="grid gap-2 xl:grid-cols-2">
      <div v-for="p in products" :key="p.id" class="bg-surface border border-line/20 rounded-xl px-4 py-3">
        <div class="flex flex-wrap items-start gap-4">
          <div class="flex-1 min-w-48">
            <div class="flex items-center gap-2 flex-wrap">
              <p class="text-fg text-sm font-medium">{{ p.name }}</p>
              <span class="text-xs px-1.5 py-0.5 rounded bg-line/10 text-line">{{ p.season_label }}</span>
              <span v-if="!p.is_active" class="text-xs px-1.5 py-0.5 rounded bg-line/20 text-line">Inactivo</span>
            </div>
            <p class="text-line text-xs mt-1">
              {{ trimDecimal(p.grams_per_piece) }} g · {{ formatHours(Number(p.print_hours_per_piece)) }} por pieza ·
              {{ p.pieces_per_plate }} por placa
              <span v-if="p.material_name"> · {{ p.material_name }}</span>
            </p>
            <p class="flex items-center gap-1 text-line/70 text-xs">
              Costo real: {{ formatMXN(p.pricing.cost) }}
              <InfoTooltip text="Lo que te cuesta producir una pieza: material + luz + desgaste de la impresora + % de fallas + tu tiempo + extras. Las tarifas salen de Configuración." />
            </p>
            <div class="flex items-center gap-2 mt-2">
              <span class="inline-flex items-center gap-1 text-xs text-line">
                En existencia
                <InfoTooltip text="Piezas ya impresas listas para vender. Súmale al terminar de imprimir y réstale al vender. No llevan pedido mínimo." />
              </span>
              <button
                type="button"
                :aria-label="`Restar una pieza de ${p.name}`"
                :title="p.stock_quantity === 0 ? 'No hay piezas que restar' : undefined"
                :disabled="p.stock_quantity === 0 || stockSaving === p.id"
                class="w-7 h-7 rounded border border-line/30 text-fg hover:border-brand disabled:opacity-40 disabled:cursor-not-allowed"
                @click="changeStock(p, -1)"
              >−</button>
              <span :class="['text-sm font-semibold w-8 text-center', p.stock_quantity > 0 ? 'text-fg' : 'text-line/70']" aria-live="polite">{{ p.stock_quantity }}</span>
              <button
                type="button"
                :aria-label="`Sumar una pieza a ${p.name}`"
                :disabled="stockSaving === p.id"
                class="w-7 h-7 rounded border border-line/30 text-fg hover:border-brand disabled:opacity-40"
                @click="changeStock(p, 1)"
              >+</button>
            </div>
          </div>
          <dl class="flex flex-wrap gap-x-4 gap-y-2 text-right">
            <div v-for="t in p.pricing.tiers" :key="t.name">
              <dt class="inline-flex items-center gap-1 text-line/70 text-[11px]">
                {{ t.name }} · {{ trimDecimal(t.margin) }}%
                <InfoTooltip :text="`Precio por pieza para ${t.name.toLowerCase()}: costo + ${trimDecimal(t.margin)}% de ganancia, redondeado hacia arriba al peso.`" />
              </dt>
              <dd class="text-fg text-sm font-semibold">{{ formatMXN(t.price) }}</dd>
            </div>
          </dl>
          <div class="flex gap-1 shrink-0">
            <button
              class="px-2 py-1 text-xs rounded bg-brand text-accent-ink hover:bg-brand/90"
              title="Copia los precios listos para pegar en WhatsApp"
              @click="copyForWhatsApp(p)"
            >Copiar precios</button>
            <button
              type="button"
              class="px-2 py-1 text-xs rounded bg-success/15 text-success hover:bg-success/25 disabled:opacity-40 disabled:cursor-not-allowed"
              :disabled="p.stock_quantity === 0"
              :title="p.stock_quantity === 0 ? 'No hay piezas en existencia. Súmale con + al terminar de imprimir.' : 'Registra una venta de piezas ya impresas'"
              @click="openSell(p)"
            >Vender</button>
            <button class="px-2 py-1 text-xs rounded bg-line/10 text-line hover:bg-line/20" @click="openEditModal(p)">Editar</button>
            <button class="px-2 py-1 text-xs rounded bg-red-100 text-red-700 hover:bg-red-200" @click="deletingProduct = p">Eliminar</button>
          </div>
        </div>
        <!-- Paquetes: lo que hace que el cliente se lleve más -->
        <ul v-if="p.pricing.bundles.length > 0" class="mt-2 pt-2 border-t border-line/10 flex flex-wrap items-center gap-2">
          <li class="list-none"><InfoTooltip text="Paquetes con descuento sobre el precio del primer tipo de cliente: el total del paquete, cuánto sale cada pieza y cuánto se ahorra el cliente." /></li>
          <li
            v-for="b in p.pricing.bundles"
            :key="b.pieces"
            class="text-xs rounded-lg bg-ink border border-line/20 px-2.5 py-1.5"
          >
            <span class="text-fg font-semibold">Paquete de {{ b.pieces }}: {{ formatMXN(b.total) }}</span>
            <span class="text-line"> · {{ formatMXN(b.per_piece) }} c/u</span>
            <span class="text-success"> · ahorra {{ formatMXN(b.savings) }}</span>
            <span v-if="b.below_lowest_price" class="block text-warning mt-0.5">Queda abajo de tu precio más bajo</span>
          </li>
        </ul>
      </div>
    </div>

    <AppAlert :message="errorMessage" class="mt-4" />

    <!-- Modal: crear/editar producto -->
    <div
      v-if="showFormModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="product-modal-title"
      @keydown.esc="showFormModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <h2 id="product-modal-title" class="text-lg font-semibold text-fg mb-4">{{ editingProduct ? 'Editar producto' : 'Nuevo producto' }}</h2>

        <!-- Lectura del .gcode.3mf -->
        <div class="mb-4 rounded-xl border border-dashed border-line/30 p-3">
          <label for="sliced-file" class="flex items-center gap-1 text-xs text-line mb-1">
            Llenar desde Bambu Studio (.gcode.3mf)
            <InfoTooltip text="Opcional. Sube el archivo laminado que exportas de Bambu Studio y el sistema llena solo los gramos, el tiempo y las piezas. También puedes escribirlos a mano." />
          </label>
          <!-- Botón propio: el selector nativo sale en inglés ("Choose File") -->
          <input id="sliced-file" type="file" accept=".3mf" class="sr-only peer" @change="handleFile" />
          <label for="sliced-file" class="inline-flex items-center px-3 py-1.5 rounded-lg text-xs font-medium border border-line/20 text-line hover:text-fg cursor-pointer peer-focus-visible:ring-2 peer-focus-visible:ring-brand">
            {{ parsing ? 'Leyendo…' : 'Elegir archivo .gcode.3mf' }}
          </label>
          <p v-if="parsing" class="text-xs text-line/70 mt-2">Leyendo archivo...</p>
          <p v-if="parseError" class="text-danger text-xs mt-2">{{ parseError }}</p>
          <div v-if="plates.length > 0" class="mt-2 space-y-1">
            <p class="flex items-center gap-1 text-xs text-line/70">
              Marca las placas que forman este producto:
              <InfoTooltip text="Cada placa es una impresión del archivo. Las marcadas se suman. Desmarca una si esa placa no es parte de este producto (por ejemplo, una pieza de prueba)." />
            </p>
            <label v-for="pl in plates" :key="pl.plate" class="flex items-center gap-2 text-xs text-line cursor-pointer">
              <input type="checkbox" v-model="selectedPlates" :value="pl.plate" class="rounded border-line/30 bg-surface text-brand" />
              Placa {{ pl.plate }}: {{ pl.pieces }} pieza{{ pl.pieces === 1 ? '' : 's' }} · {{ trimDecimal(pl.grams_total) }} g · {{ formatHours(Number(pl.hours_total)) }}
            </label>
            <p v-if="plateTotals" class="text-xs text-fg mt-1">
              Total de las placas marcadas: {{ plateTotals.grams.toFixed(2) }} g · {{ formatHours(plateTotals.hours) }} ·
              {{ plateTotals.pieces }} pieza{{ plateTotals.pieces === 1 ? '' : 's' }}.

            </p>
          </div>
        </div>

        <div class="space-y-3">
          <AppInput v-model="form.name" label="Nombre" tooltip="Cómo vas a reconocer el producto en el catálogo y al copiar precios para WhatsApp." placeholder="Ej: Esferas navideñas (8 diseños)" />
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label for="product-season" class="flex items-center gap-1 text-xs text-line mb-1">
                Fecha de venta
                <InfoTooltip text="La temporada en que lo vendes (Navidad, Día de las Madres…). Con esto el dashboard te avisa 6 semanas antes para que empieces a producir. 'Todo el año' si no es de temporada." />
              </label>
              <select id="product-season" v-model="form.season" :class="inputCls">
                <option v-for="s in seasons" :key="s.value" :value="s.value">{{ s.label }}</option>
              </select>
            </div>
            <AppInput v-model="form.pieces_per_plate" label="Piezas por placa" tooltip="Cuántas piezas caben juntas en una sola impresión. Es solo un dato para ti: no cambia el precio." type="number" placeholder="1" />
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label for="product-material" class="flex items-center gap-1 text-xs text-line mb-1">
                Material
                <InfoTooltip text="De qué filamento sale el precio por kilo para calcular el costo del material. Si no eliges uno, usa el precio por kg de Configuración." />
              </label>
              <select id="product-material" v-model="form.material" :class="inputCls">
                <option :value="null">Precio por kg de Configuración</option>
                <option v-for="m in materials" :key="m.id" :value="m.id">{{ m.brand ? `${m.brand} ${m.name}` : m.name }} · ${{ trimDecimal(m.price_per_kg) }}/kg</option>
              </select>
            </div>
            <div>
              <label for="product-printer" class="flex items-center gap-1 text-xs text-line mb-1">
                Impresora
                <InfoTooltip text="Con cuál imprimes. De ella salen la luz (sus watts × el tiempo de impresión) y el desgaste de la máquina. Sin impresora, esos dos costos quedan en $0." />
              </label>
              <select id="product-printer" v-model="form.printer" :class="inputCls">
                <option :value="null">Sin impresora (luz y desgaste en $0)</option>
                <option v-for="pr in printers" :key="pr.id" :value="pr.id">{{ pr.name }} · {{ pr.power_watts }} W</option>
              </select>
            </div>
          </div>
          <!-- Totales del archivo completo: así se leen en Bambu Studio -->
          <fieldset class="rounded-xl border border-line/20 p-3">
            <legend class="px-1 text-xs font-medium text-fg">Lo que sale del archivo completo</legend>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <AppInput v-model="totalGrams" label="Gramos totales" tooltip="Todo el filamento que usa el archivo (las placas marcadas), tal como lo dice Bambu Studio." type="number" placeholder="Ej: 645.58" />
              <AppInput v-model="totalPieces" label="Piezas que vendes" tooltip="En cuántas piezas vendes lo que sale del archivo. Si vendes cada pieza por separado, pon cuántas son. Si vendes todo junto como un kit, pon 1: el precio será el del kit completo." type="number" placeholder="Ej: 1 si es un kit" />
            </div>
            <p class="flex items-center gap-1 text-xs text-line mt-3 mb-1">
              Tiempo de impresión total
              <InfoTooltip text="Lo que tarda la impresora en todas las placas marcadas, como lo dice Bambu Studio. Sirve para calcular la luz y el desgaste." />
            </p>
            <div class="grid grid-cols-3 gap-2">
              <div>
                <label for="time-days" class="block text-[11px] text-line/70 mb-0.5">Días</label>
                <input id="time-days" v-model="timeDays" type="number" min="0" placeholder="0" :class="inputCls" />
              </div>
              <div>
                <label for="time-hours" class="block text-[11px] text-line/70 mb-0.5">Horas</label>
                <input id="time-hours" v-model="timeHours" type="number" min="0" placeholder="0" :class="inputCls" />
              </div>
              <div>
                <label for="time-mins" class="block text-[11px] text-line/70 mb-0.5">Min</label>
                <input id="time-mins" v-model="timeMins" type="number" min="0" placeholder="0" :class="inputCls" />
              </div>
            </div>
          </fieldset>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <AppInput v-model="form.labor_minutes_per_piece" label="Tu tiempo por pieza (min)" tooltip="Los minutos que TÚ trabajas en cada pieza que vendes: quitar soportes, lijar, armar, empacar. Se cobra con tu tarifa por hora de Configuración. No es el tiempo de la impresora." type="number" placeholder="0" />
            <AppInput v-model="form.extra_cost_per_piece" label="Extras por pieza (MXN)" tooltip="Lo que gastas en cada pieza fuera de la impresora: hilo, gancho, bolsa, imán, etiqueta." type="number" placeholder="Hilo, gancho, bolsa" />
          </div>

          <!-- Resultado en vivo: qué lleva cada pieza, cuánto cuesta y los tres precios -->
          <section class="rounded-xl bg-ink border border-line/20 p-3 text-xs" aria-live="polite" aria-labelledby="result-title">
            <h3 id="result-title" class="font-medium text-fg mb-2">Resultado</h3>
            <template v-if="perPiece">
              <p class="text-line">
                Cada {{ Number(totalPieces) === 1 ? 'producto' : 'pieza' }} que vendes lleva
                <span class="text-fg font-semibold">{{ formatNumber(perPiece.grams) }} g</span> de filamento y
                <span class="text-fg font-semibold">{{ formatHours(perPiece.hours) }}</span> de impresión.
              </p>
              <p v-if="Number(totalPieces) > 1" class="text-line/70 mt-0.5">
                ({{ formatNumber(Number(totalGrams)) }} g y {{ formatHours(printHours) }} del archivo, repartidos entre {{ totalPieces }} piezas.)
              </p>
              <template v-if="preview">
                <p class="text-line mt-2">
                  Te cuesta producir{{ Number(totalPieces) === 1 ? 'lo' : 'la' }}: <span class="text-fg font-semibold">{{ formatMXN(preview.cost) }}</span>
                  <InfoTooltip class="inline-flex align-middle" text="Material + luz + desgaste de la impresora + % de fallas + tu tiempo + extras. Las tarifas salen de Configuración." />
                </p>
                <div class="grid grid-cols-2 sm:grid-cols-3 gap-2 mt-2">
                  <div v-for="t in preview.tiers" :key="t.name" class="rounded-lg bg-surface border border-line/20 px-2 py-1.5">
                    <p class="text-line/70 text-[11px]">{{ t.name }} · {{ trimDecimal(t.margin) }}%</p>
                    <p class="text-fg text-sm font-semibold">{{ formatMXN(t.price) }}</p>
                  </div>
                </div>
                <p class="text-line/70 mt-2">
                  Precio = costo + el % de ganancia de cada tipo de cliente, redondeado hacia arriba al peso.
                  Los porcentajes se cambian en Configuración.
                </p>
              </template>
              <p v-else-if="previewLoading" class="text-line/70 mt-2">Calculando precios…</p>
            </template>
            <p v-else class="text-line/70">Escribe los gramos totales, el tiempo total y las piezas que vendes para ver el costo y los precios.</p>
          </section>
          <fieldset>
            <legend class="flex items-center gap-1 text-xs text-line mb-1">
              Paquetes (descuento sobre el precio del primer tipo de cliente)
              <InfoTooltip text="Opcional. Ofertas por cantidad: por ejemplo 'paquete de 3 con 10%'. El sistema calcula el total, cuánto sale cada pieza y cuánto se ahorra el cliente, y te avisa si queda abajo de tu precio más bajo." />
            </legend>
            <div v-for="(b, i) in formBundles" :key="i" class="grid grid-cols-[1fr_1fr_auto] gap-2 mb-2 items-end">
              <div>
                <label :for="`bundle-pieces-${i}`" class="flex items-center gap-1 text-[11px] text-line/70 mb-0.5">Piezas
                  <InfoTooltip text="Cuántas piezas trae el paquete (mínimo 2)." />
                </label>
                <input :id="`bundle-pieces-${i}`" v-model="b.pieces" type="number" min="2" placeholder="4" :class="inputCls" />
              </div>
              <div>
                <label :for="`bundle-discount-${i}`" class="flex items-center gap-1 text-[11px] text-line/70 mb-0.5">Descuento (%)
                  <InfoTooltip text="Cuánto le bajas al precio del primer tipo de cliente por llevarse el paquete (0% a 90%)." />
                </label>
                <input :id="`bundle-discount-${i}`" v-model="b.discount_percentage" type="number" min="0" max="90" placeholder="10" :class="inputCls" />
              </div>
              <button
                type="button"
                class="px-2 py-2 text-xs rounded-lg bg-line/10 text-line hover:text-danger"
                :aria-label="`Quitar paquete ${i + 1}`"
                @click="formBundles.splice(i, 1)"
              >✕</button>
            </div>
            <button
              v-if="formBundles.length < 6"
              type="button"
              class="w-full py-2 rounded-lg bg-line/10 text-line text-xs font-medium hover:bg-line/20 transition-colors"
              @click="formBundles.push({ pieces: '', discount_percentage: '' })"
            >+ Agregar paquete</button>
            <p class="text-line/70 text-[11px] mt-1">Ej: juego completo con 15%. El precio de mayoreo sigue aparte para pedidos grandes.</p>
          </fieldset>
          <div>
            <label for="product-notes" class="flex items-center gap-1 text-xs text-line mb-1">
              Notas (opcional)
              <InfoTooltip text="Apuntes solo para ti: perfil de impresión, color, licencia del modelo. El cliente no los ve." />
            </label>
            <textarea id="product-notes" v-model="form.notes" rows="2" :class="inputCls" placeholder="Ej: perfil 0.16, capa variable, PLA seda" />
          </div>
          <label class="flex items-center gap-2 cursor-pointer w-fit">
            <input type="checkbox" v-model="form.is_active" class="rounded border-line/30 bg-surface text-brand" />
            <span class="text-sm text-line">Activo</span>
            <InfoTooltip text="Desmárcalo si dejas de venderlo un tiempo: se queda guardado y marcado como 'Inactivo', sin borrarlo." />
          </label>
        </div>
        <AppAlert :message="formError" class="mt-3" />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showFormModal = false">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="saving" @click="handleSave">{{ editingProduct ? 'Guardar' : 'Crear' }}</AppButton>
        </div>
      </div>
    </div>

    <!-- Últimas ventas de existencia: para revisar y deshacer un error -->
    <section v-if="sales.length" class="mt-6 bg-surface border border-line/20 rounded-xl p-4">
      <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">
        Últimas ventas de existencia
        <InfoTooltip text="Suman a los ingresos y a la ganancia real del dashboard. Deshacer borra la venta y regresa las piezas a la existencia." />
      </h2>
      <ul class="divide-y divide-line/10">
        <li v-for="s in sales" :key="s.id" class="flex flex-wrap items-center gap-x-4 gap-y-1 py-2 text-sm">
          <span class="text-fg">{{ s.quantity }} × {{ s.product_name }}</span>
          <span class="text-line/70 text-xs">{{ new Date(s.sold_at).toLocaleDateString('es-MX', { day: 'numeric', month: 'short' }) }}<span v-if="s.tier_name"> · {{ s.tier_name }}</span></span>
          <span class="ml-auto text-fg font-medium">{{ formatMXN(Number(s.unit_price) * s.quantity) }}</span>
          <span class="text-xs text-success w-36 text-right">ganancia {{ formatMXN((Number(s.unit_price) - Number(s.unit_cost)) * s.quantity) }}</span>
          <button type="button" class="px-2 py-1 text-xs rounded bg-line/10 text-line hover:bg-line/20" :disabled="undoingSale === s.id" @click="undoSale(s)">Deshacer</button>
        </li>
      </ul>
    </section>

    <!-- Modal: vender de la existencia -->
    <div
      v-if="sellingProduct"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="sell-product-title"
      @keydown.esc="sellingProduct = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="sell-product-title" class="text-lg font-semibold text-fg mb-1">Vender {{ sellingProduct.name }}</h2>
        <p class="text-xs text-line/70 mb-4">Hay {{ sellingProduct.stock_quantity }} en existencia · costo real {{ formatMXN(sellingProduct.pricing.cost) }} por pieza</p>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label for="sell-quantity" class="block text-xs text-line mb-1">Piezas</label>
            <input id="sell-quantity" v-model.number="sellForm.quantity" @input="sellError = ''" type="number" min="1" :max="sellingProduct.stock_quantity" :class="inputCls" />
          </div>
          <div>
            <label for="sell-tier" class="block text-xs text-line mb-1">Tipo de cliente</label>
            <select id="sell-tier" v-model="sellForm.tier_name" :class="inputCls" @change="applyTierPrice">
              <option v-for="t in sellingProduct.pricing.tiers" :key="t.name" :value="t.name">{{ t.name }} · {{ formatMXN(t.price) }}</option>
              <option value="">Otro precio</option>
            </select>
          </div>
          <div class="sm:col-span-2">
            <label for="sell-price" class="flex items-center gap-1 text-xs text-line mb-1">
              Precio por pieza
              <InfoTooltip text="Lo que te pagaron por cada pieza. Se llena con el precio del tipo de cliente; cámbialo si diste otro precio." />
            </label>
            <input id="sell-price" v-model="sellForm.unit_price" type="number" min="0" step="0.01" :class="inputCls" />
          </div>
        </div>
        <p class="text-sm text-fg mt-3">Total: {{ formatMXN(sellTotal) }}</p>
        <p :class="['text-xs', sellProfit >= 0 ? 'text-success' : 'text-danger']">
          Ganancia: {{ formatMXN(sellProfit) }}<span v-if="sellProfit < 0"> · abajo del costo</span>
        </p>
        <p v-if="sellError" class="text-danger text-xs mt-2">{{ sellError }}</p>
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="sellingProduct = null">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="selling" @click="handleSell">Registrar venta</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: confirmar eliminar -->
    <div
      v-if="deletingProduct"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-product-title"
      @keydown.esc="deletingProduct = null"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="delete-product-title" class="text-lg font-semibold text-fg mb-2">Eliminar producto</h2>
        <p class="text-sm text-line mb-4">
          ¿Eliminar <strong class="text-fg">{{ deletingProduct.name }}</strong> del catálogo? No se puede deshacer.
          Si solo no lo vas a vender esta temporada, desmarca "Activo" en vez de eliminarlo.
        </p>
        <p v-if="deleteError" class="text-danger text-xs mb-3">{{ deleteError }}</p>
        <div class="flex gap-2">
          <AppButton variant="ghost" class="flex-1" @click="deletingProduct = null">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="deleting" @click="handleDelete">Eliminar</AppButton>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import { IconCalendar } from '@/components/ui/icons'
import api from '@/services/api'
import { listMaterials, listPrinters } from '../services/adminService'
import { formatMXN, trimDecimal } from '@/utils/formatters'
import { extractErrorMessage } from '@/utils/errors'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { useToast } from '@/composables/useToast'
import type { Material, Printer } from '@/types'

const toast = useToast()

interface TierPrice { name: string; margin: string; price: string }
interface BundlePrice {
  pieces: number
  discount_percentage: string
  total: string
  per_piece: string
  savings: string
  below_lowest_price: boolean
}
interface Product {
  id: string
  name: string
  season: string
  season_label: string
  material: string | null
  material_name: string | null
  printer: string | null
  printer_name: string | null
  grams_per_piece: string
  print_hours_per_piece: string
  total_grams: string | null
  total_print_hours: string | null
  total_pieces: number | null
  pieces_per_plate: number
  labor_minutes_per_piece: string
  extra_cost_per_piece: string
  bundles: { pieces: number; discount_percentage: string }[]
  stock_quantity: number
  notes: string
  is_active: boolean
  pricing: { cost: string; tiers: TierPrice[]; bundles: BundlePrice[] }
}
interface UpcomingSeason {
  season: string
  label: string
  date: string
  days_left: number
  start_production_on: string
  should_be_producing: boolean
  product_count: number
}
interface Plate {
  plate: number
  pieces: number
  grams_total: string
  hours_total: string
}

const inputCls =
  'w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg placeholder-line/50 focus:outline-none focus:ring-1 focus:ring-brand'

const seasons = [
  { value: 'ALL_YEAR', label: 'Todo el año' },
  { value: 'THREE_KINGS', label: 'Día de Reyes' },
  { value: 'VALENTINES', label: 'San Valentín' },
  { value: 'CHILDRENS_DAY', label: 'Día del Niño' },
  { value: 'MOTHERS_DAY', label: 'Día de las Madres' },
  { value: 'FATHERS_DAY', label: 'Día del Padre' },
  { value: 'INDEPENDENCE', label: 'Fiestas patrias' },
  { value: 'DAY_OF_THE_DEAD', label: 'Halloween y Día de Muertos' },
  { value: 'CHRISTMAS', label: 'Navidad' },
]

const products = ref<Product[]>([])
const upcoming = ref<UpcomingSeason[]>([])
const leadDays = ref(42)
const materials = ref<Material[]>([])
const printers = ref<Printer[]>([])
const loading = ref(true)
const errorMessage = ref('')
const seasonFilter = ref('')

function formatShortDate(iso: string): string {
  // La fecha llega como YYYY-MM-DD; se arma local para que no se corra un día por zona horaria.
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('es-MX', { day: 'numeric', month: 'short' })
}

// Mensaje para WhatsApp con el tono de la marca: breve, sin adornos, el ahorro a la vista.
async function copyForWhatsApp(p: Product) {
  const money = (v: string) => formatMXN(v).replace(/\.00$/, '')
  const lines = [p.name, `1 pieza: ${money(p.pricing.tiers[0]?.price ?? '0')}`]
  for (const b of p.pricing.bundles) {
    lines.push(`Paquete de ${b.pieces}: ${money(b.total)} (${money(b.per_piece)} c/u, ahorras ${money(b.savings)})`)
  }
  try {
    await navigator.clipboard.writeText(lines.join('\n'))
    toast.show('Precios copiados. Pégalos en WhatsApp.', 'success')
  } catch {
    toast.show('No se pudo copiar. Selecciona los precios a mano.', 'error')
  }
}

function formatHours(hours: number): string {
  const totalMin = Math.round(hours * 60)
  const h = Math.floor(totalMin / 60)
  const m = totalMin % 60
  return h > 0 ? `${h} h ${m} min` : `${m} min`
}

async function loadProducts() {
  loading.value = true
  errorMessage.value = ''
  try {
    const [productsRes, upcomingRes] = await Promise.all([
      api.get('/admin/catalog/products/', { params: seasonFilter.value ? { season: seasonFilter.value } : {} }),
      api.get('/admin/catalog/upcoming/'),
    ])
    products.value = productsRes.data.data.results
    upcoming.value = upcomingRes.data.data.results
    leadDays.value = upcomingRes.data.data.lead_days
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al cargar el catálogo')
  } finally {
    loading.value = false
  }
}

// --- Formulario ---
const showFormModal = ref(false)
const editingProduct = ref<Product | null>(null)
const saving = ref(false)
const formError = ref('')
const emptyForm = () => ({
  name: '',
  season: 'ALL_YEAR',
  material: null as string | null,
  printer: null as string | null,
  grams_per_piece: '',
  pieces_per_plate: '1',
  labor_minutes_per_piece: '',
  extra_cost_per_piece: '',
  notes: '',
  is_active: true,
})
const form = ref(emptyForm())
const formBundles = ref<{ pieces: string; discount_percentage: string }[]>([])
// Totales del archivo; al guardar se dividen entre las piezas (el modelo guarda por pieza).
const totalGrams = ref('')
const totalPieces = ref('')
const timeDays = ref('')
const timeHours = ref('')
const timeMins = ref('')
const printHours = computed(
  () => (Number(timeDays.value) || 0) * 24 + (Number(timeHours.value) || 0) + (Number(timeMins.value) || 0) / 60
)

const perPiece = computed(() => {
  const pieces = Number(totalPieces.value)
  const grams = Number(totalGrams.value)
  if (!(pieces >= 1) || !(grams > 0) || !(printHours.value > 0)) return null
  return { grams: grams / pieces, hours: printHours.value / pieces }
})

// Vista previa de costo y precios mientras se llena el formulario (no guarda nada).
const preview = ref<{ cost: string; tiers: TierPrice[] } | null>(null)
const previewLoading = ref(false)
let previewTimer: ReturnType<typeof setTimeout> | undefined
let previewSeq = 0
watch(
  () => JSON.stringify([showFormModal.value, perPiece.value, form.value.material, form.value.printer, form.value.labor_minutes_per_piece, form.value.extra_cost_per_piece]),
  () => {
    clearTimeout(previewTimer)
    preview.value = null
    if (!perPiece.value || !showFormModal.value) return
    previewLoading.value = true
    previewTimer = setTimeout(async () => {
      const seq = ++previewSeq
      try {
        const { data } = await api.post('/admin/catalog/products/preview/', {
          name: form.value.name.trim() || 'Vista previa',
          material: form.value.material,
          printer: form.value.printer,
          grams_per_piece: perPiece.value!.grams.toFixed(2),
          print_hours_per_piece: perPiece.value!.hours.toFixed(3),
          labor_minutes_per_piece: form.value.labor_minutes_per_piece || '0',
          extra_cost_per_piece: form.value.extra_cost_per_piece || '0',
        })
        if (seq === previewSeq) preview.value = data.data
      } catch {
        if (seq === previewSeq) preview.value = null
      } finally {
        if (seq === previewSeq) previewLoading.value = false
      }
    }, 400)
  },
)

function formatNumber(value: number): string {
  return String(Math.round(value * 100) / 100)
}

function setPrintTime(hours: number) {
  const totalMin = Math.round(hours * 60)
  const days = Math.floor(totalMin / 1440)
  timeDays.value = days ? String(days) : ''
  timeHours.value = String(Math.floor((totalMin % 1440) / 60))
  timeMins.value = String(totalMin % 60)
}

const plates = ref<Plate[]>([])
const selectedPlates = ref<number[]>([])
const parsing = ref(false)
const parseError = ref('')

async function handleFile(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  parsing.value = true
  parseError.value = ''
  plates.value = []
  selectedPlates.value = []
  try {
    const body = new FormData()
    body.append('file', file)
    const { data } = await api.post('/admin/calculator/parse-3mf/', body, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    plates.value = data.data.plates
    if (!form.value.name.trim()) form.value.name = file.name.replace(/\.gcode\.3mf$|\.3mf$/i, '')
    // Todas las placas marcadas de inicio: el producto suele ser el archivo completo.
    // El watch de abajo recalcula (también al desmarcar alguna).
    selectedPlates.value = plates.value.map((pl) => pl.plate)
  } catch (err: any) {
    parseError.value = extractErrorMessage(err, 'No se pudo leer el archivo')
  } finally {
    parsing.value = false
  }
}

// Suma de las placas marcadas (gramos, horas y piezas del archivo).
const plateTotals = computed(() => {
  const chosen = plates.value.filter((pl) => selectedPlates.value.includes(pl.plate))
  const pieces = chosen.reduce((s, pl) => s + pl.pieces, 0)
  if (pieces === 0) return null
  return {
    grams: chosen.reduce((s, pl) => s + Number(pl.grams_total), 0),
    hours: chosen.reduce((s, pl) => s + Number(pl.hours_total), 0),
    pieces,
    maxPerPlate: Math.max(...chosen.map((pl) => pl.pieces)),
  }
})

// Los precios del catálogo son por pieza: el total de las placas marcadas entre sus piezas.
// Se recalcula cuando la selección ya cambió (antes leía la selección anterior).
watch(plateTotals, (totals) => {
  if (!totals) return
  totalGrams.value = formatNumber(totals.grams)
  totalPieces.value = String(totals.pieces)
  form.value.pieces_per_plate = String(totals.maxPerPlate)
  setPrintTime(totals.hours)
})

function resetFileState() {
  plates.value = []
  selectedPlates.value = []
  parseError.value = ''
  formError.value = ''
}

function openCreateModal() {
  editingProduct.value = null
  form.value = { ...emptyForm(), season: seasonFilter.value || 'ALL_YEAR' }
  formBundles.value = []
  timeDays.value = timeHours.value = timeMins.value = ''
  totalGrams.value = totalPieces.value = ''
  resetFileState()
  showFormModal.value = true
}

function openEditModal(p: Product) {
  editingProduct.value = p
  form.value = {
    name: p.name,
    season: p.season,
    material: p.material,
    printer: p.printer,
    grams_per_piece: trimDecimal(p.grams_per_piece),
    pieces_per_plate: String(p.pieces_per_plate),
    labor_minutes_per_piece: trimDecimal(p.labor_minutes_per_piece),
    extra_cost_per_piece: trimDecimal(p.extra_cost_per_piece),
    notes: p.notes,
    is_active: p.is_active,
  }
  formBundles.value = p.bundles.map((b) => ({ pieces: String(b.pieces), discount_percentage: trimDecimal(b.discount_percentage) }))
  // Totales tal como se guardaron; productos anteriores sin totales se muestran como una placa.
  if (p.total_pieces && p.total_grams && p.total_print_hours) {
    totalPieces.value = String(p.total_pieces)
    totalGrams.value = trimDecimal(p.total_grams)
    setPrintTime(Number(p.total_print_hours))
  } else {
    totalPieces.value = String(p.pieces_per_plate)
    totalGrams.value = formatNumber(Number(p.grams_per_piece) * p.pieces_per_plate)
    setPrintTime(Number(p.print_hours_per_piece) * p.pieces_per_plate)
  }
  resetFileState()
  showFormModal.value = true
}

const stockSaving = ref<string | null>(null)

async function changeStock(p: Product, delta: number) {
  if (stockSaving.value) return
  const next = p.stock_quantity + delta
  if (next < 0) return
  stockSaving.value = p.id
  try {
    await api.put(`/admin/catalog/products/${p.id}/`, { stock_quantity: next })
    p.stock_quantity = next
  } catch (e) {
    toast.show(extractErrorMessage(e, 'No se pudo actualizar la existencia.'), 'error')
  } finally {
    stockSaving.value = null
  }
}

async function handleSave() {
  if (saving.value) return
  formError.value = ''
  if (!form.value.name.trim()) { formError.value = 'Escribe el nombre del producto.'; return }
  if (!(Number(totalGrams.value) > 0)) { formError.value = 'Los gramos totales deben ser mayores a 0.'; return }
  if (!Number.isInteger(Number(totalPieces.value)) || Number(totalPieces.value) < 1) {
    formError.value = 'Piezas en total debe ser un número entero, al menos 1.'
    return
  }
  if ([timeDays, timeHours, timeMins].some((t) => Number(t.value) < 0) || printHours.value <= 0) {
    formError.value = 'El tiempo de impresión debe ser mayor a 0 y sin números negativos.'
    return
  }
  if (!(Number(form.value.pieces_per_plate) >= 1)) { formError.value = 'Piezas por placa debe ser al menos 1.'; return }
  if (Number(form.value.labor_minutes_per_piece) < 0 || Number(form.value.extra_cost_per_piece) < 0) {
    formError.value = 'Tu tiempo y los extras no pueden ser negativos.'
    return
  }
  const bundles = formBundles.value
    .filter((b) => b.pieces !== '' || b.discount_percentage !== '')
    .map((b) => ({ pieces: Number(b.pieces), discount_percentage: b.discount_percentage || '0' }))
  if (bundles.some((b) => !Number.isInteger(b.pieces) || b.pieces < 2)) {
    formError.value = 'Cada paquete debe tener al menos 2 piezas.'
    return
  }
  if (bundles.some((b) => Number(b.discount_percentage) < 0 || Number(b.discount_percentage) > 90)) {
    formError.value = 'El descuento de un paquete va de 0% a 90%.'
    return
  }
  if (new Set(bundles.map((b) => b.pieces)).size !== bundles.length) {
    formError.value = 'Hay dos paquetes con la misma cantidad de piezas.'
    return
  }

  const payload = {
    bundles,
    ...form.value,
    name: form.value.name.trim(),
    grams_per_piece: (Number(totalGrams.value) / Number(totalPieces.value)).toFixed(2),
    print_hours_per_piece: (printHours.value / Number(totalPieces.value)).toFixed(3),
    total_grams: Number(totalGrams.value).toFixed(2),
    total_print_hours: printHours.value.toFixed(3),
    total_pieces: Number(totalPieces.value),
    pieces_per_plate: Number(form.value.pieces_per_plate),
    labor_minutes_per_piece: form.value.labor_minutes_per_piece || '0',
    extra_cost_per_piece: form.value.extra_cost_per_piece || '0',
  }
  saving.value = true
  try {
    if (editingProduct.value) {
      await api.put(`/admin/catalog/products/${editingProduct.value.id}/`, payload)
    } else {
      await api.post('/admin/catalog/products/', payload)
    }
    showFormModal.value = false
    await loadProducts()
  } catch (err: any) {
    formError.value = extractErrorMessage(err, 'Error al guardar el producto')
  } finally {
    saving.value = false
  }
}

// --- Eliminar ---
// --- Ventas de existencia ---
interface StockSale { id: string; product: string | null; product_name: string; quantity: number; unit_price: string; unit_cost: string; tier_name: string; sold_at: string }
const sales = ref<StockSale[]>([])
const sellingProduct = ref<Product | null>(null)
const sellForm = ref({ quantity: 1, tier_name: '', unit_price: '' })
const selling = ref(false)
const sellError = ref('')
const undoingSale = ref<string | null>(null)
const sellTotal = computed(() => (Number(sellForm.value.quantity) || 0) * (Number(sellForm.value.unit_price) || 0))
const sellProfit = computed(() =>
  sellingProduct.value ? sellTotal.value - (Number(sellForm.value.quantity) || 0) * Number(sellingProduct.value.pricing.cost) : 0,
)

async function loadSales() {
  try {
    sales.value = (await api.get('/admin/catalog/sales/')).data.data
  } catch {
    sales.value = [] // ponytail: la lista es secundaria; si falla, el catálogo sigue usable
  }
}

function openSell(p: Product) {
  const first = p.pricing.tiers[0]
  sellForm.value = { quantity: 1, tier_name: first?.name ?? '', unit_price: first ? trimDecimal(first.price) : '' }
  sellError.value = ''
  sellingProduct.value = p
}

function applyTierPrice() {
  const tier = sellingProduct.value?.pricing.tiers.find((t) => t.name === sellForm.value.tier_name)
  if (tier) sellForm.value.unit_price = trimDecimal(tier.price)
}

async function handleSell() {
  const p = sellingProduct.value
  if (!p || selling.value) return
  const quantity = Number(sellForm.value.quantity)
  if (!Number.isInteger(quantity) || quantity < 1) { sellError.value = 'Escribe cuántas piezas vendiste (al menos 1).'; return }
  if (quantity > p.stock_quantity) { sellError.value = `Solo hay ${p.stock_quantity} en existencia.`; return }
  if (sellForm.value.unit_price === '' || Number(sellForm.value.unit_price) < 0) { sellError.value = 'Escribe el precio por pieza.'; return }
  selling.value = true
  sellError.value = ''
  try {
    await api.post(`/admin/catalog/products/${p.id}/sell/`, {
      quantity,
      unit_price: Number(sellForm.value.unit_price).toFixed(2),
      tier_name: sellForm.value.tier_name,
    })
    p.stock_quantity -= quantity
    sellingProduct.value = null
    toast.show(`Venta registrada: ${quantity} × ${p.name}.`, 'success')
    await loadSales()
  } catch (err) {
    sellError.value = extractErrorMessage(err, 'No se pudo registrar la venta.')
  } finally {
    selling.value = false
  }
}

async function undoSale(s: StockSale) {
  if (undoingSale.value) return
  undoingSale.value = s.id
  try {
    await api.delete(`/admin/catalog/sales/${s.id}/`)
    const product = products.value.find((p) => p.id === s.product)
    if (product) product.stock_quantity += s.quantity
    toast.show('Venta deshecha: las piezas regresaron a la existencia.', 'success')
    await loadSales()
  } catch (err) {
    toast.show(extractErrorMessage(err, 'No se pudo deshacer la venta.'), 'error')
  } finally {
    undoingSale.value = null
  }
}

const deletingProduct = ref<Product | null>(null)
const deleting = ref(false)
const deleteError = ref('')

async function handleDelete() {
  if (!deletingProduct.value || deleting.value) return
  deleting.value = true
  deleteError.value = ''
  try {
    await api.delete(`/admin/catalog/products/${deletingProduct.value.id}/`)
    deletingProduct.value = null
    await loadProducts()
  } catch (err: any) {
    deleteError.value = extractErrorMessage(err, 'Error al eliminar')
  } finally {
    deleting.value = false
  }
}

watch(seasonFilter, () => loadProducts())
onMounted(async () => {
  await Promise.all([loadProducts(), loadSales()])
  try {
    const [materialsRes, printersRes] = await Promise.all([listMaterials({ active_only: true }), listPrinters(true)])
    materials.value = materialsRes.results
    printers.value = printersRes
  } catch {
    // Sin catálogos el formulario sigue funcionando: material e impresora son opcionales.
  }
})
</script>
