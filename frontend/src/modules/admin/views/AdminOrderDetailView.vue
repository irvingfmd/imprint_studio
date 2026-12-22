<template>
  <div class="p-4 sm:p-6 w-full">
    <RouterLink to="/admin/orders" class="text-sm text-line hover:text-fg flex items-center gap-1 mb-4 w-fit">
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
          <h1 class="text-xl font-semibold text-fg">{{ order.title }}</h1>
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
        <h2 class="text-sm font-medium text-line mb-3">Detalles del pedido</h2>
        <dl class="grid grid-cols-2 md:grid-cols-4 gap-x-8 gap-y-2 text-sm">
          <div>
            <dt class="flex items-center gap-1 text-line/70">Tipo <InfoTooltip text="Cómo llegó el pedido: por referencia (fotos), archivo 3D del cliente o enlace web." /></dt>
            <dd class="text-fg mt-0.5">{{ REQUEST_TYPE_LABELS[order.request_type] }}</dd>
          </div>
          <div>
            <dt class="flex items-center gap-1 text-line/70">Prioridad <InfoTooltip text="Qué tan rápido lo quiere: Normal 5–7 días hábiles, Urgente 2–3, Express 1–2. Urgente y Express cuestan más." /></dt>
            <dd class="text-fg mt-0.5">{{ PRIORITY_LABELS[order.priority] ?? order.priority }}</dd>
          </div>
          <div>
            <dt class="flex items-center gap-1 text-line/70">Entrega <InfoTooltip text="Recolección personal o envío a domicilio por paquetería." /></dt>
            <dd class="text-fg mt-0.5">{{ DELIVERY_METHOD_LABELS[order.delivery_method] }}</dd>
          </div>
          <div>
            <dt class="flex items-center gap-1 text-line/70">Cantidad <InfoTooltip text="Cuántas piezas pidió el cliente." /></dt>
            <dd class="text-fg mt-0.5">{{ order.quantity }}</dd>
          </div>
          <div v-if="order.color">
            <dt class="flex items-center gap-1 text-line/70">Color <InfoTooltip text="El color que pidió el cliente." /></dt>
            <dd class="text-fg mt-0.5">{{ order.color }}</dd>
          </div>
          <div v-if="order.estimated_delivery_date">
            <dt class="flex items-center gap-1 text-line/70">Entrega estimada <InfoTooltip text="Se calcula sola al confirmar el anticipo: días hábiles según la prioridad, más el secado si el acabado es Premium o Pintado. No cuenta fines de semana ni festivos." /></dt>
            <dd class="text-fg mt-0.5">{{ formatDate(order.estimated_delivery_date) }}</dd>
          </div>
        </dl>
      </AppCard>

      <!-- Enlace de modelo web (WEB_MODEL) -->
      <AppCard v-if="order.request_type === 'WEB_MODEL'" class="mb-4 border-brand/30">
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Modelos del cliente <InfoTooltip text="Los enlaces a modelos de internet que mandó el cliente." /></h2>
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
        <p class="mt-2 text-xs text-warning/70">El costo de la licencia, si el modelo es de pago, corre por cuenta del cliente.</p>
      </AppCard>

      <!-- Archivos adjuntos (non-WEB_MODEL) -->
      <AppCard v-else-if="files.length > 0" class="mb-4">
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Archivos adjuntos <InfoTooltip text="Imágenes de referencia guardadas con el pedido." /></h2>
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
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Cambiar estado <InfoTooltip text="Avanza el pedido al siguiente paso (imprimiendo, post-procesado, listo, entregado). Solo aparecen los pasos permitidos desde el estado actual." /></h2>
        <div v-if="availableTransitions.length > 0 || blockedDelivered" class="space-y-3">
          <div class="flex flex-wrap gap-2">
            <button
              v-for="s in availableTransitions"
              :key="s.value"
              :class="[
                'px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors',
                selectedStatus === s.value
                  ? 'border-brand bg-brand/10 text-brand'
                  : 'border-line/20 text-line hover:border-line/30 hover:text-fg',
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
              <div class="sm:absolute sm:bottom-full sm:left-0 sm:mb-1 sm:w-52 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover:block sm:z-10">
                Requiere pago completo. Mueve a "Pagado completo" primero.
              </div>
            </div>
          </div>
          <AppInput v-model="statusNotes" placeholder="Notas para el cliente (opcional)" />
          <div class="relative group/status inline-block">
            <AppButton size="sm" :loading="updatingStatus" :disabled="!selectedStatus" @click="handleStatusChange">
              Actualizar estado
            </AppButton>
            <div v-if="!selectedStatus" class="sm:absolute sm:bottom-full sm:left-0 sm:mb-1 sm:w-52 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover/status:block sm:z-10">
              Selecciona un estado arriba para continuar.
            </div>
          </div>
        </div>
        <p v-else class="text-line/70 text-sm">No hay transiciones disponibles desde el estado actual.</p>
      </AppCard>

      <!-- Crear cotización -->
      <!-- Formulario a la izquierda, resultado fijo a la derecha: aprovecha todo el ancho -->
      <div v-if="canCreateQuote" class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px] mb-4">
      <AppCard>
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Crear cotización <InfoTooltip text="Calcula el precio con los datos de Bambu Studio. El precio se actualiza solo mientras llenas el formulario; al crearla, el pedido pasa a 'Cotizado'." /></h2>
        <p class="text-xs text-line/70 mb-3">Ingresa los datos del archivo en Bambu Studio o léelos del .gcode.3mf:</p>

        <QuotePiecesEditor v-model="quoteForm.items" class="!mt-0 mb-4" @filled="fillFromSlice" />

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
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
            <div class="grid grid-cols-3 gap-1.5 text-[10px] text-line/70 text-center mt-0.5">
              <span>días</span><span>horas</span><span>min</span>
            </div>
            <p v-if="quoteErrors.print_time_hours" class="mt-1 text-xs text-danger">{{ quoteErrors.print_time_hours }}</p>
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
            <select aria-label="Impresora (opcional)"
              v-model="quoteForm.printer_id"
              class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand"
            >
              <option value="">Sin impresora (energía = $0)</option>
              <option v-for="p in printers" :key="p.id" :value="p.id">
                {{ p.brand ? `${p.brand} ${p.name}` : p.name }} ({{ p.power_watts }}W)
              </option>
            </select>
          </div>
          <ClientTierPicker v-model="quoteForm.profit_margin_percentage" :tiers="clientTiers" class="col-span-full" />
        </div>

        <FinishLevelPicker v-model="quoteForm.finish_level" :color-count="sliceColorCount" class="mt-3" />

        <!-- Mano de obra manual -->
        <div class="mt-4 p-3 bg-cream/60 rounded-lg border border-line/20">
          <div class="flex items-center justify-between mb-3">
            <div class="flex items-center gap-1.5">
              <span class="text-sm font-medium text-line">Mano de obra</span>
              <InfoTooltip text="¿Por qué? Tu tiempo es valioso. Cada minuto que dedicas a preparar, limpiar y empacar debe pagarse." />
            </div>
            <span class="text-sm font-semibold text-success">{{ formatMXN(String(laborTotalCost)) }}</span>
          </div>
          <p v-if="quoteErrors.labor" class="text-xs text-danger mb-2">{{ quoteErrors.labor }}</p>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
            <AppInput v-model="quoteForm.labor_hourly_rate" label="Tarifa por hora (MXN)" tooltip="Cuánto cobras por una hora de TU trabajo (no de la impresora). Viene de Configuración; puedes cambiarla solo para esta cotización." type="number" placeholder="40" :error="quoteErrors.labor_hourly_rate" />
            <div>
              <p class="flex items-center gap-1 text-xs text-line mb-1">
                Unidad
                <InfoTooltip text="En qué escribes el tiempo de abajo: minutos u horas. Solo cambia cómo lo capturas, no el costo." />
              </p>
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

          <div v-if="laborTaskTypes.length > 0" class="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-2">
            <AppInput
              v-for="t in laborTaskTypes"
              :key="t.id"
              v-model="quoteForm.labor_minutes[t.id]"
              :label="`${t.name} (${quoteForm.labor_unit})`"
              :tooltip="`Cuánto tiempo te lleva '${t.name}' en este trabajo. Se cobra con tu tarifa por hora. Las categorías se editan en Mano de obra.`"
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
            <p class="text-xs text-success mb-2 inline-flex items-center gap-1">
              <IconUsers class="w-3.5 h-3.5" /> Agregar trabajador extra
              <InfoTooltip text="Si alguien más te ayuda (por ejemplo a pintar o armar): su nombre, lo que cobra por hora y cuánto tiempo trabaja. Se suma a la mano de obra." />
            </p>
            <div v-for="(w, i) in quoteForm.extra_workers" :key="i" class="grid grid-cols-4 gap-2 mb-2 items-end">
              <AppInput v-model="w.name" label="" placeholder="Nombre" class="col-span-2" />
              <AppInput v-model="w.hourly_rate" label="" type="number" placeholder="$/hr" />
              <div class="flex gap-1">
                <AppInput v-model="w.minutes" label="" type="number" :placeholder="quoteForm.labor_unit" />
                <button type="button" class="text-danger hover:text-danger/80 text-xs px-1" aria-label="Quitar trabajador" @click="removeExtraWorker(i)"><IconXMark class="w-3.5 h-3.5" /></button>
              </div>
            </div>
            <AppButton size="sm" variant="secondary" class="w-full" @click="addExtraWorker">+ Agregar trabajador</AppButton>
          </div>

          <div class="flex justify-between text-sm font-medium pt-2 border-t border-line/20">
            <span class="text-line">Total: {{ laborTotalMinutesDisplay }}</span>
            <span class="text-fg">{{ formatMXN(String(laborTotalCost)) }}</span>
          </div>
        </div>

      </AppCard>

      <!-- Resultado: se queda a la vista mientras se llena el formulario -->
      <aside aria-label="Resultado de la cotización">
      <!-- Mide lo mismo que el formulario: precio arriba, desglose y gráfica en medio, botón abajo -->
      <AppCard class="h-full flex flex-col">
        <p class="text-xs text-line">Precio al cliente</p>
        <p :class="['font-brand text-4xl font-bold text-fg mt-1 transition-opacity', calculating && 'opacity-50']">{{ quotePreview ? formatMXN(quotePreview.total_price) : '—' }}</p>
        <p v-if="calculating" class="text-xs text-line/70" aria-live="polite">Actualizando…</p>
        <p v-if="quotePreview" class="text-xs text-success mt-1">
          Ganancia {{ formatMXN(quotePreview.profit_amount) }} · margen {{ quoteForm.profit_margin_percentage }}%
        </p>
        <ProfitPerHour v-if="quotePreview" :profit="quotePreview.profit_amount" :hours="printTimeHours" />
        <MinOrderNotice v-if="quotePreview" :total="quotePreview.total_price" />
        <MarketCeilingCheck
          v-if="quotePreview"
          :cost="quotePreview.subtotal"
          :tax-amount="quotePreview.tax_amount"
          :total-price="quotePreview.total_price"
          :rounding-adjustment="quotePreview.rounding_adjustment"
          :pieces="quoteForm.items.reduce((n, i) => n + (Number(i.quantity) || 0), 0) || order?.quantity || 1"
          @use-margin="quoteForm.profit_margin_percentage = $event"
        />
        <p v-if="quotePreview?.delivery_days_max" class="text-xs text-line mt-0.5">
          Entrega: {{ quotePreview.delivery_days_min }} a {{ quotePreview.delivery_days_max }} días hábiles tras el anticipo
        </p>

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
          <div v-if="Number(quotePreview.rounding_adjustment) > 0" class="flex justify-between text-line">
            <span class="inline-flex items-center gap-1">
              Ajuste de precio
              <InfoTooltip text="¿Por qué? El total sube al peso entero siguiente — nunca más de $0.99 sobre el precio exacto calculado, así nunca se cobran centavos." />
            </span>
            <span class="text-line">{{ formatMXN(quotePreview.rounding_adjustment) }}</span>
          </div>
          <div class="flex justify-between font-semibold text-fg pt-1 border-t border-line/30">
            <span>Total estimado</span><span>{{ formatMXN(quotePreview.total_price) }}</span>
          </div>
        </div>
        <CostDonut v-if="quotePreview" :segments="quoteCostSegments(quotePreview)" title="Distribución del precio" class="mt-5 flex-1 flex flex-col justify-center" />
        <!-- Antes de calcular: estado vacío centrado, no un hueco -->
        <div v-else class="flex-1 flex flex-col items-center justify-center text-center gap-3 py-10">
          <span class="w-12 h-12 rounded-full bg-brand/10 text-brand flex items-center justify-center"><IconCurrencyDollar class="w-6 h-6" /></span>
          <p class="text-sm text-line/70 max-w-56">Llena peso y tiempo de impresión y el precio aparece aquí.</p>
        </div>

        <div class="relative group/quote mt-auto pt-5">
          <AppButton class="w-full" :loading="creatingQuote" :disabled="!quotePreview || calculating" @click="handleCreateQuote">
            Crear cotización
          </AppButton>
          <div v-if="!quotePreview" class="sm:absolute sm:bottom-full sm:left-0 sm:mb-1 sm:w-56 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover/quote:block sm:z-10">
            Primero llena peso y tiempo de impresión para ver el desglose.
          </div>
        </div>
      </AppCard>
      </aside>
      </div>

      <!-- Cotización activa -->
      <AppCard v-if="activeQuote" class="mb-4">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h2 class="flex items-center gap-1 text-sm font-medium text-line">Cotización activa <InfoTooltip text="La última cotización del pedido. Desde aquí descargas el PDF (interno o para el cliente), lo envías por WhatsApp y registras si el cliente la acepta o rechaza." /></h2>
          <div class="flex flex-wrap items-center gap-2">
            <span :class="['px-2 py-0.5 rounded-full text-xs font-medium border', quoteStatusClass(activeQuote.quote_status)]">
              {{ QUOTE_STATUS_LABELS[activeQuote.quote_status] }}
            </span>
            <AppButton size="sm" variant="ghost" class="gap-1" :loading="downloadingPDF" title="Descargar PDF con desglose interno (uso propio)" @click="handleDownloadPDF">
              <IconDocumentText class="w-4 h-4" /> PDF interno
            </AppButton>
            <AppButton size="sm" variant="ghost" class="gap-1" :loading="downloadingClientPDF" title="Descargar PDF sin desglose de costos, listo para enviar al cliente" @click="handleDownloadClientPDF">
              <IconDocumentText class="w-4 h-4" /> PDF cliente
            </AppButton>
            <AppButton
              size="sm"
              class="gap-1"
              :disabled="!order?.customer_phone"
              :title="order?.customer_phone ? 'Abre el chat del cliente en WhatsApp Web con un mensaje listo y descarga el PDF para que lo adjuntes' : 'El cliente no tiene teléfono registrado'"
              @click="handleSendWhatsApp"
            >Enviar por WhatsApp</AppButton>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-2 mb-3 text-xs text-line/70">
          <span>Nombre de archivos:</span>
          <code class="px-2 py-0.5 rounded bg-cream/60 border border-line/20 text-fg break-all">{{ fileBase }}</code>
          <button type="button" class="text-brand hover:text-brand/80 font-medium" @click="copyFileBase">Copiar</button>
        </div>
        <p class="text-2xl font-semibold text-fg mb-3">{{ formatMXN(activeQuote.total_price) }}</p>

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
          <div v-if="Number(activeQuote.rounding_adjustment) > 0" class="flex justify-between text-line">
            <span>Ajuste de precio</span><span class="text-line">{{ formatMXN(activeQuote.rounding_adjustment) }}</span>
          </div>
        </div>

        <p v-if="activeQuote.expires_at" class="mt-2 text-xs text-line/70">
          {{ activeQuote.quote_status === 'PENDING' ? 'Expira' : 'Expiró' }}: {{ formatDate(activeQuote.expires_at) }}
        </p>

        <div v-if="activeQuote.quote_status === 'PENDING'" class="mt-3 space-y-2">
          <p class="text-xs text-line/70">
            El cliente ya no inicia sesión en el sitio — regístralo aquí después de que te confirme por WhatsApp.
          </p>
          <AppInput v-model="acceptDiscountCode" placeholder="Código de descuento (opcional)" class="uppercase" />
          <div class="flex gap-2">
            <AppButton size="sm" class="flex-1 gap-1" :loading="acceptingQuote" @click="handleAcceptQuote('DEPOSIT')">
              <IconCheck class="w-4 h-4" /> Anticipo 50%
            </AppButton>
            <AppButton size="sm" class="flex-1 gap-1" :loading="acceptingQuote" @click="handleAcceptQuote('FULL_PAYMENT')">
              <IconCheck class="w-4 h-4" /> Pago completo
            </AppButton>
          </div>
          <div class="flex gap-2">
            <AppButton size="sm" variant="ghost" class="gap-1" @click="showRejectQuoteModal = true">
              <IconXMark class="w-4 h-4" /> Rechazar cotización
            </AppButton>
            <AppButton size="sm" variant="ghost" :loading="expiringQuote" @click="handleExpireQuote">
              Expirar cotización
            </AppButton>
          </div>
        </div>

        <div v-if="!['FULLY_PAID', 'REFUNDED'].includes(order.payment_status)" class="mt-3 pt-3 border-t border-line/20">
          <AppButton size="sm" variant="secondary" @click="openManualPaymentModal">
            Registrar pago manual
          </AppButton>
        </div>
      </AppCard>

      <!-- Historial de producción -->
      <AppCard v-if="history.length > 0" class="mb-4">
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Historial de estados <InfoTooltip text="Todos los cambios de estado del pedido, con fecha y quién los hizo." /></h2>
        <div class="space-y-3">
          <div v-for="entry in history" :key="entry.id" class="flex items-start gap-3 text-sm">
            <div class="w-1.5 h-1.5 rounded-full bg-brand mt-1.5 shrink-0" />
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-3">
                <span class="text-fg font-medium">{{ ORDER_STATUS_LABELS[entry.new_status] }}</span>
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
        <!-- Dirección de envío — el cliente ya no la captura él mismo, el admin
             la escribe después de que se la da por WhatsApp. -->
        <AppCard v-if="!order.shipping_address" class="mb-4">
          <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Dirección de envío <InfoTooltip text="A dónde se manda el paquete. Se guarda a nombre del cliente." /></h2>
          <p class="text-xs text-line/70 mb-3">El cliente te da estos datos por WhatsApp.</p>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <AppInput v-model="addressForm.address_name" label="Nombre (ej: Casa)" tooltip="Un nombre para reconocer la dirección: Casa, Oficina, Trabajo." placeholder="Casa" />
            <AppInput v-model="addressForm.street" label="Calle" tooltip="La calle de entrega." placeholder="Av. Central" />
            <AppInput v-model="addressForm.external_number" label="Número exterior" tooltip="El número de la casa o edificio." placeholder="100" />
            <AppInput v-model="addressForm.internal_number" label="Número interior (opcional)" tooltip="Departamento, local o interior, si tiene." placeholder="4B" />
            <AppInput v-model="addressForm.neighborhood" label="Colonia" tooltip="La colonia de entrega." placeholder="Centro" />
            <AppInput v-model="addressForm.postal_code" label="Código postal" tooltip="5 dígitos. La paquetería lo pide para cotizar el envío." placeholder="29000" />
            <AppInput v-model="addressForm.city" label="Ciudad" tooltip="La ciudad de entrega." placeholder="Tuxtla Gutiérrez" />
            <AppInput v-model="addressForm.state" label="Estado" tooltip="El estado de entrega." placeholder="Chiapas" />
          </div>
          <AppInput v-model="addressForm.references" label="Referencias (opcional)" tooltip="Lo que ayude al repartidor a encontrar el lugar: entre qué calles, color de la casa." placeholder="Entre calles, color de casa, etc." class="mt-3" />
          <p v-if="addressError" class="text-danger text-xs mt-2">{{ addressError }}</p>
          <AppButton size="sm" class="mt-3" :loading="savingAddress" @click="handleSaveAddress">
            Guardar dirección
          </AppButton>
        </AppCard>

        <AppCard v-else class="mb-4">
          <h2 class="text-sm font-medium text-line mb-2">Dirección de envío</h2>
          <p class="text-sm text-line">
            {{ order.shipping_address.street }} {{ order.shipping_address.external_number }}<span v-if="order.shipping_address.internal_number">, int. {{ order.shipping_address.internal_number }}</span>,
            {{ order.shipping_address.neighborhood }}, {{ order.shipping_address.city }}, {{ order.shipping_address.state }}, CP {{ order.shipping_address.postal_code }}
          </p>
          <p v-if="order.shipping_address.references" class="text-xs text-line/70 mt-1">{{ order.shipping_address.references }}</p>
        </AppCard>

        <AppCard v-if="!order.shipment" class="mb-4">
          <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Registrar envío <InfoTooltip text="Cuando ya mandaste el paquete: con qué paquetería, el número de rastreo y lo que costó." /></h2>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <AppInput v-model="shipmentForm.carrier_name" label="Paquetería" tooltip="Con qué empresa mandas el paquete (FedEx, DHL, Estafeta…)." placeholder="Ej: FedEx, DHL" />
            <AppInput v-model="shipmentForm.tracking_number" label="Número de rastreo" tooltip="La guía que te da la paquetería, para seguir el paquete." placeholder="Ej: 123456789" />
            <AppInput v-model="shipmentForm.shipping_cost" label="Costo de envío (MXN)" type="number" placeholder="0" tooltip="Lo que te cobró la paquetería por este envío." />
          </div>
          <AppInput v-model="shipmentForm.shipping_notes" label="Notas (opcional)" placeholder="Instrucciones especiales" tooltip="Instrucciones especiales del envío, solo para ti." class="mt-3" />
          <AppButton size="sm" class="mt-3" :loading="creatingShipment" @click="handleCreateShipment">
            Registrar envío
          </AppButton>
        </AppCard>

        <AppCard v-else-if="!order.shipment.delivered_at" class="mb-4">
          <h2 class="text-sm font-medium text-line mb-2">Envío en camino</h2>
          <div class="text-sm space-y-1">
            <p v-if="order.shipment.carrier_name" class="text-line">
              Paquetería: <span class="text-fg">{{ order.shipment.carrier_name }}</span>
            </p>
            <p v-if="order.shipment.tracking_number" class="text-line">
              Rastreo: <span class="text-fg font-mono">{{ order.shipment.tracking_number }}</span>
            </p>
            <p class="text-line">
              Costo: <span class="text-fg">{{ formatMXN(order.shipment.shipping_cost) }}</span>
            </p>
          </div>
          <AppButton size="sm" class="mt-3" :loading="markingDelivered" @click="handleMarkDelivered">
            Marcar como entregado
          </AppButton>
        </AppCard>

        <AppCard v-else class="mb-4">
          <h2 class="text-sm font-medium text-line mb-2">Envío entregado</h2>
          <div class="text-sm space-y-1">
            <p v-if="order.shipment.carrier_name" class="text-line">
              Paquetería: <span class="text-fg">{{ order.shipment.carrier_name }}</span>
            </p>
            <p v-if="order.shipment.tracking_number" class="text-line">
              Rastreo: <span class="text-fg font-mono">{{ order.shipment.tracking_number }}</span>
            </p>
            <p class="text-line">
              Entregado: <span class="text-fg">{{ formatDate(order.shipment.delivered_at!) }}</span>
            </p>
          </div>
        </AppCard>
      </template>

      <!-- Reseña (el cliente ya no la deja él mismo, el admin la captura) -->
      <AppCard v-if="order.status === 'DELIVERED'" class="mb-4">
        <template v-if="review">
          <h2 class="text-sm font-medium text-line mb-2">Calificación del cliente</h2>
          <div class="flex items-center gap-1 mb-1">
            <span v-for="s in 5" :key="s" class="text-lg" :class="s <= review.rating ? 'text-yellow-500' : 'text-line/20'">★</span>
          </div>
          <p v-if="review.comment" class="text-sm text-line mt-1">{{ review.comment }}</p>
          <p class="text-xs text-line/70 mt-2">{{ formatDate(review.created_at) }}</p>
        </template>

        <template v-else>
          <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-1">Calificación del cliente <InfoTooltip text="Las estrellas y el comentario que te dio el cliente (por WhatsApp) después de entregarle." /></h2>
          <p class="text-xs text-line/70 mb-3">Captúrala aquí cuando el cliente te la dé por WhatsApp.</p>
          <div class="flex items-center gap-1 mb-3">
            <button
              v-for="s in 5"
              :key="s"
              type="button"
              class="text-2xl transition-colors"
              :class="s <= reviewRating ? 'text-yellow-500' : 'text-line/20 hover:text-yellow-700'"
              :aria-label="`Calificar con ${s} estrella${s > 1 ? 's' : ''}`"
              :aria-pressed="s <= reviewRating"
              @click="reviewRating = s"
            >★</button>
          </div>
          <label for="admin-review-comment" class="sr-only">Comentario (opcional)</label>
          <textarea
            id="admin-review-comment"
            v-model="reviewComment"
            rows="2"
            placeholder="Comentario del cliente (opcional)"
            class="w-full rounded-lg bg-surface border border-line/20 text-fg placeholder-line/50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand resize-none mb-3"
          />
          <AppButton size="sm" :loading="submittingReview" :disabled="reviewRating === 0" @click="handleSubmitReview">
            Guardar calificación
          </AppButton>
        </template>
      </AppCard>

      <!-- Notas internas (solo admin) -->
      <AppCard class="mb-4">
        <h2 class="flex items-center gap-1 text-sm font-medium text-line mb-3">Notas internas <InfoTooltip text="Apuntes solo para ti sobre este pedido. El cliente nunca los ve." /></h2>
        <div v-if="internalNotes.length > 0" class="space-y-3 mb-4">
          <div v-for="note in internalNotes" :key="note.id" class="text-sm border-l-2 border-line/20 pl-3">
            <p class="text-fg whitespace-pre-wrap">{{ note.content }}</p>
            <p class="text-line/70 text-xs mt-1">{{ note.created_by_name || 'Sistema' }} · {{ formatDateTime(note.created_at) }}</p>
          </div>
        </div>
        <p v-else class="text-line/70 text-xs mb-3">Sin notas internas.</p>
        <div class="flex flex-col sm:flex-row gap-2">
          <label for="internal-note" class="sr-only">Nota interna</label>
          <textarea
            id="internal-note"
            v-model="newNoteContent"
            rows="2"
            placeholder="Agregar nota interna..."
            class="flex-1 rounded-lg bg-surface border border-line/20 text-fg placeholder-line/50 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand focus:border-brand resize-none"
          />
          <div class="relative group/note self-end">
            <AppButton size="sm" :loading="addingNote" :disabled="!newNoteContent.trim()" @click="handleAddNote">
              Agregar
            </AppButton>
            <div v-if="!newNoteContent.trim()" class="sm:absolute sm:bottom-full sm:right-0 sm:mb-1 sm:w-44 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover/note:block sm:z-10">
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
        <AppButton variant="ghost" size="sm" class="text-danger hover:text-danger/80" @click="showDeleteModal = true">
          Eliminar pedido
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
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="admin-cancel-modal-title" class="text-lg font-semibold text-fg mb-2">Cancelar pedido</h2>
        <p class="text-xs text-line/70 mb-3">El cliente será notificado del motivo.</p>
        <AppInput v-model="cancelReason" label="Motivo" placeholder="Motivo de cancelación" tooltip="Por qué se cancela. Queda en el historial y se le avisa al cliente." />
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
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="admin-revert-modal-title" class="text-lg font-semibold text-fg mb-2">Revertir estado</h2>
        <p class="text-xs text-line/70 mb-3">El pedido regresará al estado anterior. Esto queda registrado en el historial.</p>
        <AppInput v-model="revertReason" label="Motivo" placeholder="¿Por qué reviertes el estado?" tooltip="Por qué regresas el pedido al estado anterior (por ejemplo, lo moviste por error). Queda en el historial." />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showRevertModal = false">Cancelar</AppButton>
          <div class="relative group/revert flex-1">
            <AppButton variant="secondary" class="w-full" :loading="reverting" :disabled="!revertReason.trim()" @click="handleRevert">Revertir</AppButton>
            <div v-if="!revertReason.trim()" class="sm:absolute sm:bottom-full sm:left-0 sm:mb-1 sm:w-48 text-xs bg-cream border border-line/20 text-line rounded-lg px-2 py-1.5 mt-1 sm:mt-0 sm:hidden sm:group-hover/revert:block sm:z-10">
              Escribe el motivo para continuar.
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal: eliminar pedido -->
    <div
      v-if="showDeleteModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="admin-delete-modal-title"
      @keydown.esc="showDeleteModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="admin-delete-modal-title" class="text-lg font-semibold text-fg mb-2">Eliminar pedido</h2>
        <p class="text-xs text-line/70 mb-3">
          El pedido dejará de aparecer en cualquier lista o reporte — úsalo para limpiar pedidos de
          prueba o creados por error. No se puede eliminar un pedido con pagos ya confirmados; para
          esos casos usa "Cancelar pedido" en su lugar.
        </p>
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showDeleteModal = false">Volver</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="deleting" @click="handleDelete">Eliminar</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: rechazar cotización -->
    <div
      v-if="showRejectQuoteModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="reject-quote-modal-title"
      @keydown.esc="showRejectQuoteModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-sm max-h-[90vh] overflow-y-auto">
        <h2 id="reject-quote-modal-title" class="text-lg font-semibold text-fg mb-3">Rechazar cotización</h2>
        <AppInput v-model="rejectQuoteReason" label="Motivo (opcional)" tooltip="Por qué el cliente rechazó la cotización. El pedido regresa a 'Recibido' para cotizarlo de nuevo." placeholder="¿Por qué el cliente la rechazó?" />
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showRejectQuoteModal = false">Cancelar</AppButton>
          <AppButton variant="danger" class="flex-1" :loading="rejectingQuote" @click="handleRejectQuote">Rechazar</AppButton>
        </div>
      </div>
    </div>

    <!-- Modal: registrar pago manual -->
    <div
      v-if="showManualPaymentModal"
      class="fixed inset-0 bg-black/60 flex items-center justify-center z-50 px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="manual-payment-modal-title"
      @keydown.esc="showManualPaymentModal = false"
    >
      <div class="bg-surface rounded-2xl border border-line/20 p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
        <h2 id="manual-payment-modal-title" class="text-lg font-semibold text-fg mb-2">Registrar pago manual</h2>
        <p class="text-xs text-line/70 mb-3">
          Úsalo cuando el cliente envió el comprobante por WhatsApp u otro canal externo, en vez de subirlo en la app.
        </p>

        <div v-if="otherPendingPayments.length > 0" class="mb-3 rounded-lg border border-brand/30 bg-brand/10 p-3 space-y-2">
          <p class="text-xs text-fg">
            Este cliente también tiene pago pendiente en:
          </p>
          <button
            v-for="p in otherPendingPayments"
            :key="p.id"
            type="button"
            class="w-full text-left text-xs rounded-lg border border-line/20 hover:border-brand px-2.5 py-1.5 transition-colors"
            @click="useOtherPendingPaymentNote(p)"
          >
            <span class="text-fg">{{ p.order_title }}</span>
            <span class="text-line/70"> — {{ formatMXN(p.amount) }} pendiente</span>
            <span class="block text-brand mt-0.5">¿Es la misma transferencia? Usar como referencia →</span>
          </button>
        </div>

        <div class="space-y-3">
          <div>
            <label for="adminorderdetail-tipo-de-pago" class="flex items-center gap-1 text-xs text-line mb-1">Tipo de pago <InfoTooltip text="Anticipo (la primera parte), saldo (lo que faltaba) o pago completo." /></label>
            <select id="adminorderdetail-tipo-de-pago" aria-label="Tipo de pago" v-model="manualPaymentForm.payment_type" class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand">
              <option value="DEPOSIT">Anticipo</option>
              <option value="BALANCE">Saldo</option>
              <option value="FULL_PAYMENT">Pago completo</option>
            </select>
          </div>
          <div>
            <label for="adminorderdetail-metodo-de-pago" class="flex items-center gap-1 text-xs text-line mb-1">Método de pago <InfoTooltip text="Cómo te pagó: transferencia o efectivo." /></label>
            <select id="adminorderdetail-metodo-de-pago" aria-label="Método de pago" v-model="manualPaymentForm.payment_method" class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg focus:outline-none focus:ring-1 focus:ring-brand">
              <option value="BANK_TRANSFER">Transferencia bancaria</option>
              <option value="CASH">Efectivo</option>
            </select>
          </div>
          <AppInput v-model="manualPaymentForm.amount" label="Monto (MXN)" tooltip="Cuánto pagó el cliente en este pago." type="number" placeholder="1000.00" />
          <div>
            <label for="adminorderdetail-notas-opcional" class="flex items-center gap-1 text-xs text-line mb-1">Notas (opcional) <InfoTooltip text="Algo que quieras recordar del pago, por ejemplo si fue una transferencia combinada con otro pedido." /></label>
            <textarea id="adminorderdetail-notas-opcional"
              v-model="manualPaymentForm.notes"
              rows="2"
              class="w-full bg-surface border border-line/20 rounded-lg px-3 py-2 text-sm text-fg placeholder-line/50 focus:outline-none focus:ring-1 focus:ring-brand"
              placeholder="Ej: cliente envió foto del comprobante por WhatsApp"
            />
          </div>
        </div>

        <p v-if="manualPaymentError" class="text-danger text-xs mt-2">{{ manualPaymentError }}</p>
        <div class="flex gap-2 mt-4">
          <AppButton variant="ghost" class="flex-1" @click="showManualPaymentModal = false">Cancelar</AppButton>
          <AppButton class="flex-1" :loading="savingManualPayment" @click="handleManualPayment">Registrar</AppButton>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AppCard from '@/components/ui/AppCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppAlert from '@/components/ui/AppAlert.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import StlViewer from '@/components/ui/StlViewer.vue'
