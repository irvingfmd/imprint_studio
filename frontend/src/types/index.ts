// Tipos compartidos de la aplicación Tonko

export interface User {
  id: string
  phone: string
  email: string
  first_name: string
  last_name: string
  role: 'CUSTOMER' | 'ADMIN'
}

export interface AuthTokens {
  access: string
  refresh: string
}

export type OrderStatus =
  | 'RECEIVED'
  | 'PENDING_ANALYSIS'
  | 'QUOTED'
  | 'APPROVED'
  | 'PENDING_DEPOSIT'
  | 'DEPOSIT_PAID'
  | 'PRINTING'
  | 'POST_PROCESSING'
  | 'READY'
  | 'PENDING_BALANCE'
  | 'FULLY_PAID'
  | 'DELIVERED'
  | 'CANCELLED'

export type OrderPriority = 'NORMAL' | 'URGENT' | 'EXPRESS'
export type RequestType = 'REFERENCE' | 'PRINTABLE_FILE' | 'WEB_MODEL'
export type DeliveryMethod = 'PICKUP' | 'SHIPPING'
export type PaymentOption = 'DEPOSIT' | 'FULL_PAYMENT'

export interface OrderSummary {
  id: string
  title: string
  status: OrderStatus
  priority: OrderPriority
  payment_status?: string
  created_at: string
}

export interface AdminOrderSummary extends OrderSummary {
  customer_phone: string
  request_type: string
  delivery_method: string
}

export interface Order extends OrderSummary {
  description: string
  request_type: RequestType
  delivery_method: DeliveryMethod
  color: string
  quantity: number
  payment_status: string
  delivered_at?: string | null
  cancelled_at?: string | null
  shipping_address?: ShippingAddress
  shipment?: Shipment | null
  active_quote?: Quote | null
  customer_first_name?: string
  customer_last_name?: string
  customer_phone?: string
  estimated_delivery_date?: string | null
}

/** Pieza de una cotización (renglón del PDF). grams es opcional, solo reparte el total. */
export interface QuoteItem {
  name: string
  quantity: number
  grams?: string | null
}

export interface Quote {
  id: string
  order_id: string
  weight_grams: string
  print_time_hours: string
  finish_level?: number
  items?: QuoteItem[]
  /** Número de cotización del pedido (1 = la primera); solo en el detalle admin. */
  version?: number
  material_cost: string
  energy_cost: string
  labor_cost: string
  post_processing_cost: string
  packaging_cost: string
  risk_cost: string
  depreciation_cost: string
  shipping_cost: string
  subtotal: string
  profit_amount: string
  discount_amount: string
  tax_amount: string
  rounding_adjustment: string
  total_price: string
  quote_status: 'PENDING' | 'ACCEPTED' | 'REJECTED' | 'EXPIRED'
  expires_at?: string | null
  accepted_at?: string | null
  rejected_at?: string | null
  created_at: string
}

export interface QuoteCalculation {
  delivery_days_min?: number
  delivery_days_max?: number
  material_cost: string
  energy_cost: string
  labor_cost: string
  post_processing_cost: string
  packaging_cost: string
  risk_cost: string
  depreciation_cost: string
  shipping_cost: string
  subtotal: string
  profit_amount: string
  discount_amount: string
  tax_amount: string
  rounding_adjustment: string
  total_price: string
}

export type PaymentStatus = 'PENDING' | 'CONFIRMED' | 'REJECTED'
export type PaymentType = 'DEPOSIT' | 'BALANCE' | 'FULL_PAYMENT' | 'REFUND'
export type PaymentMethod = 'BANK_TRANSFER' | 'CASH'

export interface Payment {
  id: string
  order: string
  amount: string
  payment_type: PaymentType
  payment_method: PaymentMethod
  payment_status: PaymentStatus
  proof_file_url: string | null
  manual_confirmation: boolean
  confirmed_by: string | null
  confirmed_at: string | null
  notes: string
  created_at: string
}

