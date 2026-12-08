<script setup lang="ts">
import { ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { SaleDetail } from '../types';
const props = defineProps<{ sale: SaleDetail }>();
const emit = defineEmits<{ saved: [message: string] }>();
const session = useSession(),
  command = useCommand(),
  reason = ref(''),
  credit = ref(''),
  invoice = ref(''),
  amount = ref(''),
  quantities = ref<Record<string, number>>({});
async function invoiceSale() {
  if (await command.send('sales.invoice', { campus: session.selected, sale: props.sale.name })) {
    emit('saved', 'Invoice posted. The delivery quantity is unchanged.');
  }
}
async function returnGoods() {
  if (
    await command.send('sales.return_goods', {
      campus: session.selected,
      sale: props.sale.name,
      reason: reason.value,
      lines: props.sale.rows
        .filter((r) => (quantities.value[r.source_line] || 0) > 0)
        .map((r) => ({ source_line: r.source_line, quantity: quantities.value[r.source_line] })),
    })
  ) {
    session.dirty = false;
    quantities.value = {};
    reason.value = '';
    emit('saved', 'Components returned to stock and credit note created.');
  }
}
async function allocate() {
  const result = await command.send<{ outstanding: string }>('sales.allocate', {
    campus: session.selected,
    student: props.sale.student,
    credit_note: credit.value,
    invoice: invoice.value,
    amount: amount.value,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    credit.value = '';
    amount.value = '';
    reason.value = '';
    emit('saved', `Credit allocated. ${money(result.outstanding)} remains due on this invoice.`);
  }
}
</script>
<template>
  <NoticeBanner :message="command.error.value" kind="error" />
  <div v-if="!sale.invoice && sale.can_invoice" class="section-panel">
    <h2>Delivery is ready to invoice</h2>
    <p>The invoice will use the original component prices.</p>
    <button class="button primary" :disabled="command.busy.value" @click="invoiceSale">
      Create linked invoice
    </button>
  </div>
  <form
    v-if="sale.invoice && sale.can_return"
    class="section-panel homework-form commerce-form"
    @submit.prevent="returnGoods"
    @input="session.dirty = true"
  >
    <h2>Return individual components</h2>
    <p class="form-help">
      Only the components received back will return to stock. Credit uses the price allocated in
      this original sale.
    </p>
    <div class="data-table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Component</th>
            <th>Returnable</th>
            <th>Return now</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in sale.rows" :key="r.source_line">
            <td>
              {{ r.title }}<small class="block-note">{{ money(r.unit_price) }} each</small>
            </td>
            <td>{{ r.available }}</td>
            <td>
              <input
                v-model.number="quantities[r.source_line]"
                :aria-label="`Return quantity for ${r.title}`"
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
    <label
      >Reason for return<textarea v-model="reason" minlength="5" maxlength="500" required /></label
    ><button class="button primary" :disabled="command.busy.value">Post return and credit</button>
  </form>
  <form
    v-if="sale.can_return && sale.credits.some((c) => c.available > 0)"
    class="section-panel homework-form commerce-form"
    @submit.prevent="allocate"
    @input="session.dirty = true"
  >
    <h2>Apply available credit</h2>
    <label
      >Credit note<select v-model="credit" required>
        <option value="">Choose credit</option>
        <option
          v-for="c in sale.credits.filter((c) => c.available > 0)"
          :key="c.name"
          :value="c.credit_note"
        >
          {{ c.credit_note }} · {{ money(c.available) }} available
        </option>
      </select></label
    ><label
      >Student's unpaid invoice<select v-model="invoice" required>
        <option value="">Choose invoice</option>
        <option v-for="i in sale.invoices" :key="i.name" :value="i.name">
          {{ i.name }} · {{ money(i.outstanding_amount) }} due · {{ i.posting_date }}
        </option>
      </select></label
    ><label
      >Credit to apply · PKR<input
        v-model="amount"
        type="number"
        min="0.01"
        step="0.01"
        required /></label
    ><label
      >Allocation reason<textarea v-model="reason" minlength="5" maxlength="500" required />
    </label>
    <p class="form-help">
      This transfers existing credit to an invoice for the same student. It does not record a cash
      receipt.
    </p>
    <button class="button primary" :disabled="command.busy.value">Apply credit</button>
  </form>
</template>