import InfoTooltip from '@/components/ui/InfoTooltip.vue'
import ProfitPerHour from '@/components/ui/ProfitPerHour.vue'
import MinOrderNotice from '@/components/ui/MinOrderNotice.vue'
import MarketCeilingCheck from '@/components/ui/MarketCeilingCheck.vue'
import ClientTierPicker, { type ClientTierOption } from '@/components/ui/ClientTierPicker.vue'
import FinishLevelPicker, { finishMinutes } from '@/components/ui/FinishLevelPicker.vue'
import QuotePiecesEditor, { type PieceDraft } from '@/components/ui/QuotePiecesEditor.vue'
import { piecesToItems, hoursToDhm } from '@/utils/quoteItems'
import { openWhatsAppWeb } from '@/utils/whatsapp'
import { IconSearch, IconLink, IconPaperclip, IconUsers, IconXMark, IconDocumentText, IconCheck, IconCurrencyDollar } from '@/components/ui/icons'
import CostDonut from '@/components/ui/CostDonut.vue'
import { quoteCostSegments } from '@/utils/costSegments'
import {
  getAdminOrder, updateOrderStatus, cancelOrderAdmin, revertOrderStatus, deleteOrderAdmin,
  createQuote, calculateQuote, createShipment, setShippingAddress, markDelivered, expireQuote, listPrinters,
  listInternalNotes, createInternalNote, listLaborTaskTypes, getBusinessConfig, listClientTiers,
  manualPayment, getOtherPendingPayments,
} from '../services/adminService'
import type { InternalNote, OtherPendingPayment } from '../services/adminService'
import { listProductionHistory, listOrderFiles, getReview, createReview } from '@/modules/orders/services/orderService'
import { downloadQuotePDF, acceptQuote, rejectQuote } from '@/modules/quotes/services/quoteService'
import { formatMXN, formatDate, formatDateTime, trimDecimal, parseHistoryNote, fileBaseName, quotePdfFilename, ORDER_STATUS_LABELS, PAYMENT_STATUS_LABELS, PRIORITY_LABELS, REQUEST_TYPE_LABELS, DELIVERY_METHOD_LABELS } from '@/utils/formatters'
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
  finish_level: 0,
  profit_margin_percentage: '200',
  labor_hourly_rate: '0',
  labor_unit: 'min' as 'min' | 'hrs',
  labor_minutes: {} as Record<string, string>,
  extra_workers: [] as { name: string; hourly_rate: string; minutes: string }[],
  items: [] as PieceDraft[],
})
const printers = ref<Printer[]>([])
const laborTaskTypes = ref<LaborTaskType[]>([])
const creatingShipment = ref(false)
const markingDelivered = ref(false)
const shipmentForm = ref({ carrier_name: '', tracking_number: '', shipping_cost: '0', shipping_notes: '' })
const addressForm = ref({
  address_name: '', street: '', external_number: '', internal_number: '',
  neighborhood: '', postal_code: '', city: '', state: '', references: '',
})
const savingAddress = ref(false)
const addressError = ref('')
const downloadingPDF = ref(false)
const downloadingClientPDF = ref(false)
const expiringQuote = ref(false)
const acceptingQuote = ref(false)
const acceptDiscountCode = ref('')
const showRejectQuoteModal = ref(false)
const rejectQuoteReason = ref('')
const rejectingQuote = ref(false)
const showRevertModal = ref(false)
const revertReason = ref('')
const reverting = ref(false)
const showDeleteModal = ref(false)
const deleting = ref(false)
const internalNotes = ref<InternalNote[]>([])
const review = ref<{ id: string; rating: number; comment: string; created_at: string } | null>(null)
const reviewRating = ref(0)
const reviewComment = ref('')
const submittingReview = ref(false)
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

