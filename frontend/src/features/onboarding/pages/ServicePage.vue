<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { rpc } from '@/shared/api/client';
import { downloadText } from '@/shared/api/download';
import type { SchoolService, SchoolClass } from '@/shared/contracts';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
interface ModuleState {
  key: string;
  label: string;
  route: string;
  enabled: boolean;
  revision: number;
  missing: string[];
  legacy_demo: boolean;
}
interface ServiceWorkspace {
  service: SchoolService;
  can_manage: boolean;
  can_export: boolean;
  modules: ModuleState[];
  operators: { name: string; full_name: string }[];
  grants: { name: string; operator: string; expires_at: string; active: number; reason: string }[];
  support_read_only: boolean;
  support_expires_at: string;
  foundation: string;
  classes: SchoolClass[];
}
const session = useSession(),
  router = useRouter(),
  data = useResource<ServiceWorkspace>(),
  command = useCommand();
const reason = ref(''),
  operator = ref(''),
  hours = ref(1),
  selectedClass = ref(''),
  message = ref(''),
  error = ref('');
async function load() {
  await session.bootstrap();
  await data.load('lifecycle.workspace', session.selected ? { campus: session.selected } : {});
}
async function activate(module: ModuleState) {
  const result = await command.send('lifecycle.activate', {
    campus: session.selected,
    module_key: module.key,
    enabled: !module.enabled,
    expected_revision: module.revision,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    message.value = `${module.label} ${
      module.enabled ? 'disabled' : 'activated'
    }. Historical records are retained.`;
    await load();
  }
}
async function grant() {
  const result = await command.send('lifecycle.grant_support', {
    campus: session.selected,
    operator: operator.value,
    hours: hours.value,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    message.value = 'Temporary classroom support access granted.';
    await load();
  }
}
async function revoke(name: string) {
  const result = await command.send('lifecycle.revoke_support', {
    campus: session.selected,
    grant: name,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    message.value = 'Support access revoked.';
    await load();
  }
}
async function exportClass() {
  error.value = '';
  try {
    const result = await rpc<{ filename: string; csv: string }>(
      'daymark.api.v1.imports.export_students',
      { campus: session.selected, school_class: selectedClass.value },
      { post: true },
    );
    downloadText(result.filename, result.csv);
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Export could not be downloaded.';
  }
}
async function signOut() {
  if (await session.logout()) await router.push('/login');
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="School service."
    description="Access status, campus modules and temporary classroom support."
  />
  <NoticeBanner :message="command.error.value || error" kind="error" /><NoticeBanner
    :message="message"
    kind="success"
  />
  <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load">
    <template v-if="data.data.value">
      <section class="section-panel commerce-summary">
        <h2>{{ data.data.value.service.state }} · {{ data.data.value.service.plan_name }}</h2>
        <p v-if="data.data.value.service.trial_ends_on">
          Trial ends {{ data.data.value.service.trial_ends_on }}.
        </p>
        <p>Export policy: {{ data.data.value.service.export_policy }}.</p>
        <p v-if="session.restricted">
          Contact your service administrator to restore access. School records remain stored under
          the configured retention policy.
        </p>
        <p v-else>{{ data.data.value.foundation }}</p>
        <p v-if="data.data.value.support_read_only">
          Support permits classroom reads while the school’s grant is active.
          {{
            data.data.value.support_expires_at
              ? `Access expires ${data.data.value.support_expires_at}.`
              : 'No active grant for this campus.'
          }}
        </p>
        <button class="button secondary" @click="load">Refresh access</button>
        <button v-if="!session.campus" class="button secondary" @click="signOut">Sign out</button>
      </section>
      <section
        v-if="data.data.value.can_export && session.campus"
        class="section-panel commerce-form homework-form"
      >
        <h2>Export school records</h2>
        <RouterLink to="/reports">Open authorized reports and exports</RouterLink>
        <form class="date-range" @submit.prevent="exportClass">
          <label
            >Class list<select v-model="selectedClass" required>
              <option value="">Choose class</option>
              <option v-for="item in data.data.value.classes" :key="item.name" :value="item.name">
                {{ item.class_name }} · {{ item.academic_year }}
              </option>
            </select></label
          >
          <button class="button secondary">Download class CSV</button>
        </form>
      </section>
      <template v-if="data.data.value.can_manage">
        <section class="section-panel commerce-form homework-form">
          <h2>Manage this campus</h2>
          <label
            >Reason for the next change<input
              v-model="reason"
              minlength="5"
              maxlength="500"
              placeholder="Explain the module or support change"
              @input="session.dirty = true"
          /></label>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Module</th>
                  <th>Configuration</th>
                  <th>Access</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="module in data.data.value.modules" :key="module.key">
                  <td>
                    <RouterLink :to="module.route">{{ module.label }}</RouterLink>
                  </td>
                  <td>
                    {{ module.missing.length ? module.missing.join(', ') : 'Prerequisites ready'
                    }}<small v-if="module.legacy_demo">Isolated demo default</small>
                  </td>
                  <td>
                    <button
                      class="button secondary"
                      :disabled="
                        command.busy.value ||
                        reason.length < 5 ||
                        (!module.enabled && !!module.missing.length)
                      "
                      @click="activate(module)"
                    >
                      {{ module.enabled ? 'Disable' : 'Activate' }}
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="form-help">
            Disabling a module stops new commands. Authorized historical reads and configuration
            remain available.
          </p>
        </section>
        <form
          class="section-panel commerce-form homework-form"
          @submit.prevent="grant"
          @input="session.dirty = true"
        >
          <h2>Grant temporary support</h2>
          <p>
            Approve access to classroom rosters and attendance in this campus. Every support read is
            audited. Access expires automatically.
          </p>
          <label
            >Platform operator<select v-model="operator" required>
              <option value="">Choose operator</option>
              <option
                v-for="person in data.data.value.operators"
                :key="person.name"
                :value="person.name"
              >
                {{ person.full_name }} · {{ person.name }}
              </option>
            </select></label
          >
          <p v-if="!data.data.value.operators.length" class="form-help">
            No operator account has been provisioned for this school.
          </p>
          <label
            >Access duration in hours<input
              v-model.number="hours"
              type="number"
              min="1"
              max="8"
              required
          /></label>
          <p class="form-help">Enter a reason of at least 10 characters in Manage this campus.</p>
          <button class="button primary" :disabled="command.busy.value || reason.length < 10">
            Grant read-only access
          </button>
        </form>
        <section class="section-panel commerce-summary">
          <h2>Support history</h2>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Operator</th>
                  <th>Expires</th>
                  <th>Reason</th>
                  <th>Control</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="grant in data.data.value.grants" :key="grant.name">
                  <td>{{ grant.operator }}</td>
                  <td>{{ grant.expires_at }}</td>
                  <td>{{ grant.reason }}</td>
                  <td>
                    <button
                      v-if="grant.active"
                      class="button secondary"
                      :disabled="command.busy.value || reason.length < 5"
                      @click="revoke(grant.name)"
                    >
                      Revoke</button
                    ><span v-else>Revoked</span>
                  </td>
                </tr>
                <tr v-if="!data.data.value.grants.length">
                  <td colspan="4">No support access has been granted.</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </template>
  </RequestState>
</template>