export interface ShippingAddress {
  id: string
  address_name: string
  street: string
  external_number: string
  internal_number: string
  neighborhood: string
  postal_code: string
  city: string
  state: string
  country: string
  references: string
}

export interface OrderFile {
  id: string
  file_type: 'STL' | 'OBJ' | 'THREE_MF' | 'IMAGE' | 'WEB_MODEL' | 'REFERENCE' | 'OTHER'
  file_url: string
  original_filename: string
  created_at: string
}

export interface Shipment {
  id: string
  carrier_name: string
  tracking_number: string
  shipping_cost: string
  shipped_at: string | null
  delivered_at: string | null
}

export interface ProductionHistoryEntry {
  id: string
  previous_status: OrderStatus
  new_status: OrderStatus
  notes: string
  changed_at: string
}

export interface OrderEvent {
  id: string
  event_type: string
  event_description: string
  created_at: string
}

export type MaterialType = 'PLA' | 'PETG' | 'ABS' | 'TPU' | 'RESIN' | 'OTHER'

export interface MaterialColor {
  name: string
  in_stock: boolean
}

export interface Material {
  id: string
  name: string
  material_type: MaterialType
  brand: string
  available_colors: MaterialColor[]
  price_per_kg: string
  in_stock: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Printer {
  id: string
  name: string
  brand: string
  power_watts: number
  max_power_watts: number | null
  purchase_cost: string | null
  estimated_lifetime_hours: number | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface LaborTaskType {
  id: string
  name: string
  display_order: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface LaborEntryInput {
  task_type_id?: string | null
  worker_name?: string
  hourly_rate: string
  minutes: string
}

export interface BusinessConfig {
  material_cost_per_kg: string
  electricity_rate_kwh: string
  labor_cost_per_hour: string
  post_processing_cost_per_gram: string
  packaging_cost: string
  failure_percentage: string
  profit_margin_percentage: string
  urgent_multiplier: string
  express_multiplier: string
  full_payment_discount_percentage: string
  tax_percentage: string
  deposit_deadline_hours: number | string
  balance_deadline_days: number | string
  whatsapp_number: string
  min_profit_per_hour: string
  min_order_amount: string
}

export interface PaymentInstructions {
  bank_name: string
  account_holder: string
  account_number: string
  clabe: string
  card_number: string
  additional_notes: string
}

export interface DashboardMetrics {
  pending_orders: number
  quoted_orders: number
  printing_orders: number
  ready_orders: number
  pending_payments: number
  monthly_revenue: string
  monthly_profit: string
  monthly_profit_per_hour: string | null
  profit_by_month: { month: string; profit: string; print_hours: string; profit_per_hour: string | null; orders: number; stock_sales: number }[]
  revenue_by_month: { month: string; revenue: string }[]
  orders_this_month: number
  orders_prev_month: number
  avg_delivery_days: number | null
  cancellation_rate: number
  request_type_counts: { request_type: string; count: number }[]
  priority_counts: { priority: string; count: number }[]
  materials_out_of_stock: { id: string; name: string; material_type: string }[]
  balances_due: {
    order_id: string
    order_title: string
    customer_first_name: string
    customer_phone: string
    status: string
    total: string
    balance: string
  }[]
  late_orders: {
    order_id: string
    order_title: string
    customer_first_name: string
    status: string
    estimated_delivery_date: string
    days_left: number
  }[]
  unanswered_quotes: {
    order_id: string
    order_title: string
    customer_first_name: string
    customer_phone: string
    total_price: string
    created_at: string
    expires_at: string | null
  }[]
}

export interface ApiResponse<T> {
  success: boolean
  message: string
  data: T
}

export interface PaginatedResponse<T> {
  count: number
  num_pages?: number
  results: T[]
}

export interface AdminUser {
  id: string
  phone: string
  email: string | null
  first_name: string
  last_name: string
  role: 'CUSTOMER' | 'ADMIN'
  is_active: boolean
  is_deleted: boolean
  created_at: string
}
