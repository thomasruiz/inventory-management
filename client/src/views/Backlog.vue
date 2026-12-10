<template>
  <div class="backlog">
    <div class="page-header">
      <h2>{{ t('backlog.title') }}</h2>
      <p>{{ t('backlog.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card danger">
          <div class="stat-label">{{ t('backlog.highPriority') }}</div>
          <div class="stat-value">{{ priorityCounts.high }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('backlog.mediumPriority') }}</div>
          <div class="stat-value">{{ priorityCounts.medium }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('backlog.lowPriority') }}</div>
          <div class="stat-value">{{ priorityCounts.low }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('backlog.totalItems') }}</div>
          <div class="stat-value">{{ backlogItems.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('backlog.itemsTitle') }}</h3>
        </div>
        <div v-if="backlogItems.length === 0" class="empty-state">
          <p class="empty-text">
            {{ hasActiveFilters ? t('backlog.noItemsFiltered') : t('backlog.noItems') }}
          </p>
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('backlog.table.orderId') }}</th>
                <th>{{ t('backlog.table.sku') }}</th>
                <th>{{ t('backlog.table.itemName') }}</th>
                <th>{{ t('backlog.table.warehouse') }}</th>
                <th>{{ t('backlog.table.quantityNeeded') }}</th>
                <th>{{ t('backlog.table.quantityAvailable') }}</th>
                <th>{{ t('backlog.table.shortage') }}</th>
                <th>{{ t('backlog.table.daysDelayed') }}</th>
                <th>{{ t('backlog.table.priority') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in backlogItems" :key="item.id">
                <td><strong>{{ item.order_id }}</strong></td>
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>{{ translateWarehouse(item.warehouse) }}</td>
                <td>{{ item.quantity_needed }}</td>
                <td>{{ item.quantity_available }}</td>
                <td>
                  <span class="badge danger">
                    {{ t('backlog.unitsShort', { count: item.quantity_needed - item.quantity_available }) }}
                  </span>
                </td>
                <td>
                  <span :class="item.days_delayed > 7 ? 'delay-severe' : 'delay-moderate'">
                    {{ t('backlog.daysValue', { count: item.days_delayed }) }}
                  </span>
                </td>
                <td>
                  <span :class="['badge', item.priority]">
                    {{ t('priority.' + item.priority) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, watch, computed } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Backlog',
  setup() {
    const { t, translateProductName, translateWarehouse } = useI18n()
    const loading = ref(true)
    const error = ref(null)
    const backlogItems = ref([])

    const { selectedLocation, selectedCategory, hasActiveFilters, getCurrentFilters } = useFilters()

    const loadBacklog = async () => {
      try {
        loading.value = true
        error.value = null
        // Filtered server-side; matching backlog SKUs against inventory SKUs never worked (no overlap)
        backlogItems.value = await api.getBacklog(getCurrentFilters())
      } catch (err) {
        error.value = t('backlog.loadError')
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    // Single pass instead of one filter per priority per render
    const priorityCounts = computed(() => {
      const counts = { high: 0, medium: 0, low: 0 }
      for (const item of backlogItems.value) {
        if (item.priority in counts) counts[item.priority]++
      }
      return counts
    })

    // Only warehouse/category apply: backlog has no time or status dimension, so month/status are ignored
    watch([selectedLocation, selectedCategory], loadBacklog)

    onMounted(loadBacklog)

    return {
      t,
      translateProductName,
      translateWarehouse,
      loading,
      error,
      backlogItems,
      priorityCounts,
      hasActiveFilters
    }
  }
}
</script>

<style scoped>
.empty-state {
  padding: 3rem;
  text-align: center;
}

.empty-text {
  font-size: 1.125rem;
  color: #64748b;
}

.delay-severe {
  color: #ef4444;
}

.delay-moderate {
  color: #f59e0b;
}
</style>
