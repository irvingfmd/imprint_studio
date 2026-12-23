// Router principal — sin inicio de sesión (uso local, decisión 2026-11-02)
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/admin/dashboard' },

    // Admin
    {
      path: '/admin',
      component: () => import('@/layouts/AppLayout.vue'),
      children: [
        { path: '', redirect: '/admin/dashboard' },
        { path: 'dashboard', name: 'admin-dashboard', component: () => import('@/modules/admin/views/AdminDashboardView.vue') },
        { path: 'orders', name: 'admin-orders', component: () => import('@/modules/admin/views/AdminOrderListView.vue') },
        { path: 'orders/new', name: 'admin-order-create', component: () => import('@/modules/admin/views/AdminOrderCreateView.vue') },
        { path: 'quick-quote', name: 'admin-quick-quote', component: () => import('@/modules/admin/views/AdminQuickQuoteView.vue') },
        { path: 'market-ceilings', name: 'admin-market-ceilings', component: () => import('@/modules/admin/views/AdminMarketCeilingsView.vue') },
        { path: 'catalog', name: 'admin-catalog', component: () => import('@/modules/admin/views/AdminCatalogView.vue') },
        { path: 'model-generator', name: 'admin-model-generator', component: () => import('@/modules/admin/views/AdminModelGeneratorView.vue') },
        { path: 'orders/:id', name: 'admin-order-detail', component: () => import('@/modules/admin/views/AdminOrderDetailView.vue') },
        { path: 'payments', name: 'admin-payments', component: () => import('@/modules/admin/views/AdminPaymentsView.vue') },
        { path: 'users', name: 'admin-users', component: () => import('@/modules/admin/views/AdminUsersView.vue') },
        { path: 'config', name: 'admin-config', component: () => import('@/modules/admin/views/AdminConfigView.vue') },
        { path: 'printers', name: 'admin-printers', component: () => import('@/modules/admin/views/AdminPrintersView.vue') },
        { path: 'labor-task-types', name: 'admin-labor-task-types', component: () => import('@/modules/admin/views/AdminLaborTaskTypesView.vue') },
        { path: 'materials', name: 'admin-materials', component: () => import('@/modules/admin/views/AdminMaterialsView.vue') },
        { path: 'production', name: 'admin-production', component: () => import('@/modules/admin/views/AdminProductionView.vue') },
        { path: 'discounts', name: 'admin-discounts', component: () => import('@/modules/admin/views/AdminDiscountsView.vue') },
        { path: 'expenses', name: 'admin-expenses', component: () => import('@/modules/admin/views/AdminExpensesView.vue') },
        { path: 'reports/profitability', name: 'admin-profitability-report', component: () => import('@/modules/admin/views/AdminProfitabilityReportView.vue') },
      ],
    },

    // Públicas (sin auth)
    { path: '/faq', name: 'faq', component: () => import('@/modules/faq/views/FAQView.vue') },
    { path: '/quote', name: 'public-quote', component: () => import('@/modules/quotes/views/PublicQuoteView.vue') },
    { path: '/policies', name: 'policies', component: () => import('@/views/PoliciesView.vue') },

    // 404
    { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFoundView.vue') },
  ],
})

export default router
