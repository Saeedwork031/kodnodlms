<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { PayrollWorkspace } from '../types';
const props = defineProps<{ workspace: PayrollWorkspace }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession(),
  command = useCommand();
const reference = ref(''),
  timing = ref(''),
  demo = ref(props.workspace.is_demo),
  taxMode = ref('Reviewed withholding');
const accounts = reactive<Record<string, string>>({});
const fields = [
  ['expense_account', 'Salary expense', 'Expense'],
  ['payable_account', 'Payroll payable', 'Liability'],
  ['deposit_account', 'Employee deposits', 'Liability'],
  ['advance_account', 'Salary advances', 'Asset'],
  ['transport_account', 'Staff transport income', 'Income'],
  ['tax_account', 'Withholding payable', 'Liability'],
  ['cash_account', 'Payment cash or bank', 'Asset'],
];
async function save() {
  const payload = {
    campus: session.selected,
    policy_reference: reference.value,
    deposit_timing: timing.value,
    ...(!demo.value ? { ...accounts, tax_mode: taxMode.value } : {}),
  };
  if (await command.send(demo.value ? 'payroll.demo_setup' : 'payroll.configure', payload))
    emit('saved');
}
</script>
<template>
  <section class="section-panel commerce-form homework-form">
    <h2>Approve payroll configuration</h2>
    <p>
      Choose the accounts and policy before preparing salaries. Employee deposits remain a separate
      liability.
    </p>
    <NoticeBanner :message="command.error.value" kind="error" />
    <form class="homework-form" @submit.prevent="save">
      <label v-if="workspace.is_demo" class="check-label"
        ><input v-model="demo" type="checkbox" />Create synthetic payroll accounts with zero
        tax</label
      >
      <div v-if="!demo" class="form-grid">
        <label v-for="field in fields" :key="field[0]"
          >{{ field[1] }}
          <select v-model="accounts[field[0]!]" required>
            <option value="">Choose an account</option>
            <option
              v-for="a in workspace.accounts.filter((a) => a.root_type === field[2])"
              :key="a.name"
            >
              {{ a.name }}
            </option>
          </select>
        </label>
      </div>
      <p v-if="!demo" class="form-help">
        Every employee requires a reviewed withholding amount and reason in each payroll preview.
      </p>
      <label
        >First deposit deduction<select v-model="timing" required>
          <option value="">Choose approved timing</option>
          <option>Confirmation month</option>
          <option>Next full month</option>
        </select></label
      >
      <label
        >Approved policy reference<textarea
          v-model="reference"
          minlength="10"
          maxlength="1000"
          required
        />
      </label>
      <button class="button primary" :disabled="command.busy.value">
        Approve payroll configuration
      </button>
    </form>
  </section>
</template>
