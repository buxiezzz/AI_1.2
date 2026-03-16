import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '../layout/MainLayout.vue'

const routes = [
  {
    path: '/',
    component: MainLayout,
    children: [
      { path: '', redirect: '/home' },
      { path: 'home', component: () => import('../views/Home.vue'), name: 'Home' },
      { path: 'pricing', component: () => import('../views/SinglePricing.vue'), name: 'Pricing' },
      { path: 'batch_pricing', component: () => import('../views/BatchPricing.vue'), name: 'BatchPricing' },
      { path: 'rates', component: () => import('../views/RateManagement.vue'), name: 'Rates' },
      { path: 'history', component: () => import('../views/History.vue'), name: 'History' },
      { path: 'settings', component: () => import('../views/Settings.vue'), name: 'Settings' },
    ]
  }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