const showManualPaymentModal = ref(false)
const savingManualPayment = ref(false)
const manualPaymentError = ref('')
const otherPendingPayments = ref<OtherPendingPayment[]>([])
const manualPaymentForm = ref({
  payment_type: 'DEPOSIT',
  payment_method: 'BANK_TRANSFER',
  amount: '',
  notes: '',
})

async function openManualPaymentModal() {
  manualPaymentForm.value = { payment_type: 'DEPOSIT', payment_method: 'BANK_TRANSFER', amount: '', notes: '' }
  manualPaymentError.value = ''
  otherPendingPayments.value = []
  showManualPaymentModal.value = true
  try {
    otherPendingPayments.value = await getOtherPendingPayments(orderId)
  } catch {
    // La sugerencia es solo una ayuda — si falla, el formulario sigue usable sin ella.
  }
}

function useOtherPendingPaymentNote(p: OtherPendingPayment) {
  manualPaymentForm.value.notes = `Transferencia combinada con pedido "${p.order_title}" (${formatMXN(p.amount)} pendiente ahí).`
}

async function handleManualPayment() {
  if (savingManualPayment.value) return
  manualPaymentError.value = ''
  if (!manualPaymentForm.value.amount || Number(manualPaymentForm.value.amount) <= 0) {
    manualPaymentError.value = 'El monto debe ser mayor a 0.'
    return
  }
  savingManualPayment.value = true
  try {
    await manualPayment(orderId, {
      payment_type: manualPaymentForm.value.payment_type,
      payment_method: manualPaymentForm.value.payment_method,
      amount: manualPaymentForm.value.amount,
      notes: manualPaymentForm.value.notes,
    })
    showManualPaymentModal.value = false
    toast.show('Pago registrado.')
    await reload()
  } catch (err: any) {
    manualPaymentError.value = extractErrorMessage(err, 'Error al registrar el pago')
  } finally {
    savingManualPayment.value = false
  }
}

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

  if (orderData.status === 'DELIVERED') {
    try {
      review.value = await getReview(orderId)
    } catch {
      review.value = null
    }
  }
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
    const [printersData, taskTypesData, businessConfig, tiersData] = await Promise.all([
      listPrinters(true),
      listLaborTaskTypes(true),
      getBusinessConfig(),
      listClientTiers(),
    ])
    printers.value = printersData
    laborTaskTypes.value = taskTypesData
    quoteForm.value.labor_hourly_rate = trimDecimal(businessConfig.labor_cost_per_hour)
    clientTiers.value = tiersData.filter((t) => t.is_active).map((t) => ({ name: t.name, margin: trimDecimal(t.margin_percentage) }))
    // Arranca en el primer tipo (el de arriba en Configuración); sin tipos, en el margen default.
    quoteForm.value.profit_margin_percentage = String(clientTiers.value[0]?.margin ?? trimDecimal(businessConfig.profit_margin_percentage))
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

