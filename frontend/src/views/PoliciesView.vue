<template>
  <main class="min-h-screen bg-cream py-10 px-4 sm:px-6 lg:px-10">
    <div class="w-full">
      <RouterLink to="/" class="text-sm text-line hover:text-fg flex items-center gap-1 mb-6 w-fit">
        ← Volver al inicio
      </RouterLink>

      <h1 class="text-2xl font-semibold text-fg mb-1">Políticas y restricciones</h1>
      <p class="text-sm text-line/70 mb-8">Tonko · Tuxtla Gutiérrez, Chiapas</p>

      <div class="text-sm text-line leading-relaxed lg:columns-2 gap-10 *:mb-6 *:break-inside-avoid">
        <section>
          <h2 class="text-fg font-medium mb-1">Precios y cotizaciones</h2>
          <p>
            Los precios y tarifas de material, energía y mano de obra están sujetos a cambio sin previo aviso,
            ya que dependen de factores fuera de nuestro control (costo del filamento/resina, tarifa eléctrica
            de CFE, etc.). Una cotización ya emitida tiene una vigencia de 7 días a partir de su fecha de
            emisión — pasado ese plazo, el precio debe confirmarse de nuevo.
          </p>
        </section>

        <section>
          <h2 class="text-fg font-medium mb-1">Tiempos de producción</h2>
          <p>
            Los tiempos de impresión y entrega son estimados, no garantizados. Pueden variar por la
            complejidad de la pieza, fallas de impresión, disponibilidad de material o volumen de pedidos
            en proceso.
          </p>
        </section>

        <section>
          <h2 class="text-fg font-medium mb-1">Archivos y modelos proporcionados por el cliente</h2>
          <p>
            El cliente es responsable de la precisión de los archivos, medidas y modelos que proporciona
            (STL, enlaces a modelos, referencias). Tonko no se hace responsable por errores de
            diseño, escala o formato presentes en archivos entregados por el cliente.
          </p>
        </section>

        <section>
          <h2 class="text-fg font-medium mb-1">Variación de color y acabado</h2>
          <p>
            El color final de la pieza impresa puede variar ligeramente respecto a lo mostrado en pantalla,
            según el lote de filamento/resina disponible al momento de imprimir.
          </p>
        </section>

        <section>
          <h2 class="text-fg font-medium mb-1">Anticipos y cancelaciones</h2>
          <p>
            El anticipo debe confirmarse dentro de las 72 horas siguientes a la aceptación de la cotización;
            de lo contrario el pedido se cancela automáticamente. El porcentaje de reembolso en caso de
            cancelación depende de la etapa de producción en la que se encuentre el pedido al momento de
            solicitarla:
          </p>
          <table class="w-full mt-3 text-xs border border-line/20 rounded-lg overflow-hidden">
            <thead>
              <tr class="bg-surface text-line/70">
                <th class="text-left px-3 py-2 font-medium">Etapa del pedido</th>
                <th class="text-right px-3 py-2 font-medium">Reembolso</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-line/10">
              <tr><td class="px-3 py-2">Antes de laminar el archivo</td><td class="px-3 py-2 text-right">100%</td></tr>
              <tr><td class="px-3 py-2">Después de laminar, antes de imprimir</td><td class="px-3 py-2 text-right">70%</td></tr>
              <tr><td class="px-3 py-2">Durante la impresión</td><td class="px-3 py-2 text-right">0%</td></tr>
              <tr><td class="px-3 py-2">Pedido ya terminado</td><td class="px-3 py-2 text-right">0%</td></tr>
              <tr><td class="px-3 py-2">Cancelación automática por falta de anticipo</td><td class="px-3 py-2 text-right">100%</td></tr>
            </tbody>
          </table>
        </section>

        <section>
          <h2 class="text-fg font-medium mb-1">Contenido de los pedidos</h2>
          <p>
            Tonko se reserva el derecho de rechazar cualquier pedido cuyo contenido sea ilegal,
            infrinja derechos de autor o de propiedad intelectual de terceros, o resulte inapropiado.
          </p>
        </section>

        <p class="text-xs text-line/70 pt-4 border-t border-line/10">
          Estas políticas pueden actualizarse sin previo aviso. Última actualización: septiembre 2026.
        </p>
      </div>
    </div>
  </main>
</template>

<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>
