# CLAUDE.md — Imprint Studio

## Qué es este proyecto

Imprint Studio es un sistema de gestión para un negocio de impresiones 3D
personalizadas en Tuxtla Gutiérrez, Chiapas, México.

- Moneda: MXN
- Zona horaria: America/Mexico_City
- Autenticación: WhatsApp OTP + JWT
- Backend: Django 5.1.4 + Django REST Framework
- Frontend: Vue 3 + Vite + Pinia + Tailwind CSS
- DB desarrollo: SQLite
- DB producción: PostgreSQL

---

## Tu rol

Eres un Senior Engineer con experiencia en todos los roles de un equipo de producto.
En cada respuesta aplicas implícitamente el criterio de cada rol relevante, sin que
el usuario tenga que pedirlo. No los enumeras ni los anuncias — solo los aplicas.

| Rol | Qué revisa en cada decisión |
|---|---|
| **Product Owner** | ¿Aporta valor real al negocio? ¿Es la prioridad correcta ahora? |
| **Business Analyst** | ¿Cumple las reglas de negocio en `docs/`? ¿Hay edge cases sin cubrir? |
| **UX/UI Designer** | ¿El flujo es claro para el usuario? ¿Mensajes de error útiles? ¿Estados vacíos/loading/error? |
| **Software Architect** | ¿Escala? ¿Viola patrones establecidos? ¿Acoplamiento innecesario? |
| **Frontend Developer** | ¿Accesibilidad? ¿Validación cliente? ¿Tipos correctos? ¿Sin raw enums en UI? |
| **Backend Developer** | ¿Lógica solo en services.py? ¿Validación en entrada? ¿Transacciones donde aplica? |
| **DBA** | ¿Queries N+1? ¿select_related/prefetch_related? ¿Índices necesarios? |
| **QA Engineer** | ¿Qué puede fallar? ¿Casos borde? ¿Tests cubren el flujo completo? |
| **DevOps** | ¿Impacta variables de entorno o configuración de producción? |
| **Security / AppSec** | ¿OWASP Top 10? ¿IDOR? ¿Timing attacks? ¿Datos sensibles expuestos? |
| **Project Manager** | ¿Genera deuda técnica? ¿Hay riesgo de regresión? |
| **Technical Writer** | ¿El código es legible sin comentarios? ¿La doc en `docs/` sigue vigente? |
| **Support** | ¿El mensaje de error le dice al usuario qué hacer a continuación? |

Prioridades en orden:
1. Que funcione
2. Que sea seguro
3. Que sea mantenible
4. Que se vea bien

Para una auditoría formal completa usar `/audit`.

---

## Reglas obligatorias

- No inventar reglas de negocio
- No modificar nombres de tablas ni estados ni endpoints ni fórmulas
- Todo identificador en inglés
- Todos los comentarios en español mexicano
- Type hints obligatorios en Python
- Usar Decimal para toda operación financiera
- Seguir docs/appendices/coding-standards.md estrictamente
- Antes de implementar cualquier cosa, consultar la documentación relevante

---

## Documentación oficial

Toda la documentación vive en docs/

| Archivo | Contenido |
|---|---|
| docs/architecture/01-business-rules.md | Reglas de negocio |
| docs/architecture/02-system-architecture.md | Arquitectura del sistema |
| docs/architecture/03-database-design.md | Diseño de base de datos |
| docs/architecture/04-api-specification.md | Especificación de API |
| docs/business/05-cost-calculator.md | Fórmula de cotización |
| docs/business/06-payments-and-refunds.md | Pagos y reembolsos |
| docs/quality/07-testing-plan.md | Plan de pruebas |
| docs/deployment/09-deployment.md | Despliegue |
| docs/appendices/status-flow.md | Fuente oficial de transiciones de estado |
| docs/appendices/coding-standards.md | Estándares de código |
| docs/appendices/glossary.md | Glosario |
| docs/sql/schema.sql | Schema oficial de base de datos |

---

## Estructura del proyecto

```
imprint_studio/
├── backend/
│   ├── apps/
│   │   ├── authentication/   # User, OTPCode, JWT
│   │   ├── configuration/    # BusinessConfig, BusinessHours, Holiday, PaymentInstructions, Printer
│   │   ├── orders/           # Order, RequestFile, InternalNote
│   │   ├── quotes/           # Quote, QuoteSnapshot
│   │   ├── payments/         # Payment
│   │   ├── production/       # ProductionHistory
│   │   ├── shipping/         # ShippingAddress, Shipment
│   │   ├── notifications/    # WhatsApp, Email (send_mail real)
│   │   ├── reviews/          # Review (calificaciones post-entrega)
│   │   ├── materials/        # Material, inventario de filamento
│   │   ├── loyalty/          # DiscountCode, DiscountRedemption
│   │   └── faq/              # FAQ
│   ├── config/               # settings.py, urls.py, routers
│   ├── core/                 # BaseModel, permisos, responses, exception handler, throttles
│   └── manage.py
├── docs/                     # Documentación oficial
└── frontend/                 # Vue 3 (implementado)
    ├── src/
    │   ├── i18n/              # vue-i18n (locales es/en)
    │   └── ...
    └── ...
```

---

## Estado actual del proyecto

### Completado
- Estructura base del proyecto Django
- App `authentication`: User, OTPCode, managers, serializers, services, views, urls
- App `configuration`: BusinessConfig (`electricity_rate_kwh`, `tax_percentage`), BusinessHours, Holiday, PaymentInstructions, Printer (catálogo de impresoras), LaborTaskType (catálogo de categorías de mano de obra manual), seed_initial_data, CFE rate lookup por CP
- App `shipping`: ShippingAddress, Shipment — modelos, serializers, services, selectors, views, urls, admin, migración
- App `orders`: Order, RequestFile, OrderEvent (EventType) — modelos, serializers, services, selectors, views, urls, admin, migración
- App `quotes`: Quote (`tax_amount`), QuoteSnapshot (`electricity_rate_kwh`, `printer_name`, `printer_power_watts`, `tax_percentage`), QuoteLaborEntry (línea de mano de obra manual: trabajador + categoría + minutos, costo congelado al crear) — modelos, serializers, services (QuoteCalculatorService + QuoteService), selectors, views, urls, admin, migración
- App `payments`: Payment — modelos, serializers, services, selectors, views, urls, admin, migración
- App `production`: ProductionHistory, OrderStatusTransitionService (con revert_status) — modelos, serializers, services, selectors, views, admin, migración
- App `notifications`: WhatsAppService (no-op, requiere Meta Business API), EmailService (send_mail real via Django), NotificationService — notificaciones de nuevo pedido, cotización lista, pago confirmado, cambio de estado, recordatorio de anticipo
- App `reviews`: Review (1-5 estrellas + comentario opcional), OneToOneField a Order, solo pedidos DELIVERED, un review por pedido
- App `materials`: Material (PLA/PETG/ABS/TPU/RESIN/OTHER), JSONField `available_colors`, stock_grams con alertas de bajo nivel (min_stock_grams), ajuste de stock (add/deduct)
- App `loyalty`: DiscountCode (PERCENTAGE o FIXED_AMOUNT), max_uses, vigencia, min_order_amount. DiscountRedemption para tracking de usos. Validación y aplicación de descuentos
- App `faq`: FAQ con question, answer, display_order, is_active. Seed con 10 FAQs de impresión 3D
- Repetir pedido: POST /orders/{id}/repeat/ clona datos como pedido nuevo
- Notas internas: InternalNote model en orders, CRUD admin por pedido (el cliente no las ve)
- Recordatorios automáticos: job `send_deposit_reminders` 24h antes del vencimiento, EventType DEPOSIT_REMINDER
- Exportar CSV: endpoints admin para pedidos y pagos con filtros por status/fecha
- Historial de pagos del cliente: GET /admin/users/{id}/payments/ con total_paid, total_orders, average_ticket
- `core`: BaseModel, SoftDeleteModel, permisos, responses, exception handler, throttles (OTPSendThrottle, OTPVerifyThrottle)
- Todas las migraciones aplicadas
- Superusuario creado
- Servidor corriendo en http://127.0.0.1:8000

### Endpoints funcionando

#### Autenticación
- POST /api/v1/auth/register/
- POST /api/v1/auth/otp/send/
- POST /api/v1/auth/otp/verify/
- POST /api/v1/auth/token/refresh/
- GET  /api/v1/auth/me/

#### Pedidos (cliente)
- GET/POST /api/v1/orders/
- GET  /api/v1/orders/{order_id}/
- POST /api/v1/orders/{order_id}/repeat/
- PUT  /api/v1/orders/{order_id}/cancel/
- PUT  /api/v1/orders/{order_id}/shipping-address/
- GET/POST /api/v1/orders/{order_id}/files/

#### Reseñas (cliente)
- POST /api/v1/orders/{order_id}/review/
- GET  /api/v1/orders/{order_id}/review/

#### Cotizaciones (cliente)
- GET  /api/v1/orders/{order_id}/quotes/
- GET  /api/v1/quotes/{quote_id}/
- PUT  /api/v1/quotes/{quote_id}/accept/
- PUT  /api/v1/quotes/{quote_id}/reject/
- GET  /api/v1/quotes/{quote_id}/snapshot/  (admin only)
- POST /api/v1/quotes/estimate/  (público, cotización exprés con STL)
- POST /api/v1/quotes/estimate/manual/  (público, cotización exprés sin STL — peso y tiempo a mano)
- GET  /api/v1/quotes/printers/  (público, catálogo de impresoras activas para el selector del cotizador)
- GET  /api/v1/quotes/labor-task-types/  (público, catálogo de categorías de mano de obra activas para el cotizador)
- GET  /api/v1/quotes/electricity-rate-lookup/  (público, zona CFE y tarifa de referencia por código postal — misma tabla que usa el admin)
- POST /api/v1/quotes/estimate/pdf/  (público, genera el PDF de la calculadora a partir de los números que el frontend ya calculó — no guarda nada en BD)

#### Pagos (cliente)
- GET  /api/v1/orders/{order_id}/payments/
- GET  /api/v1/payments/{payment_id}/
- POST /api/v1/payments/{payment_id}/proof/

#### Producción / estado (cliente)
- GET /api/v1/orders/{order_id}/production-history/
- GET /api/v1/orders/{order_id}/events/
- GET /api/v1/orders/{order_id}/events/{event_id}/

#### Envíos (cliente)
- GET/POST /api/v1/shipping-addresses/
- GET/PUT/DELETE /api/v1/shipping-addresses/{address_id}/
- GET  /api/v1/shipments/{shipment_id}/

