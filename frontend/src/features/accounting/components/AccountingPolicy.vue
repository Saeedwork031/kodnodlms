<script setup lang="ts">
import { reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { AccountingWorkspace } from '../types';
const props = defineProps<{ workspace: AccountingWorkspace }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession(),
  command = useCommand();
const form = reactive({
  principal_limit: props.workspace.policy?.principal_limit ?? '',
  approval_days: props.workspace.policy?.approval_days ?? '',
  journal_accounts: props.workspace.policy?.journal_accounts ?? [],
  opening_account: props.workspace.policy?.opening_account ?? '',
  reason: '',
});
const eligible = props.workspace.accounts.filter(
  (a) =>
    ![
      'Receivable',
      'Payable',
      'Stock',
      'Fixed Asset',
      'Accumulated Depreciation',
      'Temporary',
    ].includes(a.account_type),
);
async function save() {
  const result = await command.send('accounting.configure', {
    ...form,
    opening_account: form.opening_account || null,
    campus: session.selected,
  });
  if (result) {
    session.dirty = false;
    emit('saved');
  }
}
</script>
<template>
  <form
    class="section-panel commerce-form homework-form"
    @submit.prevent="save"
    @input="session.dirty = true"
  >
    <h2>Accounting approval policy</h2>
    <NoticeBanner :message="command.error.value" kind="error" />
    <p>
      All entries require a second person. A principal may approve up to the amount below; larger
      entries require another owner. Changing the policy requires pending requests to be reviewed
      and resubmitted.
    </p>
    <div class="form-grid two">
      <label
        >Principal approval limit · PKR<input
          v-model.number="form.principal_limit"
          type="number"
          min="0"
          max="10000000"
          step="0.01"
          required /></label
      ><label
        >Approval validity · days<input
          v-model.number="form.approval_days"
          type="number"
          min="1"
          max="90"
          required
      /></label>
    </div>
    <fieldset class="month-picker">
      <legend>Accounts allowed for journals and expenses</legend>
      <label v-for="account in eligible" :key="account.name"
        ><input v-model="form.journal_accounts" type="checkbox" :value="account.name" />{{
          account.account_name
        }}</label
      >
    </fieldset>
    <label
      >Opening-balance clearing account<select v-model="form.opening_account">
        <option value="">Opening imports unavailable</option>
        <option
          v-for="account in workspace.accounts.filter((a) => a.account_type === 'Temporary')"
          :key="account.name"
          :value="account.name"
        >
          {{ account.account_name }}
        </option>
      </select></label
    >
    <label
      >Approved policy reference and reason<textarea
        v-model="form.reason"
        minlength="5"
        maxlength="500"
        required
      />
    </label>
    <button class="button primary" :disabled="command.busy.value || !form.journal_accounts.length">
      Save policy version
    </button>
  </form>
</template>