async function handleDelete() {
  deleting.value = true
  try {
    await deleteOrderAdmin(orderId)
    showDeleteModal.value = false
    toast.show('Pedido eliminado.', 'info')
    router.push('/admin/orders')
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al eliminar el pedido')
    showDeleteModal.value = false
  } finally {
    deleting.value = false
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

function quotePayload() {
  return {
    weight_grams: quoteForm.value.weight_grams,
    print_time_hours: printTimeHours.value,
    shipping_cost: quoteForm.value.shipping_cost,
    priority: order.value?.priority ?? 'NORMAL',
    full_payment_selected: false,
    printer_id: quoteForm.value.printer_id || null,
    finish_level: quoteForm.value.finish_level,
    labor_entries: laborEntries.value,
    profit_margin_percentage: quoteForm.value.profit_margin_percentage,
  }
}

// Cálculo en vivo: se recalcula solo, con una pausa corta, cada vez que cambia algo
// que afecta el precio. Solo corre con datos válidos para no mostrar errores a medio llenar.
const canCalculate = computed(() => {
  const f = quoteForm.value
  const negativeMinutes = Object.values(f.labor_minutes).some(v => Number(v) < 0)
  const negativeWorker = f.extra_workers.some(w => Number(w.hourly_rate) < 0 || Number(w.minutes) < 0)
  const nonNegative = [
    f.print_time_days, f.print_time_hrs, f.print_time_mins,
    f.shipping_cost, f.labor_hourly_rate, f.profit_margin_percentage,
  ].every(v => Number(v) >= 0)
  return Number(f.weight_grams) > 0 && Number(printTimeHours.value) > 0 && nonNegative && !negativeMinutes && !negativeWorker
})

let calcTimer: ReturnType<typeof setTimeout> | undefined
let calcSeq = 0 // descarta respuestas viejas si el usuario siguió escribiendo

async function calculateLive() {
  const seq = ++calcSeq
  try {
    const result = await calculateQuote(quotePayload())
    if (seq !== calcSeq) return
    quotePreview.value = result
    errorMessage.value = ''
  } catch (err: any) {
    if (seq !== calcSeq) return
    errorMessage.value = extractErrorMessage(err, 'Error al calcular')
  } finally {
    if (seq === calcSeq) calculating.value = false
  }
}

watch(
  () => JSON.stringify(quotePayload()),
  () => {
    clearTimeout(calcTimer)
    calcSeq++ // invalida cualquier respuesta en camino: el formulario ya cambió
    if (!canCalculate.value) {
      calculating.value = false
      quotePreview.value = null
      return
    }
    // "Actualizando" desde ya: así no se puede crear la cotización con un precio desfasado.
    calculating.value = true
    calcTimer = setTimeout(calculateLive, 400)
  },
)

onBeforeUnmount(() => clearTimeout(calcTimer))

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
      finish_level: quoteForm.value.finish_level,
      labor_entries: laborEntries.value,
      profit_margin_percentage: quoteForm.value.profit_margin_percentage,
      items: piecesToItems(quoteForm.value.items),
    })
    toast.show('Cotización creada. Envíasela al cliente con el botón de WhatsApp.')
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
      finish_level: 0,
      profit_margin_percentage: defaultMargin,
      labor_hourly_rate: defaultRate,
      labor_unit: 'min',
      labor_minutes: {},
      extra_workers: [],
      items: [],
    }
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al crear la cotización')
  } finally {
    creatingQuote.value = false
  }
}