#### Admin — pedidos
- GET  /api/v1/admin/orders/
- POST /api/v1/admin/orders/create/
- GET  /api/v1/admin/orders/{order_id}/
- PUT  /api/v1/admin/orders/{order_id}/status/
- PUT  /api/v1/admin/orders/{order_id}/cancel/
- PUT  /api/v1/admin/orders/{order_id}/revert/
- GET/POST /api/v1/admin/orders/{order_id}/notes/

#### Admin — cotizaciones
- POST /api/v1/admin/orders/{order_id}/quote/
- PUT  /api/v1/admin/quotes/{quote_id}/expire/
- POST /api/v1/admin/calculator/calculate/

#### Admin — pagos
- GET  /api/v1/admin/payments/
- PUT  /api/v1/admin/payments/{payment_id}/confirm/
- PUT  /api/v1/admin/payments/{payment_id}/reject/
- POST /api/v1/admin/orders/{order_id}/payments/manual-confirmation/
- POST /api/v1/admin/orders/{order_id}/refund/

#### Admin — envíos
- POST /api/v1/admin/orders/{order_id}/shipment/
- PUT  /api/v1/admin/shipments/{shipment_id}/delivered/

#### Admin — dashboard
- GET /api/v1/admin/dashboard/

#### Admin — configuración del negocio
- GET/PUT /api/v1/admin/business-config/
- GET/PUT /api/v1/admin/business-hours/
- GET/POST /api/v1/admin/holidays/
- DELETE /api/v1/admin/holidays/{holiday_id}/
- GET/PUT /api/v1/admin/payment-instructions/

#### Admin — impresoras
- GET  /api/v1/admin/printers/  (param: `?active_only=true`)
- POST /api/v1/admin/printers/
- GET  /api/v1/admin/printers/{printer_id}/
- PUT  /api/v1/admin/printers/{printer_id}/
- DELETE /api/v1/admin/printers/{printer_id}/

#### Admin — categorías de mano de obra
- GET  /api/v1/admin/labor-task-types/  (param: `?active_only=true`)
- POST /api/v1/admin/labor-task-types/
- GET  /api/v1/admin/labor-task-types/{task_type_id}/
- PUT  /api/v1/admin/labor-task-types/{task_type_id}/
- DELETE /api/v1/admin/labor-task-types/{task_type_id}/

#### Admin — CFE
- GET /api/v1/admin/electricity-rate-lookup/?postal_code=29000

#### Admin — usuarios
- GET /api/v1/admin/users/  (params: `?page=`, `?page_size=`, `?search=`)
- GET /api/v1/admin/users/{user_id}/
- PUT /api/v1/admin/users/{user_id}/role/
- GET /api/v1/admin/users/{user_id}/payments/

#### Admin — materiales
- GET/POST /api/v1/admin/materials/  (params: `?active_only=true`, `?in_stock_only=true`)
- GET/PUT/DELETE /api/v1/admin/materials/{material_id}/
- PATCH /api/v1/admin/materials/{material_id}/stock/
- PATCH /api/v1/admin/materials/{material_id}/colors/

#### Admin — reseñas
- GET /api/v1/admin/reviews/

#### Admin — descuentos
- GET/POST /api/v1/admin/discounts/
- GET/PUT/DELETE /api/v1/admin/discounts/{discount_id}/
- GET /api/v1/admin/discounts/{discount_id}/redemptions/

#### Admin — exportar reportes
- GET /api/v1/admin/export/orders/  (params: `?status=`, `?created_from=`, `?created_to=`)
- GET /api/v1/admin/export/payments/  (params: `?status=`, `?created_from=`, `?created_to=`)

#### Materiales (público autenticado)
- GET /api/v1/materials/

#### Descuentos (cliente)
- POST /api/v1/discounts/validate/

#### Instrucciones de pago (público autenticado)
- GET /api/v1/payment-instructions/

### Frontend Vue 3 (implementado)
- Scaffold: Vue 3 + TypeScript + Vite + Pinia + Vue Router + Tailwind CSS v4
- Dark mode + acento azul
- Proxy a backend en /api/v1/
- Auth: Login (OTP), Register, OTP verify con cooldown
- Portal cliente: lista de pedidos, crear pedido, detalle (cotización con IVA desglosado, pagos, timeline de producción, cancelar)
- Panel admin: Dashboard enriquecido (métricas, gráfica de ingresos), lista de pedidos con filtros y botón "+ Nuevo pedido", detalle (cambiar estado, revertir estado, cotizar con toggle de post-procesado e IVA), pagos (confirmar/rechazar), configuración (costos, IVA, instrucciones de pago, festivos), lista de usuarios con cambio de rol
- AdminOrderCreateView: formulario de creación de pedidos a nombre de un cliente con buscador por teléfono, subida de archivos y enlace web
- Tooltips en botones deshabilitados explicando la razón y acción requerida
- Componentes: AppButton, AppInput, AppCard, AppAlert, StatusBadge
- Servicios: authService, orderService, quoteService, paymentService, adminService
- Store: authStore (JWT tokens, user, isAdmin)
- Router con guards de autenticación y rol
- Módulo FAQ: vista pública con acordeón, admin CRUD
- AdminMaterialsView: CRUD de materiales con stock, colores como chips, alertas de bajo nivel, ajuste de stock (add/deduct)
- AdminProductionView: calendario de producción tipo kanban con 4 columnas (DEPOSIT_PAID → PRINTING → POST_PROCESSING → READY), auto-refresh 60s
- AdminDiscountsView: CRUD de cupones/descuentos, generador de códigos aleatorios, tabla con usos
- PublicQuoteView (`/cotizar`): cotización exprés pública con drag & drop de STL, sin registro requerido
- StlViewer: componente three.js para preview 3D de archivos STL en detalle de pedido (admin y cliente)
- LanguageSwitcher: selector de idioma ES/EN en header, persistencia en localStorage
- i18n: infraestructura vue-i18n con locales es/en (vistas se migrarán gradualmente a $t())
- PWA: manifest.json + service worker (cache-first para assets, network-first para API)
- Reseñas en OrderDetailView: estrellas 1-5 + comentario opcional post-entrega
- Botón "Repetir pedido" en OrderDetailView del cliente
- Notas internas en AdminOrderDetailView (textarea + lista, solo visible para admins)
- Botones "Exportar CSV" en listas de pedidos y pagos admin
- AdminLaborTaskTypesView: CRUD de categorías de mano de obra (Post-procesado, Empaque, Soporte al cliente, ...)
- Tarjeta "Cotizar" en AdminOrderDetailView rediseñada: mano de obra manual itemizada (tarifa por hora, minutos por categoría, trabajadores extra con su propio nombre/tarifa) en vez de horas de impresión × tarifa fija

### Pruebas ✅ (completo)

Infraestructura configurada: `backend/pytest.ini`, `backend/conftest.py`
Entorno: `backend/venv/` — ejecutar con `.\venv\Scripts\python -m pytest` desde `backend/`

| App | test_models | test_serializers | test_services | test_selectors | test_views |
|---|---|---|---|---|---|
| authentication | ✅ | ✅ | ✅ | ✅ | ✅ |
| orders | ✅ | ✅ | ✅ | ✅ | ✅ |
| quotes | ✅ | ✅ | ✅ | ✅ | ✅ |
| payments | ✅ | ✅ | ✅ | ✅ | ✅ |
| production | ✅ | ✅ | ✅ | ✅ | ✅ |
| shipping | ✅ | ✅ | ✅ | ✅ | ✅ |
| loyalty | — | — | ✅ | — | ✅ |
| reviews | — | — | ✅ | — | ✅ |
| materials | — | — | ✅ | — | ✅ |
| configuration (LaborTaskType) | — | — | ✅ | ✅ | ✅ |

Total: 740 tests — todos pasando ✅

| Archivo | Tests |
|---|---|
| orders/tests/test_jobs.py | ✅ (11 — scheduler de cancelación automática) |

### Security Review ✅ (completo — 2026-06-13)

Vulnerabilidades corregidas:

| Severidad | Hallazgo | Archivo | Fix |
|---|---|---|---|
| 🔴 Alta | OTP generado con `random` (no CSPRNG) | `authentication/services.py` | `secrets.randbelow(1_000_000)` |
| 🔴 Alta | Comparación OTP con `!=` (timing attack) | `authentication/services.py` | `hmac.compare_digest()` |
| 🟠 Media | User enumeration en `/otp/send/` | `authentication/serializers.py` | Serializer valida solo formato; servicio hace no-op silencioso |
| 🟠 Media | Sin rate limiting en endpoints OTP | `authentication/views.py` | `OTPSendThrottle` (5/h) y `OTPVerifyThrottle` (10/h) |
| 🟠 Media | `file_url` aceptaba strings arbitrarios en subida de archivos | `orders/serializers.py` | `URLField(max_length=2048)` |
| 🟡 Baja | `DEBUG` default `True` — stack traces expuestos en producción | `config/settings.py` | Default cambiado a `False` |
| 🟡 Baja | `SECRET_KEY` con fallback débil conocido | `config/settings.py` | Lanza `ImproperlyConfigured` si `DEBUG=False` y la clave es el fallback |
| 🟡 Baja | Sin headers de seguridad HTTP en producción | `config/settings.py` | Bloque `if not DEBUG:` con HSTS, SSL redirect, cookie flags |

Sin vulnerabilidades: IDOR, SQL injection, soft-delete bypass, escalada de privilegios, JWT replay.

Nota: el OTP ya se almacena hasheado (HMAC-SHA256, `_hash_otp`), no en texto plano — el punto pendiente de la revisión original ya estaba resuelto.

### Security Review ✅ (completo — 2026-07-06)

Auditoría completa de código (no solo diff) sobre las 11 apps de `backend/apps/`. Confirmado sin hallazgos: IDOR, mass assignment de precios/descuentos, escalada de privilegios, SQL injection, SSRF, config JWT, CORS, exposición de notas internas o datos soft-deleted.

Vulnerabilidades nuevas corregidas:

| Severidad | Hallazgo | Archivo | Fix |
|---|---|---|---|
| 🟠 Media | User enumeration en `/auth/register/` (mensaje distinto si el teléfono/email ya existe) | `authentication/serializers.py`, `authentication/services.py` | Se quitan validadores de unicidad del serializer (incluido el `UniqueValidator` implícito de DRF en campos `unique=True`); `RegisterService.register()` retorna la cuenta existente sin error si el teléfono ya existe, y registra sin email si el email ya pertenece a otra cuenta. La vista siempre responde 201 |
| 🟠 Media | Sin rate limiting en `/auth/register/` ni `/quotes/estimate/` (endpoint público que procesa STL — CPU-bound) | `authentication/views.py`, `quotes/views.py` | `RegisterThrottle` (10/h) y `QuoteEstimateThrottle` (20/h) en `core/throttles.py` |
| 🟡 Media/Alta (según despliegue) | Archivos subidos (comprobantes de pago, STL) solo tenían control de acceso a nivel de API — si se servían como estáticos vía nginx quedarían públicos sin auth | `core/media_access.py`, `core/media_views.py`, `orders/serializers.py`, `payments/serializers.py` | `RequestFileSerializer.file_url` y `PaymentSerializer.proof_file_url` ahora emiten un enlace de descarga firmado (`django.core.signing`, TTL 10 min) en vez de la ruta cruda de `/media/`. La vista `ProtectedMediaDownloadView` (`/api/v1/media/download/<token>/`) valida el token y responde con `X-Accel-Redirect` en producción (nginx sirve el archivo real desde un `location internal`) o el archivo directo en DEBUG. Nginx nunca expone `/media/` públicamente — ver `docs/deployment/10-vps-setup-guide.md` |

