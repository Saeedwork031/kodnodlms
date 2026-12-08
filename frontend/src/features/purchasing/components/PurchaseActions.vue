<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import { money } from '@/shared/formatters';
import type { PurchaseDetail } from '../types';
const props = defineProps<{ purchase: PurchaseDetail }>();
const emit = defineEmits<{ saved: [message: string] }>();
const session = useSession(),
  command = useCommand();
const mode = ref(props.purchase.can_receive ? 'receive' : 'bill'),
  reason = ref(''),
  receipt = ref(''),
  billNumber = ref(''),
  billDate = ref(new Date().toLocaleDateString('en-CA')),
  dueDate = ref(billDate.value),
  invoice = ref(''),
  amount = ref(''),
  method = ref('Cash'),
  reference = ref('');
const quantities = ref<Record<string, number>>({});
const availableRows = computed(() =>
  mode.value === 'receive'
    ? props.purchase.order_rows.map((r) => ({ ...r, available: r.remaining }))
    : props.purchase.receipts.find((r) => r.name === receipt.value)?.rows || [],
);
watch([mode, receipt], () => {
  quantities.value = {};
});
async function review(action: string) {
  if (
    await command.send('purchasing.review', {
      campus: session.selected,
      request: props.purchase.name,
      expected_revision: props.purchase.revision,
      action,
      reason: reason.value,
    })
  ) {
    session.dirty = false;
    emit('saved', action === 'Approve' ? 'Purchase order approved.' : 'Request rejected.');
  }
}
async function save() {
  const payload: Record<string, unknown> = {
    campus: session.selected,
    request: props.purchase.name,
  };
  if (mode.value === 'pay') {
    Object.assign(payload, {
      invoice: invoice.value,
      amount: amount.value,
      method: method.value,
      reference: reference.value,
    });
  } else {
    Object.assign(payload, {
      reason: reason.value,
      lines: availableRows.value
        .filter((r) => (quantities.value[r.source_line] || 0) > 0)
        .map((r) => ({ source_line: r.source_line, quantity: quantities.value[r.source_line] })),
    });
    if (mode.value !== 'receive') payload.receipt = receipt.value;
    if (mode.value === 'bill')
      Object.assign(payload, {
        bill_number: billNumber.value,
        bill_date: billDate.value,
        due_date: dueDate.value,
      });
  }
  const endpoint = mode.value === 'return' ? 'return_goods' : mode.value;
  if (await command.send('purchasing.' + endpoint, payload)) {
    session.dirty = false;
    quantities.value = {};
    reason.value = '';
    emit('saved', 'Purchase records saved and reconciled.');
  }
}
</script>
<template>
  <div class="section-panel homework-form commerce-form">
    <NoticeBanner :message="command.error.value" kind="error" />
    <form
      v-if="purchase.state === 'Pending' && purchase.can_approve"
      class="homework-form"
      @submit.prevent="review('Approve')"
    >
      <h2>Review this request</h2>
      <label
        >Approval or rejection reason<textarea v-model="reason" minlength="5" required />
      </label>
      <div class="form-actions">
        <button class="button primary" :disabled="command.busy.value">
          Approve and create order</button
        ><button
          class="button secondary"
          type="button"
          :disabled="command.busy.value || reason.length < 5"
          @click="review('Reject')"
        >
          Reject request
        </button>
      </div>
    </form>
    <p v-else-if="purchase.state === 'Pending'" class="empty-note">
      This request is waiting for an independent owner or principal to review it.
    </p>
    <form
      v-else-if="purchase.state === 'Approved'"
      class="homework-form"
      @submit.prevent="save"
      @input="session.dirty = true"
    >
      <h2>Next purchase action</h2>
      <label
        >Action<select v-model="mode">
          <option v-if="purchase.can_receive" value="receive">Receive supplies</option>
          <option v-if="purchase.can_receive" value="return">Return unbilled supplies</option>
          <option v-if="purchase.can_pay" value="bill">Record supplier invoice</option>
          <option v-if="purchase.can_pay" value="pay">Pay supplier</option>
        </select></label
      >
      <template v-if="mode === 'pay'"
        ><label
          >Supplier invoice<select v-model="invoice" required>
            <option value="">Choose unpaid invoice</option>
            <option
              v-for="i in purchase.invoices.filter(
                (i) => i.docstatus === 1 && i.outstanding_amount > 0,
              )"
              :key="i.name"
              :value="i.name"
            >
              {{ i.bill_no }} · {{ money(i.outstanding_amount) }} due
            </option>
          </select></label
        >
        <div class="form-grid">
          <label
            >Amount · PKR<input
              v-model="amount"
              type="number"
              min="0.01"
              step="0.01"
              required /></label
          ><label
            >Payment method<select v-model="method">
              <option>Cash</option>
              <option>Bank</option>
            </select></label
          >
        </div>
        <label>Payment reference<input v-model="reference" minlength="3" required /></label
      ></template>
      <template v-else
        ><label v-if="mode !== 'receive'"
          >Source receipt<select v-model="receipt" required>
            <option value="">Choose receipt</option>
            <option v-for="r in purchase.receipts" :key="r.name" :value="r.name">
              {{ r.name }}
            </option>
          </select></label
        >
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Component</th>
                <th>Available</th>
                <th>Quantity for this action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in availableRows" :key="r.source_line">
                <td>{{ r.title }}</td>
                <td>{{ r.available }}</td>
                <td>
                  <input
                    v-model.number="quantities[r.source_line]"
                    :aria-label="`Quantity for ${r.title}`"
                    type="number"
                    min="0"
                    :max="r.available"
                    placeholder="0"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="mode === 'bill'" class="form-grid">
          <label
            >Supplier invoice number<input v-model="billNumber" required maxlength="80" /></label
          ><label>Supplier invoice date<input v-model="billDate" type="date" required /></label
          ><label>Payment due date<input v-model="dueDate" type="date" required /></label>
        </div>
        <label
          >Reason / receiving note<textarea
            v-model="reason"
            minlength="5"
            required
            maxlength="500"
          /></label
      ></template>
      <button class="button primary" :disabled="command.busy.value">
        {{
          mode === 'receive'
            ? 'Post receipt'
            : mode === 'return'
            ? 'Post supplier return'
            : mode === 'bill'
            ? 'Post supplier invoice'
            : 'Record supplier payment'
        }}
      </button>
    </form>
  </div>
</template>