async function handleSaveAddress() {
  if (savingAddress.value) return
  addressError.value = ''
  if (!addressForm.value.address_name.trim() || !addressForm.value.street.trim() || !addressForm.value.external_number.trim()
    || !addressForm.value.neighborhood.trim() || !addressForm.value.postal_code.trim() || !addressForm.value.city.trim() || !addressForm.value.state.trim()) {
    addressError.value = 'Faltan campos obligatorios.'
    return
  }
  savingAddress.value = true
  try {
    await setShippingAddress(orderId, addressForm.value)
    toast.show('Dirección guardada.')
    await reload()
  } catch (err: any) {
    addressError.value = extractErrorMessage(err, 'Error al guardar la dirección')
  } finally {
    savingAddress.value = false
  }
}

async function handleCreateShipment() {
  if (creatingShipment.value) return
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

// "Cotización Tonko - Bandeja - Soana Reyes - 20 nov 2026.pdf"; la copia interna lleva "(interna)".
// Regla de nombres del negocio: AAAA-MM-DD_Cliente_Proyecto (fecha de la cotización).
const fileBase = computed(() => {
  if (!order.value || !activeQuote.value) return ''
  const customer = [order.value.customer_first_name, order.value.customer_last_name].filter(Boolean).join(' ')
  return fileBaseName(activeQuote.value.created_at, customer, order.value.title)
})

function quoteFilename(internal = false): string {
  return quotePdfFilename(fileBase.value, { version: activeQuote.value?.version, internal })
}

async function copyFileBase() {
  try {
    await navigator.clipboard.writeText(fileBase.value)
    toast.show('Nombre copiado. Úsalo para tus archivos .3mf y .gcode de este trabajo.')
  } catch {
    toast.show('No se pudo copiar; selecciónalo y cópialo a mano.', 'error')
  }
}

async function handleDownloadPDF() {
  if (!activeQuote.value) return
  downloadingPDF.value = true
  try {
    await downloadQuotePDF(activeQuote.value.id, quoteFilename(true))
  } catch {
    errorMessage.value = 'Error al descargar el PDF. Intenta de nuevo.'
  } finally {
    downloadingPDF.value = false
  }
}

async function handleDownloadClientPDF() {
  if (!activeQuote.value) return
  downloadingClientPDF.value = true
  try {
    await downloadQuotePDF(activeQuote.value.id, quoteFilename(), 'client')
  } catch {
    errorMessage.value = 'Error al descargar el PDF. Intenta de nuevo.'
  } finally {
    downloadingClientPDF.value = false
  }
}

// Llena peso y tiempo con lo que trae el .gcode.3mf (todas las placas sumadas).
const sliceColorCount = ref(0)
const clientTiers = ref<ClientTierOption[]>([])
function fillFromSlice({ grams, hours, colors, supports, supportPieces }: { grams: number; hours: number; colors: string[]; supports: boolean; supportPieces: number }) {
  sliceColorCount.value = colors.length
  sliceSupportPieces.value = supportPieces
  // Con soportes, el acabado mínimo es Básico (incluye quitarlos): Crudo no cobraría ese tiempo.
  if (supports && quoteForm.value.finish_level < 1) quoteForm.value.finish_level = 1
  else if (supports) prefillFinishMinutes(quoteForm.value.finish_level)
  const t = hoursToDhm(hours)
  quoteForm.value.weight_grams = String(Math.round(grams * 100) / 100)
  quoteForm.value.print_time_days = t.days
  quoteForm.value.print_time_hrs = t.hrs
  quoteForm.value.print_time_mins = t.mins
}

// Abre el chat del cliente con el mensaje listo y descarga la copia cliente del PDF para
// arrastrarla al chat. La pestaña se abre antes de la descarga: si se abre después de un
// await, el navegador la bloquea como ventana emergente.
async function handleSendWhatsApp() {
  if (!order.value?.customer_phone || !activeQuote.value) return
  const name = order.value.customer_first_name || ''
  const message =
    `Hola${name ? ` ${name}` : ''}, te comparto la cotización de «${order.value.title}». ` +
    `Total: ${formatMXN(activeQuote.value.total_price)}. Te mando el PDF aquí mismo; ahí vienen las opciones de pago y los datos para transferir.`
  openWhatsAppWeb(order.value.customer_phone, message)
  await handleDownloadClientPDF()
}

async function handleSubmitReview() {
  if (submittingReview.value || reviewRating.value === 0) return
  submittingReview.value = true
  errorMessage.value = ''
  try {
    await createReview(orderId, reviewRating.value, reviewComment.value)
    review.value = await getReview(orderId)
    toast.show('Calificación guardada.')
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al guardar la calificación')
  } finally {
    submittingReview.value = false
  }
}

async function handleAddNote() {
  if (addingNote.value) return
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

async function handleAcceptQuote(option: 'DEPOSIT' | 'FULL_PAYMENT') {
  if (acceptingQuote.value || !activeQuote.value) return
  acceptingQuote.value = true
  errorMessage.value = ''
  try {
    await acceptQuote(activeQuote.value.id, option, acceptDiscountCode.value.trim())
    acceptDiscountCode.value = ''
    toast.show('Cotización aceptada a nombre del cliente.')
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al aceptar la cotización')
  } finally {
    acceptingQuote.value = false
  }
}

async function handleRejectQuote() {
  if (rejectingQuote.value || !activeQuote.value) return
  rejectingQuote.value = true
  try {
    await rejectQuote(activeQuote.value.id, rejectQuoteReason.value)
    showRejectQuoteModal.value = false
    rejectQuoteReason.value = ''
    toast.show('Cotización rechazada.', 'info')
    await reload()
  } catch (err: any) {
    errorMessage.value = extractErrorMessage(err, 'Error al rechazar la cotización')
  } finally {
    rejectingQuote.value = false
  }
}
// Al cambiar el nivel de acabado, precarga los minutos de "Post-procesado" con el tiempo típico
// del nivel; el admin los puede corregir a mano (pieza grande = más tiempo).
// Piezas con soportes del último .gcode.3mf leído: suben los minutos sugeridos.
const sliceSupportPieces = ref(0)
watch(() => quoteForm.value.finish_level, (level) => prefillFinishMinutes(level))
function prefillFinishMinutes(level: number) {
  const task = laborTaskTypes.value.find((t) => /post/i.test(t.name))
  if (!task) return
  const minutes = finishMinutes(level, sliceSupportPieces.value)
  quoteForm.value.labor_minutes[task.id] = String(quoteForm.value.labor_unit === 'hrs' ? Number((minutes / 60).toFixed(2)) : minutes)
}

</script>