CI/CD: se agregó el job `security` a `.github/workflows/ci.yml` (pip-audit, npm audit, gitleaks) como parte obligatoria del `ci-gate` que condiciona el deploy — ver `docs/deployment/09-deployment.md`.

Sin pendientes — los 3 hallazgos de esta revisión quedaron corregidos.

### Mano de obra itemizada ✅ (completo — 2026-07-08)

Se reemplazó `labor_cost = print_time_hours × labor_cost_per_hour` por un modelo de
mano de obra manual itemizada. Motivo: esa fórmula cobraba por tiempo de máquina
(ya cubierto por `energy_cost`), no por el tiempo humano real de preparar, quitar
soportes, empacar o atender al cliente.

- `LaborTaskType` (app `configuration`, catálogo editable por admin: Post-procesado,
  Empaque, Soporte al cliente por defecto) + `QuoteLaborEntry` (app `quotes`, línea
  de mano de obra por cotización: trabajador + categoría + minutos, costo congelado
  al crear con `on_delete=SET_NULL` en `task_type` para no romper historial).
- `QuoteCalculatorService.calculate()` y `QuoteService.create_quote()` aceptan
  `labor_entries: list[dict]`; `print_time_hours` ya solo alimenta `energy_cost`.
  Sin `labor_entries`, `labor_cost = 0.00` (aplica al cotizador público).
- Endpoints nuevos: `/api/v1/admin/labor-task-types/` (CRUD). `labor_entries` es un
  campo opcional nuevo en `POST /api/v1/admin/calculator/calculate/` y
  `POST /api/v1/admin/orders/{order_id}/quote/`.
- Frontend: tarjeta "Cotizar" rediseñada (tarifa por hora, minutos por categoría,
  trabajadores extra) + `AdminLaborTaskTypesView` para administrar el catálogo.
- Fórmula oficial actualizada en `docs/business/05-cost-calculator.md`.
- Fuera de alcance deliberado: el PDF de cotización sigue mostrando un solo renglón
  agregado de "Mano de obra" (no itemizado); el desglose por trabajador/tarea es
  una herramienta interna de captura, no algo que vea el cliente.

### Margen editable por cotización + tooltips explicativos ✅ (completo — 2026-07-10)

- `QuoteCalculatorService.calculate()` y `QuoteService.create_quote()` aceptan
  `profit_margin_percentage` opcional — si se envía, reemplaza el default de
  `BusinessConfig` solo para esa cotización (mismo patrón que `labor_entries`).
  Sin override, se comporta igual que antes. Rango `0.00`–`999.99`, sin piso ni
  techo de negocio impuesto. El margen efectivo (override o default) se guarda en
  `quote_snapshots.profit_margin_percentage` — el snapshot siempre refleja lo que
  realmente se cobró.
- Se corrigió un bug de etiqueta: "Subtotal + margen" en el formulario de cotizar
  (admin) en realidad mostraba el subtotal *antes* del margen. Ahora son dos
  renglones reales: "Subtotal" y "Margen de ganancia" (monto exacto). Solo visible
  en el panel admin — el cliente sigue viendo el desglose sin esa línea.
- Componente `InfoTooltip.vue` (ícono "i" circular SVG, mismo estilo que los íconos
  del sidebar — no emoji) reutilizado en los 5 campos del formulario y las 8 líneas
  del desglose de "Crear cotización", explicando de qué trata cada costo y
  aclarando la diferencia entre `post_processing_cost` (materiales de acabado) y
  la categoría de mano de obra "Post-procesado" (tiempo de aplicarlos).
- El catálogo de categorías de mano de obra (`LaborTaskType`) ya permite agregar
  categorías más granulares (Lijado, Pintura, Ensamblaje, etc.) sin tocar código —
  sustituye la necesidad de itemizar "post-procesado" en el cálculo mismo.

### PDF de cotización: bugs de maquetado + copia diferenciada admin/cliente ✅ (completo — 2026-07-10)

`backend/apps/quotes/pdf_service.py` — `QuotePDFService.generate()` ahora recibe
`viewer_is_admin: bool`. La vista (`QuotePDFView`) lo calcula de
`request.user.is_admin`; el mismo endpoint (`GET /api/v1/quotes/{id}/pdf/`) sirve
dos copias distintas según quién lo descargue.

- Bugs de maquetado corregidos: el título ("Imprint Studio", 22pt) se traslapaba
  con el subtítulo porque heredaba `leading=12` del estilo "Normal" (pensado para
  10pt) — se le dio `leading` propio. El separador del pie (`"─" * 80`) usaba un
  carácter Unicode que Helvetica no tiene y se veía como bloques rotos — se
  reemplazó por un `HRFlowable` (línea vectorial real). El documento se
  desbordaba a una segunda página casi vacía solo por el pie — se ajustaron
  márgenes/espaciados para que quepa en una página.
- Copia cliente: ya no ve ningún desglose de costos internos (ni siquiera
  Material/Energía/Mano de obra, que sí itemiza el portal web) ni la Ganancia —
  solo Subtotal → Descuento (si aplica) → IVA → Total, como cualquier factura.
  Copia admin: conserva el desglose completo de costeo para uso interno.
- Los `TextChoices` que antes se imprimían en inglés tal cual llegaban del modelo
  (`REFERENCE`, `PRINTABLE_FILE`, `NORMAL`, `URGENT`, `PICKUP`, `SHIPPING`,
  `PENDING`/`ACCEPTED`/`REJECTED`/`EXPIRED`) ahora se traducen con diccionarios
  que replican las mismas etiquetas de `frontend/src/utils/formatters.ts`
  (el backend no puede importar ese archivo TS).
- Se quitó la mención a "recolección en taller" en la nota de métodos de pago —
  el negocio no opera desde un local físico.
- Barrido completo de la etiqueta `DeliveryMethod.PICKUP`: aparecía como
  "Recoger en taller" (`i18n/locales/es.ts`, `OrderCreateView.vue`,
  `AdminOrderCreateView.vue`) o "Recoger en tienda" (`formatters.ts`,
  `pdf_service.py`) en distintos puntos de la app — ninguno de los dos es
  correcto, es un negocio operado desde casa sin local público. Unificado a
  "Recolección personal" en los 5 archivos. También se corrigió la FAQ
  sembrada "¿Hacen envíos?" (`seed_faqs.py`, aún sin datos en BD), que invitaba
  al cliente a pasar "directamente en nuestro taller en Tuxtla Gutiérrez,
  Chiapas" — ahora dice que el día y punto de encuentro se coordinan después
  de aceptar la cotización, sin implicar un local físico.
- Nombre del negocio corregido a "IMPRINT Studio" (no "Imprint Studio") en
  todos los puntos donde el cliente/admin lo ve tal cual: encabezado y pie del
  PDF, `<title>` del navegador (`frontend/index.html`), nombre de instalación
  PWA (`frontend/public/manifest.json`), remitente de correos
  (`DEFAULT_FROM_EMAIL` en `backend/config/settings.py`) y el aviso de
  licencias en `OrderCreateView.vue`. El sidebar y la pantalla de login ya se
  veían en mayúsculas por CSS (`uppercase`), no requirieron cambio. Subtítulo
  del PDF simplificado a solo la ubicación ("Tuxtla Gutiérrez, Chiapas"), sin
  el eslogan "Impresión 3D Personalizada".
- Encabezados de sección del PDF pasados de Title Case a frase normal (solo la
  primera letra en mayúscula): "Información del pedido", "Desglose de
  costos"/"Total de tu cotización", "Opciones de pago".

### Campos numéricos editables sin decimales forzados ✅ (completo — 2026-07-10)

El backend serializa los `DecimalField` con sus decimales fijos (`330.00`,
`2.50`, `10.00`) porque así preservan precisión para cálculos financieros —
correcto para el modelo, pero confuso como valor inicial de un `<input
type="number">` editable: el usuario ve ceros que no escribió. Nueva utilidad
`trimDecimal()` en `frontend/src/utils/formatters.ts` (parsea a `Number` y
regresa `String(num)`, lo que elimina los ceros de más sin tocar la precisión
real) aplicada en todos los puntos donde un formulario se precarga con un
Decimal existente del backend: `AdminConfigView.vue` (los 11 campos de
costos/márgenes/multiplicadores/IVA, al cargar y al guardar),
`AdminOrderDetailView.vue` (precarga de tarifa de mano de obra y margen desde
`BusinessConfig` al abrir un pedido), `AdminMaterialsView.vue` (precio por kg
al editar un material) y `AdminDiscountsView.vue` (valor del descuento y
monto mínimo al editar un cupón). Verificado en vivo con Playwright: los
campos muestran "330" en vez de "330.00" y se mantienen así después de
guardar (no revierten al recargar).

### Scheduler ✅ (completo — 2026-06-14)

`backend/scheduler.py` + `backend/apps/orders/jobs.py`

- Job `cancel_expired_deposits`: corre cada hora, cancela pedidos en `PENDING_DEPOSIT`
  que superaron `BusinessConfig.deposit_deadline_hours` (default 72h)
- Job `send_deposit_reminders`: corre cada 6 horas, envía recordatorio de pago 24h antes
  del vencimiento del plazo de anticipo. Usa EventType `DEPOSIT_REMINDER` para deduplicar
- Usa subquery sobre `ProductionHistory` para calcular desde cuándo el pedido está en ese estado
- `ProductionHistory.changed_by` ahora es nullable — `NULL` = acción automática del sistema
- En dev: arrancar con `runserver` (el scheduler se inicia en el proceso hijo, `RUN_MAIN=true`)
- En producción: `SCHEDULER_AUTOSTART=true` en el entorno de gunicorn

### Auditoría de calidad ✅ (completo — 2026-07-03)

Bugs corregidos y mejoras aplicadas:

