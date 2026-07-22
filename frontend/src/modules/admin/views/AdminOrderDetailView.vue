<template>
  <div class="p-6 max-w-3xl">
    <RouterLink to="/admin/orders" class="text-sm text-line hover:text-white flex items-center gap-1 mb-4 w-fit">
      ← Pedidos
    </RouterLink>

    <div v-if="loading" class="space-y-4">
      <div v-for="i in 4" :key="i" class="h-28 bg-surface rounded-xl animate-pulse" />
    </div>

    <div v-else-if="!order" class="text-center py-16">
      <IconSearch class="w-10 h-10 mx-auto mb-3 text-line/40" />
      <p class="text-line font-medium">Pedido no encontrado</p>
      <p class="text-line/70 text-sm mt-1">Es posible que haya sido eliminado o el enlace sea incorrecto.</p>
      <RouterLink to="/admin/orders" class="inline-block mt-4">
        <AppButton variant="secondary" size="sm">← Volver a pedidos</AppButton>
      </RouterLink>
    </div>

    <template v-else-if="order">
      <div class="flex items-start justify-between gap-4 mb-6">
        <div>
          <h1 class="text-xl font-semibold text-white">{{ order.title }}</h1>
          <p class="text-line text-sm mt-0.5">{{ formatDateTime(order.created_at) }}</p>
        </div>
        <div class="flex flex-col items-end gap-1.5">
          <StatusBadge :status="order.status" />
          <StatusBadge
            v-if="PAYMENT_STATUS_LABELS[order.payment_status] !== ORDER_STATUS_LABELS[order.status]"
            :status="order.payment_status"
            type="payment"
          />
        </div>
      </div>

      <!-- Detalles básicos -->
      <AppCard class="mb-4">
        <h3 class="text-sm font-medium text-line mb-3">Detalles del pedido</h3>
        <dl class="grid grid-cols-2 gap-x-8 gap-y-2 text-sm">
          <div>
            <dt class="text-line/70">Tipo</dt>
            <dd class="text-white mt-0.5">{{ REQUEST_TYPE_LABELS[order.request_type] }}</dd>
          </div>
          <div>
            <dt class="text-line/70">Prioridad</dt>
            <dd class="text-white mt-0.5">{{ PRIORITY_LABELS[order.priority] ?? order.priority }}</dd>
          </div>
          <div>
            <dt class="text-line/70">Entrega</dt>
            <dd class="text-white mt-0.5">{{ DELIVERY_METHOD_LABELS[order.delivery_method] }}</dd>
          </div>
          <div>
            <dt class="text-line/70">Cantidad</dt>
            <dd class="text-white mt-0.5">{{ order.quantity }}</dd>
          </div>
          <div v-if="order.color">
            <dt class="text-line/70">Color</dt>
            <dd class="text-white mt-0.5">{{ order.color }}</dd>
          </div>
        </dl>
      </AppCard>

      <!-- Enlace de modelo web (WEB_MODEL) -->
      <AppCard v-if="order.request_type === 'WEB_MODEL'" class="mb-4 border-brand/30">
        <h3 class="text-sm font-medium text-line mb-3">Modelos del cliente</h3>
        <div v-if="webModelFiles.length > 0" class="space-y-2">
          <div v-for="file in webModelFiles" :key="file.id" class="flex items-start gap-2">
            <IconLink class="w-4 h-4 text-brand shrink-0 mt-0.5" />
            <div class="min-w-0 flex-1">
              <a
                :href="file.file_url"
                target="_blank"
                rel="noopener noreferrer"
                class="text-brand hover:underline text-sm break-all"
              >
                {{ file.original_filename || file.file_url }}
              </a>
              <p v-if="file.original_filename" class="text-xs text-line/70 break-all mt-0.5">{{ file.file_url }}</p>
            </div>
          </div>
        </div>
        <p v-else class="text-xs text-line/70">El cliente aún no ha adjuntado un enlace.</p>
        <p class="mt-2 text-xs text-yellow-400/70">El costo de la licencia, si el modelo es de pago, corre por cuenta del cliente.</p>
      </AppCard>

      <!-- Archivos adjuntos (non-WEB_MODEL) -->
      <AppCard v-else-if="files.length > 0" class="mb-4">
        <h3 class="text-sm font-medium text-line mb-3">Archivos adjuntos</h3>
        <ul class="space-y-1.5">
          <li v-for="file in files" :key="file.id" class="flex items-center gap-2 text-sm">
            <IconPaperclip class="w-4 h-4 text-line/70 shrink-0" />
            <a :href="file.file_url" target="_blank" rel="noopener noreferrer" class="text-brand hover:underline truncate min-w-0 flex-1">
              {{ file.original_filename }}
            </a>
            <span class="text-xs text-line/70 shrink-0 uppercase">{{ file.file_type }}</span>
          </li>
        </ul>
        <StlViewer v-if="stlFileUrl" :url="stlFileUrl" height="280px" class="mt-3" />
      </AppCard>

      <!-- Cambiar estado -->
      <AppCard class="mb-4">
        <h3 class="text-sm font-medium text-line mb-3">Cambiar estado</h3>
        <div v-if="availableTransitions.length > 0 || blockedDelivered" class="space-y-3">
          <div class="flex flex-wrap gap-2">
            <button
              v-for="s in availableTransitions"
              :key="s.value"
              :class="[
                'px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors',
                selectedStatus === s.value
                  ? 'border-brand bg-brand/10 text-brand'
                  : 'border-line/20 text-line hover:border-line/30 hover:text-white',
              ]"
              @click="selectedStatus = s.value"
            >
              {{ s.label }}
            </button>
            <!-- DELIVERED bloqueado: se muestra pero deshabilitado con explicación -->
            <div v-if="blockedDelivered" class="relative group">
              <button
                disabled
                class="px-3 py-1.5 rounded-lg text-xs font-medium border border-line/20 text-line/70 cursor-not-allowed"
              >
                Entregado
              </button>
              <div class="absolute bottom-full left-0 mb-1 w-52 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 hidden group-hover:block z-10">
                Requiere pago completo. Mueve a "Pagado completo" primero.
              </div>
            </div>
          </div>
          <AppInput v-model="statusNotes" placeholder="Notas para el cliente (opcional)" />
          <div class="relative group/status inline-block">
            <AppButton size="sm" :loading="updatingStatus" :disabled="!selectedStatus" @click="handleStatusChange">
              Actualizar estado
            </AppButton>
            <div v-if="!selectedStatus" class="absolute bottom-full left-0 mb-1 w-52 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 hidden group-hover/status:block z-10">
              Selecciona un estado arriba para continuar.
            </div>
          </div>
        </div>
        <p v-else class="text-line/70 text-sm">No hay transiciones disponibles desde el estado actual.</p>
      </AppCard>

      <!-- Crear cotización -->
      <AppCard v-if="canCreateQuote" class="mb-4">
        <h3 class="text-sm font-medium text-line mb-3">Crear cotización</h3>
        <p class="text-xs text-line/70 mb-3">Ingresa los datos del archivo en Bambu Studio:</p>
        <div class="grid grid-cols-2 gap-3">
          <AppInput
            v-model="quoteForm.weight_grams"
            label="Peso (gramos)"
            tooltip="¿Por qué? El peso real que reporta Bambu Studio determina cuánto material (filamento/resina) se consume — nunca lo estimes a ojo."
            type="number"
            placeholder="250"
            :error="quoteErrors.weight_grams"
          />
          <div>
            <label class="flex items-center gap-1 text-sm font-medium text-line mb-1.5">
              Tiempo de impresión
              <InfoTooltip text="¿Por qué? Este tiempo alimenta el costo de Energía (lo que consume la impresora). El tiempo humano (mano de obra) se captura aparte, más abajo." />
            </label>
            <div class="grid grid-cols-3 gap-1.5">
              <AppInput v-model="quoteForm.print_time_days" type="number" placeholder="0" />
              <AppInput v-model="quoteForm.print_time_hrs" type="number" placeholder="0" />
              <AppInput v-model="quoteForm.print_time_mins" type="number" placeholder="0" />
            </div>
            <div class="grid grid-cols-3 gap-1.5 text-[10px] text-line/60 text-center mt-0.5">
              <span>días</span><span>horas</span><span>min</span>
            </div>
            <p v-if="quoteErrors.print_time_hours" class="mt-1 text-xs text-red-400">{{ quoteErrors.print_time_hours }}</p>
          </div>
          <AppInput
            v-model="quoteForm.shipping_cost"
            label="Costo de envío (MXN)"
            tooltip="¿Por qué? Lo que te cobra la paquetería. Se suma tal cual al total final, sin margen adicional sobre este monto."
            type="number"
            placeholder="0"
            :error="quoteErrors.shipping_cost"
          />
          <div>
            <label class="flex items-center gap-1 text-xs text-line mb-1">
              Impresora (opcional)
              <InfoTooltip text="¿Por qué? Cada impresora consume watts distintos. Sin impresora seleccionada, el costo de Energía es $0." />
            </label>
            <select
              v-model="quoteForm.printer_id"
              class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-1 focus:ring-brand"
            >
              <option value="">Sin impresora (energía = $0)</option>
              <option v-for="p in printers" :key="p.id" :value="p.id">
                {{ p.brand ? `${p.brand} ${p.name}` : p.name }} ({{ p.power_watts }}W)
              </option>
            </select>
          </div>
          <AppInput
            v-model="quoteForm.profit_margin_percentage"
            label="Margen de ganancia (%)"
            tooltip="¿Por qué? Se precarga con tu % configurado en Configuración → Ganancia, pero puedes ajustarlo solo para esta cotización (de 0% a 500% o más) sin cambiar tu default global."
            type="number"
            placeholder="30"
            :error="quoteErrors.profit_margin_percentage"
          />
        </div>

        <label class="flex items-center gap-2 mt-3 cursor-pointer">
          <input type="checkbox" v-model="quoteForm.include_post_processing" class="rounded border-line/30 bg-surface text-brand focus:ring-brand focus:ring-offset-0" />
          <span class="text-sm text-line">Incluir post-procesado</span>
          <span class="text-xs text-line/70">(lijado, soportes, acabado)</span>
          <InfoTooltip text="¿Por qué? Este costo es por los MATERIALES de acabado (lija, pintura, resina extra) — el TIEMPO de aplicarlos se cobra aparte, en Mano de obra." />
        </label>

        <!-- Mano de obra manual -->
        <div class="mt-4 p-3 bg-cream/60 rounded-lg border border-line/20">
          <div class="flex items-center justify-between mb-3">
            <div class="flex items-center gap-1.5">
              <span class="text-sm font-medium text-line">Mano de obra</span>
              <InfoTooltip text="¿Por qué? Tu tiempo es valioso. Cada minuto que dedicas a preparar, limpiar y empacar debe pagarse." />
            </div>
            <span class="text-sm font-semibold text-green-400">{{ formatMXN(String(laborTotalCost)) }}</span>
          </div>
          <p v-if="quoteErrors.labor" class="text-xs text-red-400 mb-2">{{ quoteErrors.labor }}</p>

          <div class="grid grid-cols-2 gap-3 mb-3">
            <AppInput v-model="quoteForm.labor_hourly_rate" label="Tarifa por hora (MXN)" type="number" placeholder="40" :error="quoteErrors.labor_hourly_rate" />
            <div>
              <label class="block text-xs text-line mb-1">Unidad</label>
              <div class="flex rounded-lg border border-line/20 overflow-hidden text-xs">
                <button
                  type="button"
                  :class="quoteForm.labor_unit === 'min' ? 'bg-brand text-accent-ink' : 'bg-surface text-line'"
                  class="flex-1 py-2"
                  @click="quoteForm.labor_unit = 'min'"
                >Min</button>
                <button
                  type="button"
                  :class="quoteForm.labor_unit === 'hrs' ? 'bg-brand text-accent-ink' : 'bg-surface text-line'"
                  class="flex-1 py-2"
                  @click="quoteForm.labor_unit = 'hrs'"
                >Hrs</button>
              </div>
            </div>
          </div>

          <div v-if="laborTaskTypes.length > 0" class="grid grid-cols-3 gap-3 mb-2">
            <AppInput
              v-for="t in laborTaskTypes"
              :key="t.id"
              v-model="quoteForm.labor_minutes[t.id]"
              :label="`${t.name} (${quoteForm.labor_unit})`"
              type="number"
              placeholder="0"
            />
          </div>
          <p v-else class="text-xs text-line/70 mb-2">
            No hay categorías configuradas. Agrégalas en Mano de obra (menú Catálogo).
          </p>

          <p class="text-xs text-line/70 mb-3">
            Mi tiempo: {{ laborOwnMinutes }} minutos | {{ formatMXN(String(laborOwnCost)) }}
          </p>

          <div class="border border-dashed border-green-800/60 rounded-lg p-3 mb-2">
            <p class="text-xs text-green-400 mb-2 inline-flex items-center gap-1"><IconUsers class="w-3.5 h-3.5" /> Agregar trabajador extra</p>
            <div v-for="(w, i) in quoteForm.extra_workers" :key="i" class="grid grid-cols-4 gap-2 mb-2 items-end">
              <AppInput v-model="w.name" label="" placeholder="Nombre" class="col-span-2" />
              <AppInput v-model="w.hourly_rate" label="" type="number" placeholder="$/hr" />
              <div class="flex gap-1">
                <AppInput v-model="w.minutes" label="" type="number" :placeholder="quoteForm.labor_unit" />
                <button type="button" class="text-red-400 hover:text-red-300 text-xs px-1" aria-label="Quitar trabajador" @click="removeExtraWorker(i)"><IconXMark class="w-3.5 h-3.5" /></button>
              </div>
            </div>
            <AppButton size="sm" variant="secondary" class="w-full" @click="addExtraWorker">+ Agregar trabajador</AppButton>
          </div>

          <div class="flex justify-between text-sm font-medium pt-2 border-t border-line/20">
            <span class="text-line">Total: {{ laborTotalMinutesDisplay }}</span>
            <span class="text-white">{{ formatMXN(String(laborTotalCost)) }}</span>
          </div>
        </div>

        <!-- Desglose detallado del cálculo -->
        <div v-if="quotePreview" class="mt-4 p-3 bg-cream/60 rounded-lg text-sm space-y-1.5 border border-line/20">
          <p class="text-xs font-medium text-line mb-2">Desglose de costos:</p>
          <div class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Material
              <InfoTooltip text="¿Por qué? El filamento o resina que se consume, según el peso de la pieza y tu costo por kg configurado." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.material_cost) }}</span>
          </div>
          <div class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Energía
              <InfoTooltip text="¿Por qué? Lo que consume tu impresora de luz mientras trabaja: watts de la impresora × horas de impresión × tarifa CFE." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.energy_cost) }}</span>
          </div>
          <div class="flex justify-between text-line">
            <span>Mano de obra</span><span class="text-line">{{ formatMXN(quotePreview.labor_cost) }}</span>
          </div>
          <div v-if="Number(quotePreview.post_processing_cost) > 0" class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Post-procesado
              <InfoTooltip text="¿Por qué? Materiales de acabado (lija, pintura) — no el tiempo de aplicarlos, eso ya está incluido en Mano de obra." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.post_processing_cost) }}</span>
          </div>
          <div v-if="Number(quotePreview.packaging_cost) > 0" class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Empaque
              <InfoTooltip text="¿Por qué? Costo fijo de caja/empaque configurado en Configuración — no cambia según el tamaño del pedido." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.packaging_cost) }}</span>
          </div>
          <div v-if="Number(quotePreview.risk_cost) > 0" class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Riesgo
              <InfoTooltip text="¿Por qué? Un % sobre Material + Energía para cubrir piezas que fallan o se dañan — nadie imprime con 100% de éxito siempre." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.risk_cost) }}</span>
          </div>
          <div v-if="Number(quotePreview.depreciation_cost) > 0" class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Depreciación
              <InfoTooltip text="¿Por qué? Desgaste de la impresora seleccionada: su costo de compra entre su vida útil estimada, prorrateado por las horas de esta impresión. $0 si la impresora no tiene esos dos datos capturados en su catálogo." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.depreciation_cost) }}</span>
          </div>
          <div v-if="Number(quotePreview.shipping_cost) > 0" class="flex justify-between text-line">
            <span>Envío</span><span class="text-line">{{ formatMXN(quotePreview.shipping_cost) }}</span>
          </div>
          <div class="flex justify-between text-line pt-1 border-t border-line/20">
            <span class="inline-flex items-center gap-1">
              Subtotal
              <InfoTooltip text="¿Por qué? Material + Energía + Mano de obra + Post-procesado + Empaque + Riesgo + Depreciación, ajustado por la prioridad (Normal/Urgente/Express), más envío. Todavía sin margen ni IVA." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.subtotal) }}</span>
          </div>
          <div class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Margen de ganancia
              <InfoTooltip text="¿Por qué? Tu ganancia configurada en Configuración → Ganancia (0% a 500%, el que definas), aplicada sobre el subtotal." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.profit_amount) }}</span>
          </div>
          <div v-if="Number(quotePreview.tax_amount) > 0" class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              IVA
              <InfoTooltip text="¿Por qué? Impuesto sobre el precio antes de impuestos, según tu % configurado. Va en 0 si tu régimen fiscal no lo requiere." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.tax_amount) }}</span>
          </div>
          <div class="flex justify-between font-semibold text-white pt-1 border-t border-line/30">
            <span>Total estimado</span><span>{{ formatMXN(quotePreview.total_price) }}</span>
          </div>
        </div>

        <div class="flex gap-2 mt-3">
          <AppButton size="sm" variant="secondary" :loading="calculating" @click="handleCalculate">
            Calcular
          </AppButton>
          <div class="relative group/quote inline-block">
            <AppButton size="sm" :loading="creatingQuote" :disabled="!quotePreview" @click="handleCreateQuote">
              Crear cotización
            </AppButton>
            <div v-if="!quotePreview" class="absolute bottom-full left-0 mb-1 w-56 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 hidden group-hover/quote:block z-10">
              Primero haz clic en «Calcular» para ver el desglose.
            </div>
          </div>
        </div>
      </AppCard>

      <!-- Cotización activa -->
      <AppCard v-if="activeQuote" class="mb-4">
        <div class="flex items-center justify-between mb-3">
          <h3 class="text-sm font-medium text-line">Cotización activa</h3>
          <div class="flex items-center gap-2">
            <span :class="['px-2 py-0.5 rounded-full text-xs font-medium border', quoteStatusClass(activeQuote.quote_status)]">
              {{ QUOTE_STATUS_LABELS[activeQuote.quote_status] }}
            </span>
            <AppButton size="sm" variant="ghost" class="gap-1" :loading="downloadingPDF" title="Descargar PDF" @click="handleDownloadPDF">
              <IconDocumentText class="w-4 h-4" /> PDF
            </AppButton>
          </div>
        </div>

        <p class="text-2xl font-semibold text-white mb-3">{{ formatMXN(activeQuote.total_price) }}</p>

        <div class="space-y-1 text-sm">
          <div class="flex justify-between text-line">
            <span>Material</span><span class="text-line">{{ formatMXN(activeQuote.material_cost) }}</span>
          </div>
          <div class="flex justify-between text-line">
            <span>Energía</span><span class="text-line">{{ formatMXN(activeQuote.energy_cost) }}</span>
          </div>
          <div class="flex justify-between text-line">
            <span>Mano de obra</span><span class="text-line">{{ formatMXN(activeQuote.labor_cost) }}</span>
          </div>
          <div v-if="Number(activeQuote.post_processing_cost) > 0" class="flex justify-between text-line">
            <span>Post-procesado</span><span class="text-line">{{ formatMXN(activeQuote.post_processing_cost) }}</span>
          </div>
          <div v-if="Number(activeQuote.shipping_cost) > 0" class="flex justify-between text-line">
            <span>Envío</span><span class="text-line">{{ formatMXN(activeQuote.shipping_cost) }}</span>
          </div>
          <div v-if="Number(activeQuote.tax_amount) > 0" class="flex justify-between text-line pt-1 border-t border-line/20">
            <span>IVA</span><span class="text-line">{{ formatMXN(activeQuote.tax_amount) }}</span>
          </div>
        </div>

        <p v-if="activeQuote.expires_at" class="mt-2 text-xs text-line/70">
          {{ activeQuote.quote_status === 'PENDING' ? 'Expira' : 'Expiró' }}: {{ formatDate(activeQuote.expires_at) }}
        </p>

        <div v-if="activeQuote.quote_status === 'PENDING'" class="mt-3">
          <AppButton size="sm" variant="ghost" :loading="expiringQuote" @click="handleExpireQuote">
            Expirar cotización
          </AppButton>
        </div>
      </AppCard>

      <!-- Historial de producción -->
      <AppCard v-if="history.length > 0" class="mb-4">
        <h3 class="text-sm font-medium text-line mb-3">Historial de estados</h3>
        <div class="space-y-3">
          <div v-for="entry in history" :key="entry.id" class="flex items-start gap-3 text-sm">
            <div class="w-1.5 h-1.5 rounded-full bg-brand mt-1.5 shrink-0" />
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-3">
                <span class="text-white font-medium">{{ ORDER_STATUS_LABELS[entry.new_status] }}</span>
                <span class="text-line/70 text-xs shrink-0">{{ formatDate(entry.changed_at) }}</span>
              </div>
              <div v-if="entry.notes" class="flex items-baseline justify-between gap-3 mt-0.5">
                <p class="text-line/70 text-xs leading-relaxed">{{ parseHistoryNote(entry.notes).text }}</p>
                <span v-if="parseHistoryNote(entry.notes).amount" class="text-brand text-sm font-semibold shrink-0">
                  {{ formatMXN(parseHistoryNote(entry.notes).amount!) }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </AppCard>

      <!-- Envío (solo si delivery_method = SHIPPING) -->
      <template v-if="order.delivery_method === 'SHIPPING'">
        <AppCard v-if="!order.shipment" class="mb-4">
          <h3 class="text-sm font-medium text-line mb-3">Registrar envío</h3>
          <div class="grid grid-cols-2 gap-3">
            <AppInput v-model="shipmentForm.carrier_name" label="Paquetería" placeholder="Ej: FedEx, DHL" />
            <AppInput v-model="shipmentForm.tracking_number" label="Número de rastreo" placeholder="Ej: 123456789" />
            <AppInput v-model="shipmentForm.shipping_cost" label="Costo de envío (MXN)" type="number" placeholder="0" />
          </div>
          <AppInput v-model="shipmentForm.shipping_notes" label="Notas (opcional)" placeholder="Instrucciones especiales" class="mt-3" />
          <AppButton size="sm" class="mt-3" :loading="creatingShipment" @click="handleCreateShipment">
            Registrar envío
          </AppButton>
        </AppCard>

        <AppCard v-else-if="!order.shipment.delivered_at" class="mb-4">
          <h3 class="text-sm font-medium text-line mb-2">Envío en camino</h3>
          <div class="text-sm space-y-1">
            <p v-if="order.shipment.carrier_name" class="text-line">
              Paquetería: <span class="text-white">{{ order.shipment.carrier_name }}</span>
            </p>
            <p v-if="order.shipment.tracking_number" class="text-line">
              Rastreo: <span class="text-white font-mono">{{ order.shipment.tracking_number }}</span>
            </p>
            <p class="text-line">
              Costo: <span class="text-white">{{ formatMXN(order.shipment.shipping_cost) }}</span>
            </p>
          </div>
          <AppButton size="sm" class="mt-3" :loading="markingDelivered" @click="handleMarkDelivered">
            Marcar como entregado
          </AppButton>
        </AppCard>

        <AppCard v-else class="mb-4">
          <h3 class="text-sm font-medium text-line mb-2">Envío entregado</h3>
          <div class="text-sm space-y-1">
            <p v-if="order.shipment.carrier_name" class="text-line">
              Paquetería: <span class="text-white">{{ order.shipment.carrier_name }}</span>
            </p>
            <p v-if="order.shipment.tracking_number" class="text-line">
              Rastreo: <span class="text-white font-mono">{{ order.shipment.tracking_number }}</span>
            </p>
            <p class="text-line">
              Entregado: <span class="text-white">{{ formatDate(order.shipment.delivered_at!) }}</span>
            </p>
          </div>
        </AppCard>
      </template>

      <!-- Notas internas (solo admin) -->
      <AppCard class="mb-4">
        <h3 class="text-sm font-medium text-line mb-3">Notas internas</h3>
        <div v-if="internalNotes.length > 0" class="space-y-3 mb-4">
          <div v-for="note in internalNotes" :key="note.id" class="text-sm border-l-2 border-line/20 pl-3">
            <p class="text-white whitespace-pre-wrap">{{ note.content }}</p>
            <p class="text-line/70 text-xs mt-1">{{ note.created_by_name || 'Sistema' }} · {{ formatDateTime(note.created_at) }}</p>
          </div>
        </div>
        <p v-else class="text-line/70 text-xs mb-3">Sin notas internas.</p>
        <div class="flex gap-2">
          <label for="internal-note" class="sr-only">Nota interna</label>
          <textarea
            id="internal-note"
            v-model="newNoteContent"
            rows="2"
            placeholder="Agregar nota interna..."
            class="flex-1 rounded-lg bg-surface border border-line/20 text-white placeholder-line/50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand focus:border-brand resize-none"
          />
          <div class="relative group/note self-end">
            <AppButton size="sm" :loading="addingNote" :disabled="!newNoteContent.trim()" @click="handleAddNote">
              Agregar
            </AppButton>
            <div v-if="!newNoteContent.trim()" class="absolute bottom-full right-0 mb-1 w-44 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 hidden group-hover/note:block z-10">
              Escribe una nota primero.
            </div>
          </div>
        </div>
      </AppCard>

      <!-- Revertir / Cancelar pedido (admin) -->
      <div class="flex gap-2 mt-4">
        <AppButton v-if="canRevert" variant="secondary" size="sm" @click="showRevertModal = true">
          ← Revertir estado
        </AppButton>
        <AppButton v-if="canCancelAdmin" variant="danger" size="sm" @click="showCancelModal = true">
          Cancelar pedido
        </AppButton>
      </div>
    </template>

    <AppAlert :message="errorMessage" class="mt-4" />

    <!-- Modal: cancelar -->
    <div
      v-if="showCancelModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="admin-cancel-modal-title"
      @keydown.esc="showCancelModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm">
        <h3 id="admin-cancel-modal-title" class="text-lg font-semibold text-white mb-2">Cancelar pedido</h3>
        <p class="text-xs text-line/70 mb-3">El cliente será notificado del motivo.</p>
        <AppInput v-model="cancelReason" label="Motivo" placeholder="Motivo de cancelación" />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showCancelModal = false">Volver</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="cancelling" @click="handleCancel">Cancelar pedido</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: revertir estado -->
    <div
      v-if="showRevertModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="admin-revert-modal-title"
      @keydown.esc="showRevertModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm">
        <h3 id="admin-revert-modal-title" class="text-lg font-semibold text-white mb-2">Revertir estado</h3>
        <p class="text-xs text-line/70 mb-3">El pedido regresará al estado anterior. Esto queda registrado en el historial.</p>
        <AppInput v-model="revertReason" label="Motivo" placeholder="¿Por qué reviertes el estado?" />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showRevertModal = false">Cancelar</AppButton>
          <div class="relative group/revert flex-1">
            <AppButton variant="secondary" class="w-full" :loading="reverting" :disabled="!revertReason.trim()" @click="handleRevert">Revertir</AppButton>
            <div v-if="!revertReason.trim()" class="absolute bottom-full left-0 mb-1 w-48 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 hidden group-hover/revert:block z-10">
              Escribe el motivo para continuar.
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import StlViewer from '@/components/ui/StlViewer.vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import { IconSearch, IconLink, IconPaperclip, IconUsers, IconXMark, IconDocumentText } from '@/components/ui/icons'
import {
  getAdminOrder, updateOrderStatus, cancelOrderAdmin, revertOrderStatus,
  createQuote, calculateQuote, createShipment, markDelivered, expireQuote, listPrinters,
  listInternalNotes, createInternalNote, listLaborTaskTypes, getBusinessConfig,
} from '../services/adminService'
import type { InternalNote } from '../services/adminService'
import { listProductionHistory, listOrderFiles } from '@/modules/orders/services/orderService'
import { downloadQuotePDF } from '@/modules/quotes/services/quoteService'
import { formatMXN, formatDate, formatDateTime, trimDecimal, parseHistoryNote, ORDER_STATUS_LABELS, PAYMENT_STATUS_LABELS, PRIORITY_LABELS, REQUEST_TYPE_LABELS, DELIVERY_METHOD_LABELS } from '@/utils/formatters'
import { useToast } from '@/composables/useToast'
import { extractErrorMessage } from '@/utils/errors'
import type { Order, OrderFile, ProductionHistoryEntry, QuoteCalculation, Quote, Printer, LaborTaskType, LaborEntryInput } from '@/types'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const orderId = String(route.params.id)

const order = ref<Order | null>(null)
const history = ref<ProductionHistoryEntry[]>([])
const files = ref<OrderFile[]>([])
const loading = ref(true)
const errorMessage = ref('')
const selectedStatus = ref('')
const statusNotes = ref('')
const updatingStatus = ref(false)
const cancelling = ref(false)
const showCancelModal = ref(false)
const cancelReason = ref('')
const calculating = ref(false)
const creatingQuote = ref(false)
const quotePreview = ref<QuoteCalculation | null>(null)
const quoteErrors = ref<Record<string, string>>({})
const quoteForm = ref({
  weight_grams: '',
  print_time_days: '',
  print_time_hrs: '',
  print_time_mins: '',
  shipping_cost: '0',
  printer_id: '' as string | null,
  include_post_processing: true,
  profit_margin_percentage: '0',
  labor_hourly_rate: '0',
  labor_unit: 'min' as 'min' | 'hrs',
  labor_minutes: {} as Record<string, string>,
  extra_workers: [] as { name: string; hourly_rate: string; minutes: string }[],
})
const printers = ref<Printer[]>([])
const laborTaskTypes = ref<LaborTaskType[]>([])
const creatingShipment = ref(false)
const markingDelivered = ref(false)
const shipmentForm = ref({ carrier_name: '', tracking_number: '', shipping_cost: '0', shipping_notes: '' })
const downloadingPDF = ref(false)
const expiringQuote = ref(false)
const showRevertModal = ref(false)
const revertReason = ref('')
const reverting = ref(false)
const internalNotes = ref<InternalNote[]>([])
const newNoteContent = ref('')
const addingNote = ref(false)

const activeQuote = computed((): Quote | null => order.value?.active_quote ?? null)
const webModelFiles = computed(() => files.value.filter(f => f.file_type === 'WEB_MODEL'))
const stlFileUrl = computed(() => {
  const stl = files.value.find(f => f.file_type === 'STL' || f.original_filename?.toLowerCase().endsWith('.stl'))
  return stl?.file_url ?? null
})

// Tiempo de impresión capturado como días/horas/minutos, convertido a horas
// decimales (lo que realmente espera el backend — alimenta el costo de
// Energía) antes de calcular o enviar la cotización.
const printTimeHours = computed(() => {
  const days = Number(quoteForm.value.print_time_days) || 0
  const hrs = Number(quoteForm.value.print_time_hrs) || 0
  const mins = Number(quoteForm.value.print_time_mins) || 0
  const total = days * 24 + hrs + mins / 60
  return total > 0 ? total.toFixed(2) : ''
})

// --- Mano de obra manual ---

function toMinutes(value: string): number {
  const n = Number(value)
  if (!n || n <= 0) return 0
  return quoteForm.value.labor_unit === 'hrs' ? n * 60 : n
}

const laborOwnMinutes = computed(() =>
  laborTaskTypes.value.reduce((sum, t) => sum + toMinutes(quoteForm.value.labor_minutes[t.id] ?? ''), 0)
)
const laborOwnCost = computed(() => (laborOwnMinutes.value / 60) * (Number(quoteForm.value.labor_hourly_rate) || 0))

const validExtraWorkers = computed(() =>
  quoteForm.value.extra_workers.filter(w => w.name.trim() && toMinutes(w.minutes) > 0 && Number(w.hourly_rate) > 0)
)
const extraWorkersMinutes = computed(() => validExtraWorkers.value.reduce((sum, w) => sum + toMinutes(w.minutes), 0))
const extraWorkersCost = computed(() =>
  validExtraWorkers.value.reduce((sum, w) => sum + (toMinutes(w.minutes) / 60) * Number(w.hourly_rate), 0)
)

const laborTotalMinutes = computed(() => laborOwnMinutes.value + extraWorkersMinutes.value)
const laborTotalCost = computed(() => (laborOwnCost.value + extraWorkersCost.value).toFixed(2))
const laborTotalMinutesDisplay = computed(() => `${laborTotalMinutes.value} min`)

const laborEntries = computed((): LaborEntryInput[] => {
  const entries: LaborEntryInput[] = []
  const rate = quoteForm.value.labor_hourly_rate || '0'
  for (const t of laborTaskTypes.value) {
    const minutes = toMinutes(quoteForm.value.labor_minutes[t.id] ?? '')
    if (minutes > 0) {
      entries.push({ task_type_id: t.id, worker_name: '', hourly_rate: rate, minutes: String(minutes) })
    }
  }
  for (const w of validExtraWorkers.value) {
    entries.push({ task_type_id: null, worker_name: w.name.trim(), hourly_rate: w.hourly_rate, minutes: String(toMinutes(w.minutes)) })
  }
  return entries
})

function addExtraWorker() {
  quoteForm.value.extra_workers.push({ name: '', hourly_rate: quoteForm.value.labor_hourly_rate, minutes: '' })
}

function removeExtraWorker(index: number) {
  quoteForm.value.extra_workers.splice(index, 1)
}

const QUOTE_STATUS_LABELS: Record<string, string> = {
  PENDING: 'Pendiente',
  ACCEPTED: 'Aceptada',
  REJECTED: 'Rechazada',
  EXPIRED: 'Expirada',
}

function quoteStatusClass(s: string): string {
  return ({
    PENDING: 'bg-yellow-900/40 text-yellow-300 border-yellow-800',
    ACCEPTED: 'bg-green-900/40 text-green-300 border-green-800',
    REJECTED: 'bg-red-900/40 text-red-300 border-red-800',
    EXPIRED: 'bg-line/10 text-line border-line/20',
  } as Record<string, string>)[s] ?? 'bg-line/10 text-line border-line/20'
}

// Transiciones válidas según status-flow.md
const VALID_TRANSITIONS: Record<string, string[]> = {
  RECEIVED: ['QUOTED', 'CANCELLED'],
  PENDING_ANALYSIS: ['QUOTED', 'CANCELLED'],
  QUOTED: ['APPROVED', 'CANCELLED'],
  APPROVED: ['PENDING_DEPOSIT', 'FULLY_PAID', 'CANCELLED'],
  PENDING_DEPOSIT: ['DEPOSIT_PAID', 'CANCELLED'],
  DEPOSIT_PAID: ['PRINTING'],
  PRINTING: ['POST_PROCESSING'],
  POST_PROCESSING: ['READY'],
  READY: ['PENDING_BALANCE', 'FULLY_PAID', 'DELIVERED'],
  PENDING_BALANCE: ['FULLY_PAID'],
  FULLY_PAID: ['PRINTING', 'DELIVERED'],
}

const CANCELLABLE_FROM_ADMIN = ['RECEIVED', 'PENDING_ANALYSIS', 'QUOTED', 'APPROVED', 'PENDING_DEPOSIT']
const QUOTE_ELIGIBLE = ['RECEIVED', 'PENDING_ANALYSIS']

const availableTransitions = computed(() => {
  if (!order.value) return []
  return (VALID_TRANSITIONS[order.value.status] ?? [])
    .filter(s => s !== 'CANCELLED')
    // DELIVERED desde READY solo si ya está completamente pagado
    .filter(s => !(s === 'DELIVERED' && order.value!.payment_status !== 'FULLY_PAID'))
    .map(s => ({ value: s, label: ORDER_STATUS_LABELS[s] ?? s }))
})

const canCancelAdmin = computed(() =>
  order.value && CANCELLABLE_FROM_ADMIN.includes(order.value.status)
)

const NON_REVERTIBLE = ['DELIVERED', 'CANCELLED']
const canRevert = computed(() =>
  order.value && !NON_REVERTIBLE.includes(order.value.status) && history.value.length > 0
)

// DELIVERED aparece en READY o FULLY_PAID solo si el pago está completo.
// Cuando está bloqueado mostramos el botón deshabilitado con tooltip.
const blockedDelivered = computed(() => {
  if (!order.value) return false
  const hasDeliveredTransition = (VALID_TRANSITIONS[order.value.status] ?? []).includes('DELIVERED')
  return hasDeliveredTransition && order.value.payment_status !== 'FULLY_PAID'
})

const canCreateQuote = computed(() =>
  order.value && QUOTE_ELIGIBLE.includes(order.value.status)
)

async function reload() {
  const [orderData, historyData, filesData, notesData] = await Promise.all([
    getAdminOrder(orderId),
    listProductionHistory(orderId),
    listOrderFiles(orderId),
    listInternalNotes(orderId),
  ])
  order.value = orderData
  history.value = historyData.results
  files.value = filesData.results
  internalNotes.value = notesData.results
  selectedStatus.value = ''
  statusNotes.value = ''
}

onMounted(async () => {
  // Separado del catálogo/config de abajo: si el pedido en sí falla, es un
  // error que bloquea toda la página. Si solo fallan impresoras/mano de
  // obra/config, el pedido ya cargó bien y merece su propio aviso más chico
  // en vez de tapar la página entera con "Error al cargar el pedido".
  try {
    await reload()
  } catch {
    errorMessage.value = 'Error al cargar el pedido'
    loading.value = false
    return
  }
  loading.value = false

  try {
    const [printersData, taskTypesData, businessConfig] = await Promise.all([
      listPrinters(true),
      listLaborTaskTypes(true),
      getBusinessConfig(),
    ])
    printers.value = printersData
    laborTaskTypes.value = taskTypesData
    quoteForm.value.labor_hourly_rate = trimDecimal(businessConfig.labor_cost_per_hour)
    quoteForm.value.profit_margin_percentage = trimDecimal(businessConfig.profit_margin_percentage)
  } catch {
    toast.show('No se pudo cargar el catálogo de impresoras/mano de obra — recarga la página antes de cotizar.', 'error')
  }
})

async function handleStatusChange() {
  if (!selectedStatus.value) return
  updatingStatus.value = true
  errorMessage.value = ''
  try {
    await updateOrderStatus(orderId, selectedStatus.value, statusNotes.value)
    toast.show(`Estado actualizado a: ${ORDER_STATUS_LABELS[selectedStatus.value] ?? selectedStatus.value}`)
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al cambiar el estado')
  } finally {
    updatingStatus.value = false
  }
}

async function handleCancel() {
  cancelling.value = true
  try {
    await cancelOrderAdmin(orderId, cancelReason.value)
    showCancelModal.value = false
    toast.show('Pedido cancelado.', 'info')
    router.push('/admin/orders')
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al cancelar')
    showCancelModal.value = false
  } finally {
    cancelling.value = false
  }
}

async function handleRevert() {
  if (!revertReason.value.trim()) return
  reverting.value = true
  errorMessage.value = ''
  try {
    await revertOrderStatus(orderId, revertReason.value)
    showRevertModal.value = false
    revertReason.value = ''
    toast.show('Estado revertido correctamente.')
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al revertir el estado')
    showRevertModal.value = false
  } finally {
    reverting.value = false
  }
}

function validateQuoteForm(): boolean {
  quoteErrors.value = {}
  const weight = Number(quoteForm.value.weight_grams)
  if (!quoteForm.value.weight_grams || weight <= 0) {
    quoteErrors.value.weight_grams = 'Debe ser mayor a 0'
  }
  const negativeTime = [quoteForm.value.print_time_days, quoteForm.value.print_time_hrs, quoteForm.value.print_time_mins]
    .some(v => Number(v) < 0)
  if (negativeTime) {
    quoteErrors.value.print_time_hours = 'No puede ser negativo'
  } else if (!printTimeHours.value || Number(printTimeHours.value) <= 0) {
    quoteErrors.value.print_time_hours = 'El tiempo total debe ser mayor a 0'
  }
  if (Number(quoteForm.value.shipping_cost) < 0) {
    quoteErrors.value.shipping_cost = 'No puede ser negativo'
  }
  if (Number(quoteForm.value.labor_hourly_rate) < 0) {
    quoteErrors.value.labor_hourly_rate = 'No puede ser negativo'
  }
  if (Number(quoteForm.value.profit_margin_percentage) < 0) {
    quoteErrors.value.profit_margin_percentage = 'No puede ser negativo'
  }
  const negativeMinutes = Object.values(quoteForm.value.labor_minutes).some(v => Number(v) < 0)
  const negativeExtraWorker = quoteForm.value.extra_workers.some(
    w => Number(w.hourly_rate) < 0 || Number(w.minutes) < 0,
  )
  if (negativeMinutes || negativeExtraWorker) {
    quoteErrors.value.labor = 'Los minutos y tarifas de mano de obra no pueden ser negativos'
  }
  return Object.keys(quoteErrors.value).length === 0
}

async function handleCalculate() {
  if (!validateQuoteForm()) return
  calculating.value = true
  errorMessage.value = ''
  quotePreview.value = null
  try {
    const result = await calculateQuote({
      weight_grams: quoteForm.value.weight_grams,
      print_time_hours: printTimeHours.value,
      shipping_cost: quoteForm.value.shipping_cost,
      priority: order.value?.priority ?? 'NORMAL',
      full_payment_selected: false,
      printer_id: quoteForm.value.printer_id || null,
      include_post_processing: quoteForm.value.include_post_processing,
      labor_entries: laborEntries.value,
      profit_margin_percentage: quoteForm.value.profit_margin_percentage,
    })
    quotePreview.value = result
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al calcular')
  } finally {
    calculating.value = false
  }
}

async function handleCreateQuote() {
  if (creatingQuote.value) return
  creatingQuote.value = true
  errorMessage.value = ''
  try {
    await createQuote(orderId, {
      weight_grams: quoteForm.value.weight_grams,
      print_time_hours: printTimeHours.value,
      shipping_cost: quoteForm.value.shipping_cost,
      printer_id: quoteForm.value.printer_id || null,
      include_post_processing: quoteForm.value.include_post_processing,
      labor_entries: laborEntries.value,
      profit_margin_percentage: quoteForm.value.profit_margin_percentage,
    })
    toast.show('Cotización creada y enviada al cliente.')
    quotePreview.value = null
    const defaultRate = quoteForm.value.labor_hourly_rate
    const defaultMargin = quoteForm.value.profit_margin_percentage
    quoteForm.value = {
      weight_grams: '',
      print_time_days: '',
      print_time_hrs: '',
      print_time_mins: '',
      shipping_cost: '0',
      printer_id: '',
      include_post_processing: true,
      profit_margin_percentage: defaultMargin,
      labor_hourly_rate: defaultRate,
      labor_unit: 'min',
      labor_minutes: {},
      extra_workers: [],
    }
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al crear la cotización')
  } finally {
    creatingQuote.value = false
  }
}

async function handleCreateShipment() {
  creatingShipment.value = true
  errorMessage.value = ''
  try {
    await createShipment(orderId, shipmentForm.value)
    toast.show('Envío registrado correctamente.')
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al registrar el envío')
  } finally {
    creatingShipment.value = false
  }
}

async function handleMarkDelivered() {
  if (!order.value?.shipment?.id) return
  markingDelivered.value = true
  errorMessage.value = ''
  try {
    await markDelivered(order.value.shipment.id)
    toast.show('Pedido marcado como entregado.')
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al marcar como entregado')
  } finally {
    markingDelivered.value = false
  }
}

async function handleDownloadPDF() {
  if (!activeQuote.value) return
  downloadingPDF.value = true
  try {
    const shortId = activeQuote.value.id.split('-')[0]
    await downloadQuotePDF(activeQuote.value.id, `cotizacion-${shortId}.pdf`)
  } catch {
    errorMessage.value = 'Error al descargar el PDF. Intenta de nuevo.'
  } finally {
    downloadingPDF.value = false
  }
}

async function handleAddNote() {
  if (!newNoteContent.value.trim()) return
  addingNote.value = true
  errorMessage.value = ''
  try {
    await createInternalNote(orderId, newNoteContent.value.trim())
    newNoteContent.value = ''
    toast.show('Nota agregada.')
    const notesData = await listInternalNotes(orderId)
    internalNotes.value = notesData.results
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al agregar la nota')
  } finally {
    addingNote.value = false
  }
}

async function handleExpireQuote() {
  if (!activeQuote.value) return
  expiringQuote.value = true
  errorMessage.value = ''
  try {
    await expireQuote(activeQuote.value.id)
    toast.show('Cotización expirada.')
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al expirar la cotización')
  } finally {
    expiringQuote.value = false
  }
}
</script>
