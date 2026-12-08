<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import TransportForm from '../components/TransportForm.vue';
import TransportBilling from '../components/TransportBilling.vue';
import type { Fare, Rider, Service, TransportMode, TransportWorkspace } from '../types';
const session = useSession(),
  data = useResource<TransportWorkspace>(),
  command = useCommand(),
  mode = ref<TransportMode | ''>(''),
  record = ref<Rider | Service>(),
  recordKind = ref<'Rider' | 'Service'>('Rider'),
  reason = ref('');
const canEdit = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal', 'Transport'].includes(r)),
);
const canApprove = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
const actions: { mode: TransportMode; label: string }[] = [
  { mode: 'route', label: 'Create route' },
  { mode: 'service', label: 'Assign vehicle & driver' },
  { mode: 'fare', label: 'Propose a fare' },
  { mode: 'rider', label: 'Assign a rider' },
];
async function load() {
  await data.load('transport.workspace', { campus: session.selected });
}
function open(next: TransportMode, row?: Rider | Service, kind: 'Rider' | 'Service' = 'Rider') {
  mode.value = next;
  record.value = row;
  recordKind.value = kind;
}
function routeName(name: string) {
  return data.data.value?.routes.find((r) => r.name === name)?.title || name;
}
async function review(fare: Fare, action: string) {
  if (
    await command.send('transport.review_fare', {
      campus: session.selected,
      fare: fare.name,
      expected_revision: fare.revision,
      action,
      reason: reason.value,
    })
  ) {
    reason.value = '';
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A dependable way to school."
    description="Dated routes, safe capacity and approved fares for students and staff."
    ><RouterLink class="button secondary" to="/fleet">Fleet & drivers</RouterLink></PageHeading
  ><NoticeBanner :message="command.error.value" kind="error" />
  <div v-if="canEdit" class="form-actions">
    <button v-for="a in actions" :key="a.mode" class="button secondary" @click="open(a.mode)">
      {{ a.label }}
    </button>
  </div>
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><TransportForm
        v-if="mode"
        :key="mode + (record?.name || '')"
        :mode="mode"
        :workspace="data.data.value"
        :record="record"
        :record-kind="recordKind"
        @cancel="mode = ''"
        @saved="
          mode = '';
          load();
        "
      />
      <section class="section-panel commerce-form homework-form">
        <h2>Routes & stops</h2>
        <article v-for="r in data.data.value.routes" :key="r.name">
          <strong>{{ r.title }} · {{ r.route_code }}</strong>
          <p class="form-help">
            {{ r.stops.map((s) => s.title + ' ' + s.pickup_time).join(' · ') }}
          </p>
        </article>
        <p v-if="!data.data.value.routes.length">
          Create a route, assign its vehicle and driver, then approve fares before adding riders.
        </p>
      </section>
      <section class="section-panel commerce-form homework-form">
        <h2>Vehicle service</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Route / vehicle</th>
                <th>Dates</th>
                <th>State</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in data.data.value.services" :key="s.name">
                <td>
                  {{ routeName(s.route) }}<small>{{ s.vehicle }}</small>
                </td>
                <td>{{ s.from_date }} → {{ s.to_date }}</td>
                <td>{{ s.state }}</td>
                <td>
                  <div v-if="canEdit && s.state === 'Active'" class="form-actions">
                    <button class="button quiet" @click="open('replace', s, 'Service')">
                      Replace service</button
                    ><button class="button quiet" @click="open('end', s, 'Service')">
                      Change end
                    </button>
                  </div>
                </td>
              </tr>
              <tr v-if="!data.data.value.services.length">
                <td colspan="4" class="table-empty">No vehicle service assigned.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="section-panel commerce-form homework-form">
        <h2>Fares & approvals</h2>
        <label v-if="canApprove" class="correction-field"
          >Fare review reason<input v-model="reason" minlength="5" maxlength="500"
        /></label>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Route / stop</th>
                <th>Rider</th>
                <th>Fare</th>
                <th>Effective policy</th>
                <th>State / review</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="f in data.data.value.fares" :key="f.name">
                <td>
                  {{ routeName(f.route) }}<small>{{ f.stop_code }}</small>
                </td>
                <td>{{ f.rider_kind }}</td>
                <td>{{ money(f.amount) }}/month</td>
                <td>
                  {{ f.effective_from
                  }}<small>{{ f.proration }} · months {{ f.billable_months.join(', ') }}</small>
                  <details>
                    <summary>Policy reference</summary>
                    {{ f.policy_reference }}
                  </details>
                </td>
                <td>
                  {{ f.state }}
                  <div
                    v-if="
                      canApprove && f.state === 'Pending' && f.requested_by !== data.data.value.user
                    "
                    class="form-actions"
                  >
                    <button
                      class="button secondary"
                      :disabled="command.busy.value || reason.length < 5"
                      @click="review(f, 'Approve')"
                    >
                      Approve fare</button
                    ><button
                      class="button quiet"
                      :disabled="command.busy.value || reason.length < 5"
                      @click="review(f, 'Reject')"
                    >
                      Reject
                    </button>
                  </div>
                </td>
              </tr>
              <tr v-if="!data.data.value.fares.length">
                <td colspan="5" class="table-empty">No fare proposals yet.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="section-panel commerce-form homework-form">
        <h2>Rider assignments</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Rider</th>
                <th>Route / stop</th>
                <th>Dates</th>
                <th>State</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in data.data.value.riders" :key="r.name">
                <td>
                  {{
                    r.rider_kind === 'Student'
                      ? data.data.value.students.find((s) => s.student === r.student)?.student_name
                      : data.data.value.employees.find((e) => e.employee === r.employee)
                          ?.employee_name
                  }}<small>{{ r.rider_kind }}</small>
                </td>
                <td>
                  {{ routeName(r.route) }}<small>{{ r.stop_code }}</small>
                </td>
                <td>{{ r.from_date }} → {{ r.to_date }}</td>
                <td>{{ r.state }}</td>
                <td>
                  <button
                    v-if="canEdit && r.state === 'Active'"
                    class="button quiet"
                    @click="open('end', r, 'Rider')"
                  >
                    Change end
                  </button>
                </td>
              </tr>
              <tr v-if="!data.data.value.riders.length">
                <td colspan="5" class="table-empty">No riders assigned.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <TransportBilling :workspace="data.data.value" @saved="load" /> </template
  ></RequestState>
</template>