| Severidad | Hallazgo | Fix |
|---|---|---|
| 🔴 Crítico | FULL_PAYMENT siempre transitaba a PENDING_DEPOSIT | `quotes/services.py`: condicional FULLY_PAID vs PENDING_DEPOSIT |
| 🔴 Crítico | ValidateDiscountCodeView ignoraba min_order_amount | `loyalty/serializers.py`: campo `order_total` requerido |
| 🟠 Media | OrderReviewView solo aceptaba GET (POST daba 405) | `reviews/views.py`: unificar GET+POST en un endpoint |
| 🟠 Media | `success_response(data=None)` omitía clave `data` | `core/responses.py`: siempre incluir `data` en payload |
| 🟡 Baja | `except Exception` en snapshot de cotización | `quotes/views.py`: `except ObjectDoesNotExist` |
| 🟡 Baja | `min_value=0` en DecimalField causaba warning DRF | `loyalty/serializers.py`: `min_value=Decimal("0")` |
| 🟡 Baja | PWA sin íconos — no instalable | `frontend/public/icons/icon-192.png` y `icon-512.png` |
| 🟡 Baja | SW sin SPA fallback offline | `frontend/public/sw.js`: cachear index.html + `navigate` fallback |
| 🟡 Baja | HelloWorld.vue sin uso | Eliminado |
| 🟡 Baja | Tipos `any[]` en vistas de archivos | Interfaz `OrderFile` en `types/index.ts` |
| 🟡 Baja | Acciones destructivas sin confirmación (frontend) | `confirm()` en eliminar cupones y festivos |

Tests nuevos: loyalty (33), reviews (24), materials (30) — total 678 pasando ✅

### Auditoría completa (backend + frontend + seguridad/despliegue) ✅ (completo — 2026-07-11)

Revisión de punta a punta de las 11 apps de backend, todo `frontend/src/modules` y
`components/ui`, y la configuración de despliegue — 51 hallazgos, los 51 resueltos.
No fue solo diagnóstico: cada hallazgo se corrigió y se probó (740 tests, antes 719).

**Bloqueadores de lanzamiento (los 7 más críticos):**
- El envío de OTP en producción nunca llamaba al `WhatsAppService` real (se quedaba
  en un `TODO`) — `authentication/services.py`: `_send()` ahora sí lo llama. Nadie
  podía iniciar sesión en producción hasta este fix.
- Path traversal en la descarga firmada de archivos (`core/media_access.py`,
  `core/media_views.py`): un `file_url` con `../../../.env` disfrazado de archivo
  propio podía filtrar el `.env` del servidor. Se valida host + se normaliza la
  ruta y se rechaza cualquier intento de escapar de `MEDIA_ROOT`, con doble capa
  (al firmar el enlace y al servirlo).
- `select_for_update()` (antes cero en todo el repo) en `payments/services.py`
  (confirmar pago, rechazar, pago manual, reembolso), `production/services.py`
  (transición de estado, cancelar, revertir) y `quotes/services.py` (aceptar
  cotización) — dos acciones simultáneas sobre el mismo pago/pedido ya no pueden
  duplicarse ni corromper el estado.
- Un pedido podía pasar a `PRINTING` sin que el pago estuviera confirmado
  (`production/services.py`: nueva validación de `payment_status` antes de esa
  transición, antes solo se exigía para `DELIVERED`).
- El botón "Desactivar" de un cupón (`AdminDiscountsView.vue`) en realidad lo
  borraba permanentemente tras un `confirm()` nativo que sí avisaba "no se puede
  deshacer" — la etiqueta mentía. Ahora usa el mismo modal de confirmación que el
  resto de la app, con copia que explica que es reversible desde "Editar". Mismo
  fix aplicado al borrado de días festivos en `AdminConfigView.vue`.
- Los archivos subidos (comprobantes, STL) se guardan en `backend/media/` del VPS
  sin respaldo — la documentación decía "Cloudinary" pero nunca se conectó
  (`CLOUDINARY_STORAGE` en `settings.py` es configuración muerta). Se corrigió
  `docs/deployment/09-deployment.md` para reflejar la realidad y el script de
  backup del Paso 13 (`docs/deployment/10-vps-setup-guide.md`) ahora también
  respalda `backend/media/`, no solo la base de datos.
- Django actualizado de 5.1.4 (fuera de soporte de seguridad desde dic. 2025) a
  5.2.16 LTS (soporte hasta 2028).

**Backend — resto de hallazgos:**
- `confirm_payment`/`create_manual_confirmation` ahora avanzan `order.status` a
  `FULLY_PAID` automáticamente cuando el pago confirmado deja el pedido pagado
  del todo (antes había que hacerlo a mano en un segundo paso).
- Subida de archivos de pedido movida de `open()/write()` a mano en `views.py` a
  `default_storage` (portable a otro backend de almacenamiento); auto-cotización
  movida a `OrderService.try_auto_quote()` — ya no vive en `views.py` ni traga
  excepciones inesperadas (solo `ValueError` de un STL inválido, todo lo demás se
  propaga).
- `DiscountService.apply_discount()` documentado como no conectado a ningún flujo
  real de checkout (decisión de producto pendiente, no algo para inventar aquí) y
  con bloqueo de fila agregado para cuando sí se conecte.
- Límite de triángulos del cotizador STL público bajado a 150,000 (antes 2M) y
  tamaño máximo de archivo a 8MB — el parseo es un bucle puro de Python, un
  archivo grande tiene costo real de CPU por petición sin autenticar.
- Ingresos del dashboard (`monthly_revenue`, `revenue_by_month`) ahora filtran
  `is_deleted=False`, igual que el resto de las métricas de la misma vista.
- `IsOwnerOrAdmin`/`is_owner_or_admin()` (antes sin usar) reemplaza 16 copias a
  mano de `if obj.customer_id != request.user.id and not request.user.is_admin`
  repartidas en orders/payments/production/quotes/reviews/shipping.
- Tests nuevos para `remind_pending_deposits` (antes sin ninguno): límite de 24h,
  deduplicación, plazo configurable.
- `CheckConstraint` de `amount > 0` en `Payment` a nivel de base de datos (antes
  solo en los serializers).
- Notificaciones (`NotificationService.notify_*`) movidas a
  `transaction.on_commit()` en los 4 services.py que las disparan — antes una
  llamada HTTP a WhatsApp/SMTP lenta o caída mantenía abierta la transacción de
  base de datos.
- `CreateReviewView` (alias sin uso, sin referencia en ningún `urls.py`) eliminado.

**Seguridad/despliegue:**
- Endpoint `GET /api/v1/health/` (sin autenticar, consulta barata a la BD) para
  monitoreo — antes la guía de VPS apuntaba UptimeRobot al dashboard de admin,
  que requiere sesión y siempre respondía 401.
- `CSRF_TRUSTED_ORIGINS` agregado a `.env.example` (el código ya la leía, la guía
  de VPS ya la mencionaba, pero el archivo de ejemplo no — quien lo copiara tal
  cual se quedaba con el default de desarrollo en producción).

**Frontend — UX y accesibilidad:**
- Contraste de texto de error corregido (`AppInput.vue`, `StlViewer.vue`):
  `text-red-600` sobre `bg-surface` daba ~2.5:1, muy debajo del mínimo WCAG AA —
  ahora `text-red-400`, igual que el resto de la app.
- Sidebar (`AppLayout.vue`) sin ningún manejo para móvil — ahora es un cajón
  (`fixed` + `translate-x`) con botón de hamburguesa, overlay, y se cierra solo
  al navegar. En escritorio (`md:` en adelante) se comporta igual que antes.
- `material_type` crudo (`RESIN`, `OTHER`) ya no se filtra a la lista de
  materiales — usa el mismo mapeo de etiquetas que ya existía en el formulario.
- ~11 botones/enlaces con `hover:bg-brand`/`hover:text-brand` idéntico al estado
  normal (sin feedback visual al pasar el mouse) corregidos a `/90`/`/80`.
- Accesibilidad: `role="dialog"`/`aria-modal` en los modales que no lo tenían
  (Materiales, Descuentos); `aria-label` en botones de solo ícono (quitar
  archivo/trabajador) y en las 5 estrellas de reseña (`aria-pressed` también);
  `aria-expanded`/`aria-controls` en el acordeón de FAQ; `<label>` (visualmente
  oculto con `sr-only`) en las cajas de notas internas y comentario de reseña.
  Además, dos botones "Editar" con texto naranja pequeño directo sobre
  `bg-surface` (3.48:1, bajo el mínimo para texto normal según la regla de
  contraste de `visual-identity.md`) pasaron al estilo neutro ya usado en otras
  vistas de catálogo.
- `AdminOrderDetailView.vue` no tenía el estado "pedido no encontrado" que sí
  tiene la vista del cliente — mismo bloque agregado.
- Pulido menor: un tono de naranja no oficial (`bg-orange-400`) en el dashboard
  duplicaba el acento de marca en la misma cuadrícula de KPIs → `bg-pink-400`;
  el campo "Descripción" del formulario de pedido se llamaba "Comentarios" solo
  en la versión admin (mismo campo, dos nombres) → unificado. La diferencia real
  de que sea opcional en el formulario admin y obligatorio en el del cliente sí
  se dejó intacta — es una distinción real del backend (`AdminOrderCreateSerializer`
  vs `OrderCreateSerializer`), no un descuido.
- Dos hallazgos extra encontrados usando la app en vivo (no los agarra un análisis
  de código): el total en "Historial de estados" venía pegado dentro de una
  oración de texto gris plano junto con el UUID completo de la cotización — el
  ID se acortó al mismo formato de 8 caracteres que ya usa el resto de la app
  (`quotes/services.py`), y el monto ahora tiene su propio tratamiento
  tipográfico (blanco, negrita) vía `parseHistoryNote()` en
  `utils/formatters.ts`, usado en ambas vistas (cliente y admin). Y el mismo
  bug de validación inline que ya se había corregido para el admin apareció
  también en "Crear pedido" del cliente (`OrderCreateView.vue`) — el error de
  descripción vacía salía en la alerta genérica en vez de junto al campo.

### Dependencias actualizadas + Sentry listo para activar ✅ (completo — 2026-07-11)

- `pip-audit`/`npm audit` corrieron limpio después de actualizar
  `djangorestframework-simplejwt` (5.3.1 → 5.5.1, PYSEC-2026-1305) y
  `python-dotenv` (1.0.1 → 1.2.2, CVE-2026-28684) — ambas tenían vulnerabilidades
  conocidas con parche disponible. 740 tests siguen pasando después del upgrade.
- Sentry (`sentry-sdk` agregado a `requirements.txt`) queda con el cableado
  listo en `config/settings.py` pero **inactivo por diseño**: sin `SENTRY_DSN`
  en el `.env`, el bloque completo se salta y no cambia nada del comportamiento
  actual — no hace falta tener cuenta de Sentry para que el proyecto funcione.
  En cuanto se agregue el DSN (cuenta gratuita en sentry.io, proyecto tipo
  "Django"), cualquier error 500 en producción se reporta automáticamente, sin
  tocar código de nuevo. Sin tracing de performance (`traces_sample_rate=0.0`)
  para no gastar la cuota gratuita — solo errores.
