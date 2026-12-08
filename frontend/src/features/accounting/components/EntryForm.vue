<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { computed, reactive, watch } from 'vue';
import { useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { useResource } from '@/shared/api/resource';
import { money, schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { AccountingWorkspace, Balances, RequestEntry } from '../types';
const props = defineProps<{ workspace: AccountingWorkspace }>();
const session = useSession(),
  command = useCommand(),
  balances = useResource<Balances>(),
  router = useRouter();
const today = schoolToday(session.campus?.timezone);
const form = reactive<RequestEntry>({
  kind: 'Expense',
  posting_date: today,
  source_reference: '',
  reason: '',
  amount: 0,
  student: null,
  account: null,
  method: 'Cash',
  payment_reference: '',
  source_document: null,
  due_date: today,
  lines: [
    { account: '', debit: 0, credit: 0 },
    { account: '', debit: 0, credit: 0 },
  ],
});
const needsStudent = computed(() =>
  ['Opening', 'AdvanceRefund', 'CreditRefund'].includes(form.kind),
);
const allowed = computed(() =>
  props.workspace.accounts.filter((a) => props.workspace.policy?.journal_accounts.includes(a.name)),
);
watch(
  () => [form.kind, form.student],
  async () => {
    form.source_document = null;
    if (form.student && needsStudent.value)
      await balances.load('accounting.balances', {
        campus: session.selected,
        student: form.student,
      });
  },
);
async function save() {
  const entry = {
    ...form,
    student: needsStudent.value ? form.student : null,
    account: form.kind === 'Expense' ? form.account : null,
    due_date: form.kind === 'Opening' ? form.due_date : null,
    lines: form.kind === 'Journal' ? form.lines : [],
  };
  const result = await command.send<{ request: string }>('accounting.create', {
    campus: session.selected,
    entry,
  });
  if (result) {
    session.dirty = false;
    await router.push('/accounting/' + result.request);
  }
}
</script>
<template>
  <form
    class="section-panel commerce-form homework-form"
    @submit.prevent="save"
    @input="session.dirty = true"
  >
    <h2>Prepare an accounting request</h2>
    <NoticeBanner :message="command.error.value || balances.error.value" kind="error" />
    <p class="form-help">
      No money moves until a second authorized person reviews and approves the request. Use the
      original source reference to prevent duplicate entries.
    </p>
    <div class="form-grid two">
      <label
        >Entry type<select v-model="form.kind">
          <option value="Expense">Cash or bank expense</option>
          <option value="Journal">General journal</option>
          <option value="Opening">Imported opening receivable</option>
          <option value="CreditRefund">Refund an unused credit note</option>
          <option value="AdvanceRefund">Refund an unallocated advance</option>
          <option value="Reverse">Reverse an approved posting</option>
        </select></label
      ><label
        >Posting date<input v-model="form.posting_date" type="date" :max="today" required
      /></label>
    </div>
    <RecordSelect
      v-model="form.student"
      label="Student account"
      kind="Student"
      purpose="accounting"
      v-if="needsStudent"
    />
    <label v-if="form.kind === 'Expense'"
      >Expense account<select v-model="form.account" required>
        <option :value="null">Choose expense account</option>
        <option
          v-for="account in allowed.filter((a) => a.root_type === 'Expense')"
          :key="account.name"
          :value="account.name"
        >
          {{ account.account_name }}
        </option>
      </select></label
    >
    <label v-if="form.kind === 'AdvanceRefund'"
      >Advance receipt<select
        v-model="form.source_document"
        required
        :disabled="balances.loading.value"
      >
        <option :value="null">Choose available advance</option>
        <option
          v-for="receipt in balances.data.value?.advances"
          :key="receipt.name"
          :value="receipt.name"
        >
          {{ receipt.name }} · {{ money(receipt.unallocated_amount) }}
        </option>
      </select></label
    >
    <label v-if="form.kind === 'CreditRefund'"
      >Credit note<select
        v-model="form.source_document"
        required
        :disabled="balances.loading.value"
      >
        <option :value="null">Choose available credit</option>
        <option
          v-for="invoice in balances.data.value?.invoices.filter((i) => i.is_return)"
          :key="invoice.name"
          :value="invoice.name"
        >
          {{ invoice.name }} · {{ money(-invoice.outstanding_amount) }}
        </option>
      </select></label
    >
    <label v-if="form.kind === 'Reverse'"
      >Approved posting<select v-model="form.source_document" required>
        <option :value="null">Choose posting</option>
        <option
          v-for="request in workspace.requests.filter(
            (r) => r.state === 'Posted' && r.kind !== 'Reverse',
          )"
          :key="request.name"
          :value="request.name"
        >
          {{ request.kind }} · {{ request.document_name }} · {{ money(request.amount) }}
        </option>
      </select></label
    >
    <label v-if="form.kind === 'Opening'"
      >Original due date<input
        v-model="form.due_date"
        type="date"
        :min="form.posting_date"
        required
    /></label>
    <template v-if="form.kind === 'Journal'"
      ><fieldset v-for="(line, i) in form.lines" :key="i" class="form-grid">
        <legend>Journal line {{ i + 1 }}</legend>
        <label
          >Account<select v-model="line.account" required>
            <option value="">Choose account</option>
            <option v-for="account in allowed" :key="account.name" :value="account.name">
              {{ account.account_name }}
            </option>
          </select></label
        ><label
          >Debit<input
            v-model.number="line.debit"
            type="number"
            min="0"
            step="0.01"
            required /></label
        ><label
          >Credit<input
            v-model.number="line.credit"
            type="number"
            min="0"
            step="0.01"
            required /></label
        ><button
          v-if="form.lines.length > 2"
          type="button"
          class="button secondary"
          @click="form.lines.splice(i, 1)"
        >
          Remove line {{ i + 1 }}
        </button>
      </fieldset>
      <button
        v-if="form.lines.length < 30"
        class="button secondary"
        type="button"
        @click="form.lines.push({ account: '', debit: 0, credit: 0 })"
      >
        Add journal line
      </button></template
    >
    <label v-else-if="form.kind !== 'Reverse'"
      >Amount · PKR<input
        v-model.number="form.amount"
        type="number"
        min="0.01"
        max="10000000"
        step="0.01"
        required
    /></label>
    <template v-if="['Expense', 'CreditRefund', 'AdvanceRefund'].includes(form.kind)"
      ><label
        >Paid from<select v-model="form.method">
          <option>Cash</option>
          <option :disabled="!workspace.bank_configured">Bank</option>
        </select></label
      ><label v-if="form.method === 'Bank'"
        >Bank transaction reference<input
          v-model="form.payment_reference"
          maxlength="100"
          required /></label
    ></template>
    <label
      >Unique source reference<input
        v-model="form.source_reference"
        minlength="3"
        maxlength="100"
        required /></label
    ><label
      >Reason and supporting document reference<textarea
        v-model="form.reason"
        minlength="5"
        maxlength="500"
        required
      />
    </label>
    <button class="button primary" :disabled="command.busy.value || balances.loading.value">
      Send for approval
    </button>
  </form>
</template>
