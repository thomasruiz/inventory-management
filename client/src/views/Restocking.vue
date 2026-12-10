<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

const STEP = 50
const MIN_BUDGET = 50
const DEBOUNCE_MS = 250

const budget = ref(MIN_BUDGET)
const sliderMax = ref(MIN_BUDGET)
const recommendation = ref(null)
const loading = ref(true)
const error = ref(null)
const submitting = ref(false)
const orderError = ref(null)
const confirmation = ref(null)

let debounceTimer = null
// Guards against out-of-order responses when the slider moves quickly.
let requestId = 0

const items = computed(() => recommendation.value?.items ?? [])

const money = (amount, decimals = 2) =>
  formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return '-'
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}

const loadRecommendations = async () => {
  const id = ++requestId
  loading.value = true
  error.value = null
  try {
    const data = await api.getRestockRecommendations(budget.value)
    if (id !== requestId) return
    recommendation.value = data
  } catch (err) {
    if (id !== requestId) return
    error.value = t('restocking.loadError')
    console.error(err)
  } finally {
    if (id === requestId) loading.value = false
  }
}

const onBudgetInput = () => {
  // A changed budget invalidates any previous confirmation (which also re-enables
  // Place Order; it stays disabled after a success to prevent duplicate submissions).
  confirmation.value = null
  orderError.value = null
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
}

const placeOrder = async () => {
  submitting.value = true
  orderError.value = null
  try {
    confirmation.value = await api.placeRestockOrder({
      // Use the budget these items were computed for, not the live slider value: during
      // the debounce window the slider may already be ahead of the displayed items.
      budget: recommendation.value.budget,
      items: items.value.map(({ sku, quantity }) => ({ sku, quantity }))
    })
  } catch (err) {
    // 400s carry a readable string; 422 validation errors carry an array of objects
    const detail = err.response?.data?.detail
    orderError.value = typeof detail === 'string' ? detail : t('restocking.orderError')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  // The slider max is not known up front: ask for recommendations with an effectively
  // unlimited budget and use the total cost of everything recommendable, rounded up to $100.
  try {
    const all = await api.getRestockRecommendations(1e9)
    sliderMax.value = Math.max(MIN_BUDGET * 2, Math.ceil(all.total_cost / 100) * 100)
    // Default to about half of max, snapped to the step and kept within bounds.
    budget.value = Math.min(
      sliderMax.value,
      Math.max(MIN_BUDGET, Math.round(sliderMax.value / 2 / STEP) * STEP)
    )
  } catch (err) {
    error.value = t('restocking.loadError')
    console.error(err)
    loading.value = false
    return
  }
  await loadRecommendations()
})

onBeforeUnmount(() => clearTimeout(debounceTimer))
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.budgetTitle') }}</h3>
        <span class="budget-value">{{ money(budget, 0) }}</span>
      </div>
      <div class="slider-wrap">
        <input
          type="range"
          class="budget-slider"
          :min="MIN_BUDGET"
          :max="sliderMax"
          :step="STEP"
          v-model.number="budget"
          :disabled="submitting"
          :aria-label="t('restocking.budget')"
          @input="onBudgetInput"
        />
        <div class="slider-scale">
          <span>{{ money(MIN_BUDGET, 0) }}</span>
          <span>{{ money(sliderMax, 0) }}</span>
        </div>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
    <div v-else-if="!recommendation" class="loading">{{ t('common.loading') }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(recommendation.budget, 0) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.orderTotal') }}</div>
          <div class="stat-value">{{ money(recommendation.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ money(recommendation.remaining_budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.lineItems') }}</div>
          <div class="stat-value">{{ items.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            type="button"
            class="po-button create"
            :disabled="items.length === 0 || loading || submitting || !!confirmation"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="orderError" class="error">{{ orderError }}</div>

        <div v-if="confirmation" class="confirmation">
          <h4>{{ t('restocking.confirmationTitle') }}</h4>
          <dl>
            <div>
              <dt>{{ t('restocking.orderNumber') }}</dt>
              <dd>{{ confirmation.order_number }}</dd>
            </div>
            <div>
              <dt>{{ t('restocking.total') }}</dt>
              <dd>{{ money(confirmation.total_cost) }}</dd>
            </div>
            <div>
              <dt>{{ t('restocking.leadTime') }}</dt>
              <dd>{{ t('restocking.leadTimeValue', { count: confirmation.lead_time_days }) }}</dd>
            </div>
            <div>
              <dt>{{ t('restocking.expectedDelivery') }}</dt>
              <dd>{{ formatDate(confirmation.expected_delivery) }}</dd>
            </div>
          </dl>
          <router-link to="/orders" class="orders-link">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
        <div v-else-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.sku') }}</th>
                <th>{{ t('restocking.item') }}</th>
                <th>{{ t('restocking.quantity') }}</th>
                <th>{{ t('restocking.unitCost') }}</th>
                <th>{{ t('restocking.lineTotal') }}</th>
                <th>{{ t('restocking.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>
                  {{ translateProductName(item.name) }}
                  <span v-if="item.partial" class="badge warning">{{ t('restocking.partial') }}</span>
                </td>
                <td>{{ item.quantity }}</td>
                <td>{{ money(item.unit_cost) }}</td>
                <td><strong>{{ money(item.line_total) }}</strong></td>
                <td>{{ t('restocking.leadTimeValue', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.slider-wrap {
  padding: 0.5rem 0 0.25rem;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
}

.slider-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.confirmation {
  margin: 0 0 1rem;
  padding: 1rem;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}

.confirmation h4 {
  margin: 0 0 0.75rem;
  color: #0f172a;
}

.confirmation dl {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 0.75rem;
  margin: 0 0 0.75rem;
}

.confirmation dt {
  font-size: 0.75rem;
  color: #64748b;
  text-transform: uppercase;
}

.confirmation dd {
  margin: 0.125rem 0 0;
  font-weight: 600;
  color: #0f172a;
}

.orders-link {
  color: #3b82f6;
  font-weight: 500;
}

.po-button {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 6px;
  font-size: 0.813rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.po-button.create {
  background: #3b82f6;
  color: white;
}

.po-button.create:hover:not(:disabled) {
  background: #2563eb;
  transform: translateY(-1px);
  box-shadow: 0 2px 4px rgba(59, 130, 246, 0.3);
}

.po-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
