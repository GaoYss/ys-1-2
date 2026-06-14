<template>
  <section>
    <PageHeader eyebrow="Orders" title="采购订单管理">
      <button class="primary-btn" @click="submitOrder">创建订单</button>
    </PageHeader>

    <section class="form-panel">
      <div class="form-grid">
        <label>
          订单号
          <input v-model="form.orderNo" />
        </label>
        <label>
          供应商
          <select v-model.number="form.supplierId" @change="onSupplierChange">
            <option disabled :value="null">选择供应商</option>
            <option v-for="supplier in suppliers" :key="supplier.id" :value="supplier.id">
              {{ supplier.name }}
            </option>
          </select>
        </label>
        <label>
          预计到货
          <input v-model="form.expectedDate" type="date" />
        </label>
        <label>
          备注
          <input v-model="form.remark" />
        </label>
      </div>

      <div class="line-editor">
        <select v-model.number="line.ingredientId" :disabled="!form.supplierId">
          <option disabled :value="null">{{ form.supplierId ? '选择原料' : '请先选择供应商' }}</option>
          <option v-for="item in filteredIngredients" :key="item.id" :value="item.id">
            {{ item.name }} / {{ item.unit }}
          </option>
        </select>
        <input v-model.number="line.quantity" type="number" min="1" placeholder="数量" :disabled="!form.supplierId" />
        <input v-model.number="line.unitPrice" type="number" min="0" step="0.01" placeholder="单价" :disabled="!form.supplierId" />
        <button class="secondary-btn" @click="addLine" :disabled="!form.supplierId">添加明细</button>
      </div>

      <DataTable :columns="lineColumns" :rows="form.items">
        <template #ingredientName="{ row }">{{ ingredientName(row.ingredientId) }}</template>
        <template #amount="{ row }">¥{{ (row.quantity * row.unitPrice).toFixed(2) }}</template>
        <template #actions="{ row }">
          <button class="link-btn" @click="removeLine(row.id)">删除</button>
        </template>
      </DataTable>
    </section>

    <DataTable :columns="columns" :rows="orders">
      <template #status="{ row }">
        <select :value="row.status" @change="changeStatus(row, $event.target.value)">
          <option value="draft">草稿</option>
          <option value="approved">已审批</option>
          <option value="received">已到货</option>
          <option value="cancelled">已取消</option>
        </select>
      </template>
      <template #totalAmount="{ row }">¥{{ row.totalAmount.toFixed(2) }}</template>
      <template #actions="{ row }">
        <button class="link-btn" @click="showDetail(row)">详情</button>
      </template>
    </DataTable>

    <div v-if="detailOrder" class="modal-mask" @click.self="detailOrder = null">
      <div class="modal">
        <div class="modal-header">
          <h3>订单明细 - {{ detailOrder.orderNo }}</h3>
          <button class="link-btn" @click="detailOrder = null">关闭</button>
        </div>
        <div class="modal-body">
          <p><strong>供应商：</strong>{{ detailOrder.supplierName }}</p>
          <p><strong>预计到货：</strong>{{ detailOrder.expectedDate || '-' }}</p>
          <p><strong>备注：</strong>{{ detailOrder.remark || '-' }}</p>
          <p><strong>状态：</strong>{{ statusText(detailOrder.status) }}</p>
          <table class="detail-table">
            <thead>
              <tr>
                <th>原料</th>
                <th>单位</th>
                <th>数量</th>
                <th>单价</th>
                <th>小计</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in detailOrder.items" :key="item.id">
                <td>{{ item.ingredientName }}</td>
                <td>{{ item.unit }}</td>
                <td>{{ item.quantity }}</td>
                <td>¥{{ item.unitPrice.toFixed(2) }}</td>
                <td>¥{{ item.amount.toFixed(2) }}</td>
              </tr>
            </tbody>
          </table>
          <p class="total-row"><strong>合计：</strong>¥{{ detailOrder.totalAmount.toFixed(2) }}</p>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'

import { inventoryApi } from '../api/inventory'
import { ordersApi } from '../api/orders'
import DataTable from '../components/DataTable.vue'
import PageHeader from '../components/PageHeader.vue'