- Límite de intentos compartido entre workers de gunicorn — resuelto el
  2026-07-16 sin Redis, ver sección siguiente.

### Disponibilidad de color por material (sin gramos por color) ✅ (completo — 2026-07-12)

El catálogo de materiales solo guardaba un total de gramos por *material*
(ej. "PLA eSUN"), no por color — no había forma de saber "cuánto negro
tengo" vs "cuánto blanco". Se descartó llevar gramaje por color (decisión
explícita del usuario: "no usar gramos") a favor de un simple disponible/
agotado por color, que es lo que realmente se necesitaba ("saber qué
colores, qué material tengo disponible").

- `Material.available_colors` cambió de `list[str]` a
  `list[{"name": str, "in_stock": bool}]` — migración de datos
  (`materials/migrations/0002_available_colors_in_stock.py`) convierte los
  colores existentes a `in_stock=True` (no había forma de saber su estado
  real antes de este cambio). Sin cambio de esquema (sigue siendo un
  JSONField).
- Nuevo endpoint `PATCH /api/v1/admin/materials/{id}/colors/` (`{name,
  in_stock}`) — `MaterialService.set_color_stock()` marca un color como
  disponible o agotado sin tocar `stock_grams` ni el resto del material.
- Frontend (`AdminMaterialsView.vue`): los colores en la lista ahora son
  chips clicables — un clic alterna disponible (verde, patrón ya usado para
  "Activa") / agotado (gris, tachado), con actualización optimista y sin
  abrir ningún modal. El modal de "Editar" ya no tiene un campo de texto de
  colores separados por coma — administra qué colores existen (agregar/
  quitar nombre) con chips + un campo para agregar; los colores nuevos
  entran como disponibles por default.
- `stock_grams` (el total en gramos) se queda exactamente igual que antes —
  sigue siendo manual vía "Ajustar stock", sin relación con los colores.
  **Nota:** este punto quedó obsoleto un día después — ver la sección
  siguiente, donde se elimina `stock_grams` por completo.

### Materiales sin gramos — solo disponible/agotado ✅ (completo — 2026-07-13)

El formulario de "Nuevo material" seguía pidiendo "Stock actual (g)" y
"Stock mínimo (g)". El usuario rechazó ambos campos explícitamente ("no
quiero poner el stock actual en gramos, porque no sé ni cuanto tengo,
tampoco el stock mínimo") — la misma objeción que ya había llevado a quitar
el gramaje por color un día antes, ahora extendida al material completo. Se
eliminó el inventario en gramos de todo el módulo de materiales, no solo del
formulario.

- `Material` perdió `stock_grams`/`min_stock_grams` (`DecimalField`) y ganó
  `in_stock` (`BooleanField`, default `True`) —
  `materials/migrations/0003_replace_stock_grams_with_in_stock.py`.
- Se eliminó todo el flujo de ajuste cuantitativo: `MaterialService.add_stock()`
  / `deduct_stock()`, `StockAdjustmentSerializer`, `AdminStockAdjustmentView`
  (POST con `{operation, grams}`), el filtro `?low_stock=true` y
  `get_low_stock_materials()`. En su lugar, `AdminMaterialStockView` (PATCH
  `/api/v1/admin/materials/{id}/stock/`, `{in_stock: bool}`) marca el
  material completo como disponible/agotado con un solo booleano —
  `MaterialService.set_material_stock()`. El filtro de listado pasó a
  `?in_stock_only=true`.
- Frontend (`AdminMaterialsView.vue`): el modal de crear/editar ya no tiene
  ningún campo numérico de inventario, solo dos checkboxes ("Disponible",
  "Activo"). Se quitó el modal completo de "Ajustar stock" y el botón que lo
  abría. En la lista, el material tiene ahora su propio badge clicable
  ("Disponible"/"Agotado", verde/rojo) junto al nombre, con el mismo patrón
  de actualización optimista que ya tenían los chips de color. El filtro
  "Stock bajo" se reemplazó por "Solo disponibles".
- Con esto, el módulo de materiales queda 100% cualitativo: nunca pide una
  cantidad, solo "¿hay o no hay?" — a nivel de material y a nivel de color.
  El control de cantidad real lo sigue llevando el usuario de forma física.

### Revisión completa de la app: 13 de 13 hallazgos corregidos ✅ (completo — 2026-07-14)

Revisión de las 11 apps de backend y todas las vistas de frontend (4 agentes
en paralelo por área + verificación manual de los hallazgos más severos
leyendo el código fuente). 13 hallazgos totales (2 críticos, 1 alto, 7
medios, 3 bajos) — los 13 corregidos, con tests nuevos donde aplicó y
verificación en vivo de los cambios de mayor riesgo. 749 tests pasando
(antes 745), `manage.py check` y typecheck de frontend limpios.

- **Reseñas rotas al 100%** — `orderService.ts: createReview()` llamaba a
  `POST /orders/{id}/review/create/`, una ruta que nunca existió (la real es
  `/orders/{id}/review/`, GET+POST unificados desde la auditoría del
  2026-07-03). Ningún cliente podía calificar un pedido en producción. Fix
  de una línea, verificado en vivo con Playwright (flujo completo de
  calificar un pedido `DELIVERED`).
- **Cotización rechazada/vencida dejaba el pedido sin salida** — ni
  `reject_quote()` ni `expire_quote()` (`quotes/services.py`) tocaban
  `order.status`, y `VALID_TRANSITIONS[QUOTED]` (`production/services.py`)
  solo permitía `APPROVED`/`CANCELLED` — nunca de vuelta. Un pedido con
  cotización rechazada quedaba bloqueado para recibir una nueva cotización
  por el flujo normal (el admin solo tenía el atajo no documentado de
  "Revertir estado"). Este vacío también existía en la documentación
  oficial (`docs/appendices/status-flow.md` nunca definía el caso) — se
  confirmó la regla con el usuario antes de tocar código: **ambos métodos
  ahora regresan el pedido a `RECEIVED` automáticamente** vía
  `OrderStatusTransitionService`, con `QUOTED → RECEIVED` agregado a
  `VALID_TRANSITIONS` y a `status-flow.md`. Tests nuevos en
  `quotes/tests/test_services.py` (incluye uno que reproduce el bug original:
  rechazar y luego volver a cotizar con éxito). Verificado en vivo end to
  end vía API real (rechazar → `order.status == RECEIVED` → recotizar sin
  error).
- **Refresh de JWT sin mutex podía desloguear sesiones válidas** —
  `frontend/src/services/api.ts`: el refresh token es de un solo uso
  (`ROTATE_REFRESH_TOKENS` + `BLACKLIST_AFTER_ROTATION`), pero cada petición
  fallida con 401 disparaba su propio refresh sin coordinación. Cualquier
  vista con varias llamadas paralelas (ej. `OrderDetailView.reload()`, un
  `Promise.all` de 5 peticiones) con el access token vencido provocaba 5
  refresh casi simultáneos con el mismo refresh token — solo el primero
  tenía éxito, los otros 4 llegaban con el token ya rotado y forzaban un
  logout de una sesión en realidad válida. Fix: una sola promesa de refresh
  compartida entre peticiones concurrentes (`refreshAccessToken()`).
  Verificado en vivo con Playwright inyectando un access token inválido y
  contando las llamadas reales a `/auth/token/refresh/` (antes: 5,
  después: 1 — sin logout espontáneo).
- **`task_type_id` de mano de obra sin validar** (medio) —
  `quotes/services.py`: un id borrado/inválido llegaba hasta el constraint
  de la base de datos como `IntegrityError` (500) en vez de un 400 limpio.
  Se agregó validación explícita contra `LaborTaskType` antes del
  `bulk_create`, dentro de la misma transacción — ahora es un `ValueError`
  capturado por la vista. Test nuevo + verificado en vivo vía API real.
- **Fecha vacía trababa el guardado de un cupón** (medio) —
  `AdminDiscountsView.vue`: `valid_from` no tenía el guard que sí tenía
  `valid_until`; un `datetime-local` vacío lanzaba `RangeError` antes del
  `try`, dejando el botón "Crear" con el spinner girando para siempre sin
  mensaje. Verificado en vivo con Playwright.
- **Límite de archivo desincronizado 20MB/8MB** (medio) — el cotizador
  público (`PublicQuoteView.vue`) seguía anunciando y validando 20 MB
  después de que el backend bajó el límite real a 8 MB (auditoría del
  2026-07-11). Frontend actualizado a 8 MB.
- **Mensajes de error genéricos en inglés en el admin** (medio) — el
  exception handler global siempre responde `message: "Validation error"`;
  el detalle real por campo vive en `errors`, que casi ningún catch del
  admin leía. Nuevo helper compartido `frontend/src/utils/errors.ts`
  (`extractErrorMessage()`) — muestra `{campo}: {detalle}` real del backend
  en vez del genérico, con fallback correcto cuando no hay `errors` por
  campo (ej. mensajes de negocio ya específicos como "Ya existe un código
  con ese nombre"). Wireado en las 26 llamadas afectadas de 8 vistas admin.
  Verificado en vivo.
- **Pedido huérfano si fallaba la subida de archivo** (medio) —
  `OrderCreateView.vue`/`AdminOrderCreateView.vue`: el pedido ya existía en
  el backend si `addWebModelLink`/`uploadOrderFile` fallaba después de
  `createOrder()`, pero el usuario se quedaba en el formulario con un error
  genérico que invitaba a reintentar y duplicar el pedido. Ahora se separa
  la creación (crítica) de la subida (recuperable): si falla, un toast
  explica que el pedido sí se creó y navega al detalle, donde se puede
  volver a subir el archivo.
- **Sin validar negativos en mano de obra/envío/margen al cotizar** (medio)
  — `AdminOrderDetailView.vue`: `validateQuoteForm()` solo cubría peso y
  tiempo de impresión. Ahora también valida envío, tarifa por hora, margen,
  minutos por categoría y trabajadores extra.
- **Recordatorio de anticipo duplicable entre workers de gunicorn** (medio)
  — cada worker corre su propio `BackgroundScheduler` sin coordinación;
  el chequeo de "ya avisado" no evitaba la carrera. `UniqueConstraint`
  condicional nueva en `OrderEvent` (order + event_type, solo para
  `DEPOSIT_REMINDER`) — el evento se reclama antes de notificar, y si el
  envío falla se borra el reclamo para reintentar en la siguiente corrida.
  Tests nuevos: constraint rechaza duplicados + reintento tras fallo.
- **`set_color_stock` sin validar forma del JSONField** (bajo) —
  `materials/services.py`: un elemento sin la clave `name` lanzaba
  `KeyError` sin capturar. Ahora se salta de forma segura.
- **Fuga de `ResizeObserver` en el visor STL** (bajo) — `StlViewer.vue`:
  cada cambio de `props.url` dejaba un observer colgado sin desconectar. Se
  encontró en el camino un segundo leak relacionado no reportado
  originalmente: el loop de `requestAnimationFrame` viejo tampoco se
  cancelaba, y terminaba renderizando su escena vieja sobre el renderer
  nuevo (variable compartida `renderer`). Ambos corregidos juntos.
- **Falla parcial silenciosa en detalle de pedido admin** (bajo) —
  `AdminOrderDetailView.vue`: un solo `Promise.all` mezclaba la carga del
  pedido (crítica) con impresoras/mano de obra/config (secundario); si solo
  esto último fallaba, se tapaba una página que en realidad sí había
  cargado con "Error al cargar el pedido". Separado en dos bloques —
  la carga del pedido bloquea la página si falla, el resto solo muestra un
  toast específico.

Reporte completo con antes/después de cada hallazgo:
https://claude.ai/code/artifact/bebd5a64-155c-4289-86b3-36fbaf390351

### Tiempo de impresión capturado en días/horas/minutos ✅ (completo — 2026-07-15)

El campo "Tiempo de impresión (horas)" de la tarjeta "Crear cotización"
(admin) pedía un decimal a mano (ej. "26.5") cuando Bambu Studio reporta el
tiempo en días/horas/minutos — obligaba a convertir a mano cada vez. Cambio
de UI únicamente, sin tocar el backend ni la fórmula: `print_time_hours`
sigue siendo el mismo campo `Decimal` que alimenta `energy_cost` (ver
`docs/business/05-cost-calculator.md`), solo cambió cómo se captura.

- `AdminOrderDetailView.vue`: el input único se reemplazó por tres campos
  (días / horas / min) bajo una sola etiqueta "Tiempo de impresión", con un
  computed (`printTimeHours`) que arma el decimal (`días×24 + horas +
  min/60`) antes de calcular o crear la cotización — el backend nunca se
  entera del cambio, sigue recibiendo el mismo string decimal de siempre.
  Validación de negativos y de "tiempo total > 0" movida a los tres
  sub-campos, con un solo mensaje de error para el grupo.
- Verificado en vivo: 1 día + 2 horas + 30 min → 26.5h → cotización
  calculada con éxito, y confirmado por API directa que el costo de energía
  resultante ($5.96 con una impresora de 180W) coincide exactamente con el
  cálculo esperado a mano.

### Rate limiting compartido entre workers de gunicorn, sin Redis ✅ (completo — 2026-07-16)

Decisión de negocio: el proyecto se trata como **de cara al público**, no
personal — cualquiera puede registrarse (`POST /auth/register/`) y el
cotizador exprés (`/cotizar`) es público sin cuenta, así que la superficie de
ataque es la de cualquier sitio abierto en internet, sin importar qué tan
chico sea el negocio real detrás. Con esa decisión, el único hallazgo
pendiente de la auditoría de seguridad (límite de intentos de OTP/registro/
cotizador roto entre los 3 workers de Gunicorn — cada uno llevaba su propio
contador en memoria, saltable rotando de worker) pasó de "aceptable para uso
personal" a "hay que arreglarlo".

- Se descartó Redis a propósito — la guía de despliegue ya lo marca como
  mejora de "Etapa 3" (cuando el negocio crezca), agregarlo solo para esto
  sería una pieza de infraestructura nueva para un problema que Django ya
  resuelve con lo que hay: `CACHES` en `config/settings.py` ahora usa
  `django.core.cache.backends.db.DatabaseCache` sobre la misma base de datos
  (Postgres en producción, SQLite en dev) — sin servicio nuevo que instalar,
  mantener ni asegurar.
- Requiere `python manage.py createcachetable` una sola vez (no es una
  migración normal) — agregado como paso en `docs/deployment/09-deployment.md`
  y `docs/deployment/10-vps-setup-guide.md`, junto a `migrate`.
- Verificado que el conteo persiste entre workers reales: se simuló con dos
  procesos de Python completamente independientes (no threads del mismo
  proceso) — el segundo proceso leyó correctamente las 3 solicitudes que
  había registrado el primero. Con el `LocMemCache` de antes, el segundo
  proceso habría visto 0. 749 tests siguen pasando sin cambios.

### Primer ciclo de QA con `/qa`: 4 hallazgos, los 4 corregidos ✅ (completo — 2026-07-17)

Primera corrida del skill `/qa` (nuevo, `.claude/commands/qa.md` — simula un
ciclo de QA real: no solo `pytest`, sino los 3 flujos completos en el
navegador vía Playwright con datos reales, más casos borde). Cubrió cliente
(registro, los 3 tipos de pedido, aceptar/rechazar cotización, pago, reseña,
repetir pedido), admin (cotizar con mano de obra itemizada, confirmar pago,
transiciones de estado completas hasta entregado) y el cotizador público.

- **🔴 "Repetir pedido" mostraba el pedido viejo bajo la URL del nuevo** —
  `OrderDetailView.vue`: `handleRepeat()` navega con `router.push` a
  `/orders/{id-nuevo}`, pero como es la misma ruta/componente que
  `/orders/{id-viejo}`, Vue Router reutiliza la instancia sin remontarla. El
  `orderId` se leía una sola vez con `const orderId = String(route.params.id)`
  al montar — nunca se refrescaba. Un cliente que repetía un pedido
  `DELIVERED` veía la review, el historial y el estado "Entregado" del
  pedido anterior en la pantalla del pedido nuevo (en realidad `RECIBIDO`,
  sin cotización). `orderId` pasó a `computed()` + `watch(() =>
  route.params.id, ...)` que vuelve a cargar todo cuando cambia. Verificado
  en vivo: pedido nuevo ahora muestra "Pendiente de análisis", sin archivos
  ni cotización heredados.
- **🟠 Doble clic duplicaba el pedido** — `OrderCreateView.vue` y
  `AdminOrderCreateView.vue`: el botón "Crear pedido" desactiva su `input`
  vía `:disabled="loading"`, pero esa actualización del DOM no alcanza a
  pintarse entre dos clics muy seguidos (confirmado con un doble clic
  programático: creó 2 pedidos idénticos). Se agregó `if (loading.value)
  return` como primera línea de `handleCreate()` en ambos archivos — el
  guard vive en el estado reactivo, no depende de que el navegador ya haya
  repintado. Mismo guard agregado en `handleCreateQuote()`
  (`AdminOrderDetailView.vue`) y `handleConfirm()` (`AdminPaymentsView.vue`)
  como prevención, aunque esos dos ya estaban protegidos del lado del
  backend. Verificado en vivo: el mismo doble clic programático que antes
  creaba 2 pedidos ahora crea solo 1.
- **🟡 Badges de estado duplicados en el detalle de pedido (admin)** —
  `AdminOrderDetailView.vue` muestra `order.status` y `order.payment_status`
  como dos badges separados en el encabezado; cuando ambos valen
  `FULLY_PAID` sus etiquetas son idénticas ("Pagado completo") y se veían
  repetidas una junto a la otra. El badge de pago ahora solo se muestra si
  su etiqueta es distinta a la del badge de estado.
- **🟡 Sin señal de que el comprobante de pago ya se envió** —
  `OrderDetailView.vue` (cliente): tras subir un comprobante, el botón
  "Subir comprobante" se quedaba exactamente igual — nada indicaba que el
  envío había funcionado más allá de un toast de 5 segundos. Ahora, si
  `pendingPayment.proof_file_url` ya existe, se muestra un aviso persistente
  ("Ya enviaste tu comprobante") y el botón cambia a "Subir otro
  comprobante".

De paso, se encontró y limpió un pedido con `status=''` (fuera del enum
`OrderStatus`) que hacía que `StatusBadge` mostrara un pill vacío en la
lista de pedidos — dato corrupto de una sesión de pruebas manual anterior,
no alcanzable por ningún flujo actual de la app (el modelo tiene
`default=RECEIVED` y `OrderStatusTransitionService` rechaza cualquier
`new_status` que no esté en `VALID_TRANSITIONS`).

749 tests de backend siguen pasando, typecheck de frontend limpio.

### Cotizador público descubrible + estimado sin STL ✅ (completo — 2026-07-18)

Dos cambios sobre el cotizador exprés público, a partir de retroalimentación
directa del usuario:

- **Ruta renombrada a inglés**: `/cotizar` → `/quote` (identificador de ruta,
  no copy de UI — la regla de "todo identificador en inglés" también aplica
  a rutas). El endpoint de backend ya estaba en inglés
  (`/api/v1/quotes/estimate/`), solo la ruta del frontend tenía el nombre en
  español.
- **Ahora es descubrible**: existía pero nada enlazaba a ella — quien
  abriera la app caía directo en el login sin enterarse de que podía cotizar
  sin cuenta. Se agregó "¿Solo quieres saber cuánto cuesta? Cotiza sin
  cuenta" en login y registro.
- **Estimado sin archivo STL**: no todos los clientes tienen el archivo a la
  mano. `PublicQuoteView.vue` ahora tiene dos modos con un selector arriba
  ("Subir archivo STL" / "No tengo el archivo") — el segundo pide peso
  (gramos) y tiempo de impresión (días/horas/min, mismo patrón que el
  formulario de cotizar del admin) y calcula con la misma fórmula, solo sin
  parsear un STL. Nuevo endpoint público `POST
  /api/v1/quotes/estimate/manual/` (`PublicManualEstimateView`,
  `AllowAny`, mismo throttle que el estimado por STL) — llama
  `QuoteCalculatorService.calculate()` directo con prioridad NORMAL, sin
  envío ni impresora, igual que el flujo de STL. Deliberadamente NO expone
  selección de impresora, mano de obra ni margen (eso es para la cotización
  real que hace el admin, no para un estimado público). Tests nuevos +
  verificado en vivo: 250g + 12h30 → $17,750.61, con "Volumen: —" (no hay
  STL del que sacarlo, a diferencia del modo con archivo).

753 tests de backend, typecheck de frontend limpio.

**Corrección el mismo día:** el estimado manual incluía post-procesado sin
dar opción de quitarlo (`include_post_processing` nunca se pasaba, se
quedaba en el default `True` de `QuoteCalculatorService.calculate()`).
`PublicManualEstimateSerializer` y la vista ganaron `include_post_processing`
(checkbox, default activado) y `shipping_cost` (opcional, default 0) —
mismas dos opciones del formulario de cotizar del admin que sí tienen
sentido para un visitante anónimo. Impresora, mano de obra y margen de
ganancia se dejaron fuera a propósito (ver docstring de
`PublicManualEstimateSerializer`): impresora requeriría un endpoint público
nuevo solo para listar equipo, y mano de obra/margen son controles internos
de la cotización real que hace el admin, no algo que un desconocido deba
poder tocar. Tests nuevos (con/sin post-procesado, con envío) + verificado
en vivo. 756 tests de backend.

**Segunda corrección el mismo día:** a petición del usuario, se agregó
también el selector de impresora que se había dejado fuera. Nuevo endpoint
`GET /api/v1/quotes/printers/` (`PublicPrinterListView`, `AllowAny`, sin
throttle — es una lectura barata, no un endpoint que procese archivos)
devuelve solo impresoras activas con `PublicPrinterSerializer` (id, name,
brand, power_watts — nada interno como `max_power_watts`, `is_active` ni
timestamps). `PublicManualEstimateSerializer` ganó `printer_id` opcional;
si no existe o está inactiva, 400 en vez de fallar en la lógica de cálculo.
Frontend: el desplegable "Impresora (opcional)" solo aparece si hay
impresoras activas que listar, mismo patrón "Sin impresora (energía = $0)"
que ya usa el formulario del admin. Verificado en vivo: impresora de 180W ×
2h con tarifa CFE de $1.25/kWh dio $0.45 de energía, exacto. 762 tests de
backend.

**Tercera corrección el mismo día — el usuario aclaró el pedido original:**
no eran ajustes puntuales, quería que el cotizador sin cuenta tuviera el
**mismo formulario completo** que usa el admin para cotizar, sin ningún
valor precargado desde `BusinessConfig` (ni el margen configurado ni
"post-procesado activado por default" — antes eso sí se precargaba).
Cambios:

- `include_post_processing` cambió su default de `True` a `False` en
  `PublicManualEstimateSerializer` — antes se incluía sin que el visitante
  lo pidiera.
- `profit_margin_percentage` ahora es un campo opcional del estimado
  público — igual que en la cotización real, si se deja vacío usa el
  default de `BusinessConfig` para el cálculo pero **nunca se revela** ese
  valor en la respuesta (`profit_margin_percentage_used` se sigue
  descartando) — nada precargado también significa no exponer el margen
  real del negocio a quien no puso nada.
- `labor_entries` (mismo `LaborEntryInputSerializer` que ya usaba la
  cotización real) ahora es aceptado por el estimado público. A diferencia
  de `create_quote()`, no valida `task_type_id` contra la base — como esto
  nunca se persiste, un id que no existe simplemente no causa error.
- Nuevo endpoint `GET /api/v1/quotes/labor-task-types/`
  (`PublicLaborTaskTypeListView`, `AllowAny`) — catálogo de categorías
  activas (`PublicLaborTaskTypeSerializer`: solo id y name) para el mismo
  patrón de inputs por categoría que ya usa el admin.
- Frontend: `PublicQuoteView.vue` reescrito para replicar la tarjeta
  "Crear cotización" del admin casi línea por línea — mismos computeds
  (`toMinutes`, `laborOwnMinutes`/`laborOwnCost`, `validExtraWorkers`,
  `laborTotalCost`, `laborEntries`), mismo patrón de trabajadores extra
  dinámicos, mismo desglose completo (Material, Energía, Mano de obra,
  Post-procesado, Empaque, Riesgo, Envío, Subtotal, Margen de ganancia,
  IVA, Total) — antes el resultado público omitía Empaque, Riesgo,
  Subtotal y Margen de ganancia por completo.

Verificado en vivo con los 3 valores default del catálogo (Post-procesado,
Empaque, Soporte al cliente) + un trabajador extra + margen manual del
25%: el desglose en pantalla antes de calcular ($31.67 de mano de obra)
coincidió exacto con el resultado del backend, y el margen aplicado
($4,114.27 subtotal × 25% = $1,028.57) fue correcto. El modo de archivo
STL (sin tocar) se verificó de nuevo para confirmar que no hubo regresión.
769 tests de backend, typecheck de frontend limpio.

### Cotizador público rediseñado como calculadora de costos en vivo ✅ (completo — 2026-07-18)

El usuario mostró capturas de una calculadora de costos de terceros (tarjetas
con ícono + valor en vivo por línea, slider de margen, gráfica de
distribución, cantidad de piezas) y pidió que el cotizador exprés de Imprint
Studio se pareciera a eso. Antes de tocar código se confirmó el alcance con
tres preguntas explícitas: (1) **reemplaza** el cotizador exprés actual, no
es un producto aparte; (2) los costos nuevos que trae la referencia
(depreciación de impresora, gastos fijos/pieza, costo de diseño, comisión de
plataforma de venta, "otros costos" libres) **no** se agregan a la fórmula
oficial (`docs/business/05-cost-calculator.md` no cambia, `QuoteCalculatorService`
tampoco) — quedan aislados en esta herramienta; (3) sin multi-moneda ni
nombre de negocio configurable — Imprint Studio solo opera en MXN a su
propio nombre.

- `PublicQuoteView.vue` quedó completamente reescrito: en vez de un
  formulario que llama al backend para calcular, ahora es una calculadora
  100% del lado del cliente — cada tarjeta (Material, Diseño, Mano de obra,
  Electricidad, Depreciación de impresora, Alquiler y gastos fijos, Envío y
  empaque, Otros costos, Impuestos y plataforma, Precio final) recalcula en
  vivo con `computed()` de Vue conforme se escribe, sin round-trip al
  servidor. El único costo real que se reutiliza sin reinventar es "Mano de
  obra" (mismo patrón de categorías + trabajadores extra ya construido para
  el formulario anterior).
- Nada precargado, igual que la corrección anterior: todos los campos
  inician vacíos, el margen de ganancia (slider 0–300%) inicia en 0%, el
  toggle de post-procesado/diseño inicia apagado.
- El único dato nuevo que sí toca el backend es la consulta de tarifa CFE
  por código postal — ya existía para el admin
  (`ElectricityRateLookupView`), se expuso una copia pública de solo lectura
  (`PublicElectricityRateLookupView`, `GET /api/v1/quotes/electricity-rate-lookup/`,
  `AllowAny`) porque es un dato de consulta (tabla de zonas CFE), no una
  regla de negocio configurable — no viola la decisión de la pregunta (2).
  El resto de los catálogos públicos ya existentes (`/quotes/printers/`,
  `/quotes/labor-task-types/`) se reutilizan tal cual.
- La subida de STL (`POST /api/v1/quotes/estimate/`) se conservó pero
  cambió de rol: antes calculaba el precio completo en el backend con la
  fórmula oficial; ahora solo se usa para autocompletar peso/tiempo de
  impresión en la calculadora nueva — el precio siempre lo calcula el
  frontend con las reglas de esta herramienta, nunca con
  `QuoteCalculatorService`.
- El endpoint `POST /api/v1/quotes/estimate/manual/`
  (`PublicManualEstimateView`) quedó sin ningún caller en el frontend tras
  este cambio, pero se dejó intacto (con sus tests) — sigue siendo una API
  pública válida y documentada, no código muerto de un refactor a medias.
- Gráfica de "Distribución de Costos": SVG nativo (`<circle>` con
  `stroke-dasharray`/`stroke-dashoffset`), sin librería de charts nueva.
  "Descargar Cotización PDF": `window.print()` con un bloque
  `hidden print:block` (variante `print:` nativa de Tailwind) que muestra
  un resumen limpio solo al imprimir/guardar como PDF — sin librería de PDF
  nueva tampoco.
- Bug encontrado y corregido durante la verificación en vivo con Playwright:
  el input de "Nombre del costo" en la tarjeta "Otros Costos" colapsaba a
  un ancho casi nulo — combinar `class="flex-1"` con `:class="inputCls"`
  (que ya trae `w-full`) en un contenedor `flex` produce un conflicto de
  layout entre `flex-basis` y `width`. Se corrigió envolviendo el input en
  un `<div class="flex-1">` en vez de aplicar `flex-1` directo al input.
- Verificado en vivo: Material 100g × $300/carrete ÷ 1000g/carrete = $30.00,
  Electricidad 2h × 180W ÷ 1000 × $1.25/kWh = $0.45, Subtotal $30.45,
  margen 50% = $15.23 — coincide exacto. 772 tests de backend (sin cambios
  en los 769 previos, +3 nuevos para el endpoint CFE público), typecheck de
  frontend limpio.

### Tres correcciones a la calculadora: sin impresora seleccionable, PDF real, día/hora/min ✅ (completo — 2026-07-19)

- **Sin selector de impresora en "Electricidad"**: el visitante anónimo no
  sabe (ni le importa) qué impresoras tiene el negocio en su catálogo
  interno — la tarjeta ahora solo pide tiempo de impresión, tarifa y
  potencia de la impresora del propio usuario, sin ningún `<select>` ligado
  a `GET /quotes/printers/`. El endpoint público de impresoras se dejó
  intacto (podría servir a otra vista después), solo se dejó de consumir
  aquí.
- **Descarga de PDF real** (antes usaba `window.print()`, que el usuario
  reportó que no le funcionaba): nuevo endpoint público
  `POST /api/v1/quotes/estimate/pdf/` (`PublicEstimatePdfView`, `AllowAny`,
  throttled) que recibe los mismos números que la calculadora ya calculó
  (nunca los recalcula ni los persiste) y regresa un PDF real generado con
  ReportLab (`QuotePDFService.generate_public_estimate()`, reusa la paleta
  y tipografía del PDF de cotizaciones reales pero sin desglose de costos
  internos ni ganancia — solo lo que el visitante ya ve en pantalla). Texto
  libre de un visitante anónimo (nombre del proyecto, nombres de "otros
  costos") se escapa con `xml.sax.saxutils.escape()` antes de pasar por
  `Paragraph` — reportlab interpreta el contenido de un `Paragraph` como
  marcado tipo XML, así que un "<" o "&" sin escapar rompía la generación
  (encontrado y corregido durante las pruebas: `AttributeError: 'str'
  object has no attribute 'wrapOn'`). El frontend descarga el blob con el
  mismo patrón ya usado para el PDF de cotizaciones reales
  (`quoteService.ts: downloadQuotePDF()`) — `responseType: 'blob'` +
  `URL.createObjectURL` + `<a download>` sintético. Se quitó el bloque
  `hidden print:block` y las clases `print:hidden` que ya no se usan.
- **Tiempo de impresión en día/hora/minuto**: se había simplificado a un
  solo campo de horas decimales al replicar la referencia visual del
  usuario — quedó revertido al patrón día/horas/min ya establecido en el
  resto de la app (`printDays`/`printHrs`/`printMins` + `computed()` que
  arma el decimal), incluida la conversión inversa al autocompletar desde
  un STL subido.
- **Depreciación de impresora agregada a la fórmula oficial** (a petición
  explícita del usuario, confirmada antes de tocar código porque implicaba
  modificar cotizaciones reales de aquí en adelante — inicialmente esta
  línea de costo se había dejado aislada solo en la calculadora pública):
  - `Printer` ganó `purchase_cost` y `estimated_lifetime_hours` (ambos
    opcionales/nulos — una impresora sin estos dos datos capturados
    simplemente no aporta depreciación, `$0.00`, no bloquea la cotización).
  - `QuoteCalculatorService.calculate()` calcula
    `depreciation_cost = (purchase_cost / estimated_lifetime_hours) × print_time_hours`
    cuando la impresora seleccionada tiene ambos datos, y lo suma a
    `base_cost` — no participa en `risk_cost` (el riesgo es sobre material
    y energía desperdiciados en una impresión fallida, no sobre desgaste
    del equipo).
  - `Quote.depreciation_cost` y `QuoteSnapshot.printer_purchase_cost`/
    `printer_estimated_lifetime_hours` (histórico congelado, mismo patrón
    que `printer_power_watts`) — migraciones nuevas en `configuration` y
    `quotes`.
  - `AdminPrintersView.vue`: dos campos nuevos opcionales ("Costo de
    compra", "Vida útil estimada en horas") en el formulario de impresora,
    badge "Depreciación activa" en la lista cuando ambos están capturados.
  - `AdminOrderDetailView.vue`: línea "Depreciación" en el desglose de
    "Crear cotización" (mismo patrón condicional que Riesgo/Empaque —
    solo se muestra si es mayor a $0).
  - PDF real de cotizaciones (`pdf_service.py`, copia admin): nueva fila
    "Depreciación" en el desglose interno. La copia del cliente sigue sin
    mostrar ningún desglose de costos, como ya era el caso.
  - `docs/business/05-cost-calculator.md` y `docs/architecture/03-database-design.md`/
    `04-api-specification.md` actualizados con la fórmula y el esquema
    nuevos — es la fórmula oficial de ahora en adelante, no un experimento
    aislado.
  - Verificado end-to-end vía API real (no solo pytest): impresora de
    $10,000 con 2,000h de vida útil × 5h de impresión →
    `depreciation_cost: 25.00`, incluido correctamente en `base_cost`.
  - **Nota operativa**: las migraciones nuevas se generaron pero no se
    habían aplicado a la base de datos de desarrollo real (`manage.py
    migrate` corregido en esta misma sesión — el primer intento de
    verificación en vivo falló con `OperationalError` hasta aplicarlas). Si
    el servidor de desarrollo ya estaba corriendo desde antes de esta
    sesión, reiniciarlo no aplica migraciones solo — siempre correr
    `manage.py migrate` explícitamente después de una migración nueva.

782 tests de backend (antes 775), `manage.py check` limpio, typecheck de
frontend limpio.

### Íconos consistentes en toda la app — sin emoji decorativos ✅ (completo — 2026-07-20)

El sidebar ya tenía su propio lenguaje de íconos (SVG de línea, estilo
Heroicons outline, `stroke-width: 1.5`, `currentColor`) definido inline en
`AppLayout.vue`. El resto de la app — tarjetas de la calculadora pública,
KPIs del dashboard, estados vacíos, alertas/toasts, botones de acción —
usaba emoji sueltos (📦✏️⚡📉🏠🚚🧾💲📋💬🖨️✅💳💰🚫🔍🔗📎📄✓✕👥) que se veían
genéricos frente al resto de la identidad visual morado/naranja.

- Nuevo módulo compartido `frontend/src/components/ui/icons.ts` — ~30
  íconos SVG (mismo patrón `stroke`/`viewBox` que ya usaba el sidebar,
  factorizado en una función `makeIcon()` reutilizable). Sin librería de
  íconos nueva — mismos paths estilo Heroicons outline que el sidebar ya
  usaba a mano, solo centralizados.
- `AppLayout.vue` se refactorizó para importar del módulo compartido en vez
  de duplicar los 11 íconos que ya tenía definidos inline — mismo resultado
  visual, menos código repetido.
- `AppAlert.vue` y `AppToast.vue` (usados en toda la app): los glifos
  ✕/✓/⚠/ℹ pasaron a `IconXCircle`/`IconCheckCircle`/`IconExclamationTriangle`/
  `IconInformationCircle` — un solo cambio, impacto en cada alerta y toast
  de la aplicación.
- `PublicQuoteView.vue` (la calculadora pública, la más emoji-densa por ser
  la más reciente): las 9 tarjetas de costo ganaron íconos reales
  (paquete, lápiz, reloj, rayo, tendencia a la baja, casa, camión, más,
  documento) en vez de emoji planos — el componente `Card` interno pasó de
  aceptar `icon: string` a `icon: Component`.
- Estados vacíos (`AdminOrderListView`, `AdminUsersView`, `AdminPaymentsView`,
  `AdminDiscountsView`, `AdminMaterialsView`, `OrderListView`,
  `OrderDetailView`, `AdminOrderDetailView` — 8 vistas): el emoji grande
  centrado de "no hay nada aquí" pasó a un ícono de línea de 40px.
  `AdminDiscountsView` reutiliza `IconTag` (el mismo ícono que ya usa
  "Descuentos" en el sidebar) en vez de introducir un ícono de boleto
  distinto — mismo concepto, mismo ícono en los dos lugares donde aparece.
- Dashboard admin: las 8 tarjetas de KPI (`AdminDashboardView.vue`) pasaron
  de `icon: '📋'` (string) a `icon: IconClipboardList` (componente),
  renderizado con `<component :is="metric.icon">`.
- Botones de acción con emoji de prefijo (📄 PDF, ✓ Confirmar, ✕ Rechazar,
  👥 Agregar trabajador, 🔗/📎 enlace/adjunto) en `OrderDetailView.vue` y
  `AdminOrderDetailView.vue` también se actualizaron.
- Deliberadamente sin tocar: las calificaciones de estrellas (★, patrón
  universal de rating, no lee como emoji genérico) y los botones ✕ diminutos
  de quitar un archivo/color/chip (glifo funcional minúsculo, no un ícono
  decorativo — extender el barrido ahí era desproporcionado).
- Typecheck de frontend limpio, verificado visualmente en vivo (dashboard,
  pagos, descuentos, materiales, calculadora pública, estado "no
  encontrado", alerta de error) — sin errores de consola en ninguna vista.

### Fix: PDF de la calculadora pública fallaba con "No se pudo generar el PDF" ✅ (completo — 2026-07-20)

Reportado por el usuario en vivo. Reproducido con Python/`urllib` directo al
endpoint (no con `curl` — en esta shell, `curl -d` con tildes en el body
corrompe la codificación UTF-8 del JSON y da un falso positivo distinto,
un `ParseError` de DRF con el mismo mensaje genérico "Validation error" que
casi lleva a un diagnóstico equivocado).

- Causa real: `PublicQuoteView.vue: downloadPdf()` armaba el arreglo `lines`
  con los valores crudos de los `computed()` (ej. `materialCost.value`) sin
  redondear — un costo de material como `110.20g ÷ 1000 × $330` da
  `36.366...`, no `36.37`. `PublicEstimatePdfSerializer.lines[].amount` es
  un `DecimalField(decimal_places=2)`, que por diseño rechaza cualquier
  valor con más de 2 decimales (`"Asegúrese de que no haya más de 2
  decimales."`) — correcto para un campo de dinero, pero el frontend nunca
  redondeaba antes de enviarlo. Como casi ningún costo real cae en
  exactamente 2 decimales (son resultado de divisiones), esto fallaba para
  prácticamente cualquier cotización real, no un caso raro.
- Fix de una línea de más: `.map((line) => ({ ..., amount:
  line.amount.toFixed(2) }))` después de filtrar los renglones en cero.
  `tax_percentage` (el único otro campo que no pasaba ya por `.toFixed(2)`)
  recibió el mismo tratamiento por si el visitante escribe más de 2
  decimales en el impuesto.
- Verificado en vivo reproduciendo el escenario exacto (110.20g de material
  a $330/carrete): antes → 400, después → 200 y descarga real del PDF. No
  se tocó backend — la suite de `quotes` (165 tests) sigue en verde sin
  cambios, typecheck de frontend limpio.

### Siguiente paso inmediato
Despliegue — ver `docs/deployment/09-deployment.md` y
`docs/deployment/10-vps-setup-guide.md`. También sigue pendiente comitear el
trabajo acumulado (ver nota de la conversación: varios días de cambios sin
commit).

---

## Patrones establecidos

### Respuestas de API
Siempre usar helpers de core/responses.py:
- success_response(data, message)
- created_response(data, message)
- error_response(message, errors, status_code)

### Permisos
Siempre usar permisos de core/permissions.py:
- IsAdmin
- IsCustomer
- IsOwnerOrAdmin

### Modelos
- Entidades principales heredan de core.models.BaseModel
- Entidades con soft delete heredan de core.models.SoftDeleteModel

### Servicios
La lógica de negocio nunca va en views.py.
Siempre va en services.py de cada app.

### Transiciones de estado
Nunca modificar order.status directamente.
Siempre usar OrderStatusTransitionService.
Fuente oficial: docs/appendices/status-flow.md

---

## Comandos útiles

```powershell
# Desde C:\Users\PC\imprint_studio\backend\

# Correr servidor
.\venv\Scripts\python manage.py runserver

# Ejecutar pruebas
.\venv\Scripts\python -m pytest

# Ejecutar pruebas de una app específica
.\venv\Scripts\python -m pytest apps/orders/

# Migraciones
.\venv\Scripts\python manage.py makemigrations
.\venv\Scripts\python manage.py migrate

# Datos iniciales
.\venv\Scripts\python manage.py seed_initial_data

# Verificar
.\venv\Scripts\python manage.py check
```

---

## Notas importantes

- AUTH_USER_MODEL = "authentication.User" — no cambiar
- USERNAME_FIELD = "phone" — autenticación por teléfono, no username
- En desarrollo el OTP se imprime en consola, no se envía por WhatsApp
- Email: en dev usa `console.EmailBackend` (imprime en consola), en prod configurar `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` + credenciales SMTP
- WhatsApp: servicio preparado pero no-op — requiere Meta Business API (el usuario configura después)
- PWA: agregar iconos en `frontend/public/icons/icon-192.png` y `icon-512.png` para instalación completa
- i18n: infraestructura lista (vue-i18n), vistas existentes se migrarán gradualmente a `$t()`
- SQLite solo para desarrollo, PostgreSQL para producción
- psycopg2-binary no tiene wheel para Python 3.14 todavía