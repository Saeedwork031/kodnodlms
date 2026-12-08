<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
interface Mapping {
  company: string;
  cost_center: string;
  receivable_account: string;
  income_account: string;
  cash_account: string;
  bank_account: string | null;
  deposit_account: string | null;
  revision: number;
  reason: string | null;
}
interface Account {
  name: string;
  account_name: string;
  root_type: string;
  account_type: string;
}
interface Setup {
  companies: { name: string; abbr: string }[];
  current: Mapping | null;
  accounts: Account[];
  cost_centers: { name: string; cost_center_name: string }[];
  can_create_company: boolean;
  can_create_cost_center: boolean;
}
type AccountKey =
  | 'receivable_account'
  | 'income_account'
  | 'cash_account'
  | 'bank_account'
  | 'deposit_account';
const session = useSession(),
  resource = useResource<Setup>(),
  command = useCommand();
const message = ref(''),
  centerLabel = ref('');
const form = reactive({
  company: '',
  cost_center: '',
  receivable_account: '',
  income_account: '',
  cash_account: '',
  bank_account: '',
  deposit_account: '',
  expected_revision: 0,
  reason: '',
});
const year = schoolToday().slice(0, 4);
const company = reactive({
  company_name: '',
  abbreviation: '',
  country: 'Pakistan',
  currency: 'PKR',
  fiscal_start: `${year}-01-01`,
  fiscal_end: `${year}-12-31`,
  reason: '',
});
const fields: {
  key: AccountKey;
  label: string;
  root: string;
  kind?: string;
  optional?: boolean;
}[] = [
  { key: 'receivable_account', label: 'Student receivables', root: 'Asset', kind: 'Receivable' },
  { key: 'income_account', label: 'Fee income', root: 'Income' },
  { key: 'cash_account', label: 'Cash receipts', root: 'Asset', kind: 'Cash' },
  { key: 'bank_account', label: 'Bank receipts', root: 'Asset', kind: 'Bank', optional: true },
  {
    key: 'deposit_account',
    label: 'Student security-deposit liability',
    root: 'Liability',
    optional: true,
  },
];
function accounts(field: (typeof fields)[number]) {
  return (
    resource.data.value?.accounts.filter(
      (row) =>
        row.root_type === field.root &&
        (!field.kind || row.account_type === field.kind) &&
        (field.key !== 'deposit_account' ||
          !['Payable', 'Temporary', 'Tax'].includes(row.account_type)),
    ) || []
  );
}
async function load(initial = false) {
  const result = await resource.load('fees.setup_options', {
    campus: session.selected,
    ...(form.company ? { company: form.company } : {}),
  });
  if (initial && result?.current) {
    const { revision, ...mapping } = result.current;
    Object.assign(form, mapping, {
      expected_revision: revision,
      reason: '',
      bank_account: result.current.bank_account || '',
      deposit_account: result.current.deposit_account || '',
    });
    await load();
  }
}
async function chooseCompany() {
  for (const field of fields) form[field.key] = '';
  form.cost_center = '';
  await load();
}
async function createCompany() {
  const result = await command.send<{ company: string }>('fees.create_company', {
    campus: session.selected,
    ...company,
  });
  if (result) {
    session.dirty = false;
    form.company = result.company;
    message.value =
      'Legal company and chart prepared. Review and approve the campus account mappings below.';
    await load();
  }
}
async function createCenter() {
  const result = await command.send<{ cost_center: string }>('fees.create_cost_center', {
    campus: session.selected,
    company: form.company,
    label: centerLabel.value,
    reason: form.reason,
  });
  if (result) {
    session.dirty = false;
    form.cost_center = result.cost_center;
    message.value = 'Campus cost center created.';
    await load();
  }
}
async function save() {
  const result = await command.send<{ revision: number }>('fees.configure', {
    campus: session.selected,
    ...form,
    bank_account: form.bank_account || null,
    deposit_account: form.deposit_account || null,
  });
  if (result) {
    session.dirty = false;
    form.expected_revision = result.revision;
    message.value = 'Campus account mappings approved. Activate Fees in School service when ready.';
    await load();
  }
}
onMounted(() => load(true));
</script>
<template>
  <PageHeading
    title="Your school’s accounts."
    description="Prepare the legal company, review its accounts and approve the mapping for this campus."
    ><RouterLink class="button secondary" to="/fees">Fees workspace</RouterLink></PageHeading
  >
  <NoticeBanner :message="command.error.value" kind="error" /><NoticeBanner
    :message="message"
    kind="success"
  />
  <RequestState :loading="resource.loading.value" :error="resource.error.value" @retry="load">
    <template v-if="resource.data.value">
      <form
        v-if="resource.data.value.can_create_company && !resource.data.value.current"
        class="section-panel commerce-form homework-form"
        @submit.prevent="createCompany"
        @input="session.dirty = true"
      >
        <h2>Prepare a new legal company</h2>
        <p class="form-help">
          Choose the registered company name and its approved fiscal period. This pilot supports
          Pakistan and PKR. Company preparation creates a standard chart without posting any
          invoices or payments.
        </p>
        <label
          >Legal company name<input
            v-model="company.company_name"
            minlength="3"
            maxlength="80"
            required
        /></label>
        <label
          >Company abbreviation<input
            v-model="company.abbreviation"
            pattern="[A-Z0-9]{2,8}"
            maxlength="8"
            required
        /></label>
        <div class="form-grid">
          <label
            >Fiscal year starts<input v-model="company.fiscal_start" type="date" required /></label
          ><label
            >Fiscal year ends<input v-model="company.fiscal_end" type="date" required
          /></label>
        </div>
        <label
          >Company approval reference<input
            v-model="company.reason"
            minlength="10"
            maxlength="500"
            required
        /></label>
        <button class="button secondary" :disabled="command.busy.value">
          Prepare legal company
        </button>
      </form>
      <form
        class="section-panel commerce-form homework-form"
        @submit.prevent="save"
        @input="session.dirty = true"
      >
        <h2>Approve campus account mappings</h2>
        <label
          >Legal company<select
            v-model="form.company"
            :disabled="!!resource.data.value.current"
            required
            @change="chooseCompany"
          >
            <option value="">Choose approved company</option>
            <option
              v-for="item in resource.data.value.companies"
              :key="item.name"
              :value="item.name"
            >
              {{ item.name }}
            </option>
          </select></label
        >
        <p v-if="!resource.data.value.companies.length" class="form-help">
          An owner assigned to every active campus can prepare a company. Existing companies remain
          limited to your authorized setup scope.
        </p>
        <label
          >Campus cost center<select v-model="form.cost_center" required>
            <option value="">Choose this campus’s cost center</option>
            <option
              v-for="item in resource.data.value.cost_centers"
              :key="item.name"
              :value="item.name"
            >
              {{ item.cost_center_name }}
            </option>
          </select></label
        >
        <label v-for="field in fields" :key="field.key"
          >{{ field.label
          }}<select v-model="form[field.key]" :required="!field.optional">
            <option value="">{{ field.optional ? 'Not configured' : 'Choose account' }}</option>
            <option v-for="account in accounts(field)" :key="account.name" :value="account.name">
              {{ account.account_name }}
            </option>
          </select></label
        >
        <p class="form-help">
          A bank receipt or security-deposit charge remains unavailable until its account is
          configured. Student security deposits must use a dedicated liability account.
        </p>
        <label
          >Mapping approval reason<input
            v-model="form.reason"
            minlength="10"
            maxlength="500"
            required
        /></label>
        <button class="button primary" :disabled="command.busy.value">
          Approve account mappings
        </button>
        <p class="form-help">
          The legal company is fixed after setup. Receivable, deposit and cost-center changes
          require reviewed migration once transactions have been posted. Existing documents retain
          their original accounts.
        </p>
        <RouterLink to="/service">Review module activation</RouterLink>
      </form>
      <form
        v-if="form.company && resource.data.value.can_create_cost_center"
        class="section-panel commerce-form homework-form"
        @submit.prevent="createCenter"
        @input="session.dirty = true"
      >
        <h2>Add a campus cost center</h2>
        <label
          >Cost center name<input v-model="centerLabel" minlength="3" maxlength="80" required
        /></label>
        <p class="form-help">Uses the selected legal company and mapping approval reason above.</p>
        <button class="button secondary" :disabled="command.busy.value || form.reason.length < 5">
          Create campus cost center
        </button>
      </form>
    </template>
  </RequestState>
</template>