const orders = ref([])
const suppliers = ref([])
const ingredients = ref([])
const supplierIngredients = ref([])
const detailOrder = ref(null)
const form = reactive({
  orderNo: `PO${new Date().toISOString().slice(0, 10).replaceAll('-', '')}001`,
  supplierId: null,
  expectedDate: '',
  remark: '',
  items: []
})
const line = reactive({ ingredientId: null, quantity: 1, unitPrice: 0 })

const columns = [
  { key: 'orderNo', label: '订单号' },
  { key: 'supplierName', label: '供应商' },
  { key: 'expectedDate', label: '预计到货' },
  { key: 'status', label: '状态' },
  { key: 'totalAmount', label: '金额' },
  { key: 'actions', label: '操作' }
]
const lineColumns = [
  { key: 'ingredientName', label: '原料' },
  { key: 'quantity', label: '数量' },
  { key: 'unitPrice', label: '单价' },
  { key: 'amount', label: '小计' },
  { key: 'actions', label: '操作' }
]

const filteredIngredients = computed(() => {
  if (!form.supplierId) return []
  return supplierIngredients.value
})

function statusText(status) {
  const map = { draft: '草稿', approved: '已审批', received: '已到货', cancelled: '已取消' }
  return map[status] || status
}

function ingredientName(id) {
  return ingredients.value.find((item) => item.id === id)?.name || '-'
}

async function onSupplierChange() {
  line.ingredientId = null
  form.items = []
  if (form.supplierId) {
    const res = await inventoryApi.bySupplier(form.supplierId)
    supplierIngredients.value = res.data
  } else {
    supplierIngredients.value = []
  }
}

function addLine() {
  if (!line.ingredientId || !line.quantity || !form.supplierId) return
  form.items.push({ id: Date.now(), ...line })
  Object.assign(line, { ingredientId: null, quantity: 1, unitPrice: 0 })
}

function removeLine(id) {
  const idx = form.items.findIndex((item) => item.id === id)
  if (idx >= 0) form.items.splice(idx, 1)
}

function showDetail(order) {
  detailOrder.value = order
}

async function loadOrders() {
  const res = await ordersApi.list()
  orders.value = res.data
}

async function submitOrder() {
  if (!form.supplierId || !form.items.length) return
  try {
    await ordersApi.create({ ...form })
    Object.assign(form, {
      orderNo: `PO${new Date().toISOString().slice(0, 10).replaceAll('-', '')}${Date.now()
        .toString()
        .slice(-3)}`,
      supplierId: null,
      expectedDate: '',
      remark: '',
      items: []
    })
    supplierIngredients.value = []
    await loadOrders()
  } catch (err) {
    alert(err?.response?.data?.error || '创建订单失败')
  }
}

async function changeStatus(order, status) {
  await ordersApi.updateStatus(order.id, status)
  await loadOrders()
}

onMounted(async () => {
  const [optionsRes] = await Promise.all([inventoryApi.options(), loadOrders()])
  ingredients.value = optionsRes.data.ingredients
  suppliers.value = optionsRes.data.suppliers
})
</script>

<style scoped>
.form-panel {
  margin-bottom: 24px;
}

.line-editor {
  display: flex;
  gap: 12px;
  margin: 16px 0;
  flex-wrap: wrap;
}

.line-editor select,
.line-editor input {
  flex: 1;
  min-width: 140px;
}

.line-editor button {
  white-space: nowrap;
}

.modal-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: #fff;
  border-radius: 8px;
  width: 90%;
  max-width: 640px;
  max-height: 80vh;
  overflow: auto;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #eee;
}

.modal-header h3 {
  margin: 0;
}

.modal-body {
  padding: 20px;
}

.modal-body p {
  margin: 8px 0;
}

.detail-table {
  width: 100%;
  border-collapse: collapse;
  margin: 16px 0;
}

.detail-table th,
.detail-table td {
  border: 1px solid #eee;
  padding: 8px 12px;
  text-align: left;
}

.detail-table th {
  background: #f8f9fa;
}

.total-row {
  text-align: right;
  font-size: 16px;
}

.link-btn {
  background: none;
  border: none;
  color: #3b82f6;
  cursor: pointer;
  padding: 4px 8px;
}

.link-btn:hover {
  text-decoration: underline;
}

select:disabled,
input:disabled,
button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
