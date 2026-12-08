<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import FleetForm from '../components/FleetForm.vue';
import type { FleetDetail, FleetWorkspace, FleetMode, FleetHistory } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<FleetDetail>(),
  workspace = useResource<FleetWorkspace>(),
  command = useCommand();
const mode = ref<FleetMode | ''>(''),
  reason = ref('');
const vehicle = computed(() =>
  workspace.data.value?.vehicles.find((v) => v.vehicle === route.params.vehicle),
);
const canEdit = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal', 'Transport'].includes(r)),
);
const canApprove = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
const actions: { mode: FleetMode; label: string }[] = [
  { mode: 'log', label: 'Record fuel or service' },
  { mode: 'driver', label: 'Assign driver' },
  { mode: 'outage', label: 'Record off-road dates' },
  { mode: 'correction', label: 'Correct odometer' },
  { mode: 'update', label: 'Update vehicle details' },
];
async function load() {
  await Promise.all([
    workspace.load('fleet.workspace', { campus: session.selected }),
    data.load('fleet.detail', { campus: session.selected, vehicle: route.params.vehicle }),
  ]);
}
async function review(correction: string, expected_revision: number, action: string) {
  if (
    await command.send('fleet.review_correction', {
      campus: session.selected,
      correction,
      expected_revision,
      action,
      reason: reason.value,
    })
  ) {
    reason.value = '';
    await load();
  }
}
async function cancel(kind: string, r: FleetHistory) {
  if (
    await command.send('fleet.cancel_assignment', {
      campus: session.selected,
      kind,
      record: r.name,
      expected_revision: r.revision,
      reason: reason.value,
    })
  )
    await load();
}
onMounted(load);
</script>
<template>
  <PageHeading
    :title="String(route.params.vehicle)"
    description="A traceable record of every driver, reading and recorded bill."
    ><RouterLink class="button secondary" to="/fleet">All vehicles</RouterLink></PageHeading
  >
  <NoticeBanner :message="command.error.value" kind="error" />
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value || workspace.error.value"
    @retry="load"
    ><template v-if="data.data.value && workspace.data.value && vehicle">
      <section class="section-panel commerce-form homework-form">
        <h2>{{ vehicle.make }} {{ vehicle.model }}</h2>
        <p>{{ vehicle.capacity }} passenger seats · {{ vehicle.last_odometer }} km</p>
        <p class="form-help">
          Registration: {{ vehicle.registration_expires }} · Permit: {{ vehicle.permit_expires }} ·
          Insurance: {{ vehicle.insurance_expires }}
        </p>
        <div v-if="canEdit" class="form-actions">
          <button
            v-for="a in actions"
            :key="a.mode"
            class="button secondary"
            @click="mode = a.mode"
          >
            {{ a.label }}
          </button>
        </div>
      </section>
      <FleetForm
        v-if="mode"
        :key="mode"
        :mode="mode"
        :vehicle="vehicle"
        :workspace="workspace.data.value"
        @cancel="mode = ''"
        @saved="
          mode = '';
          load();
        "
      />
      <section class="section-panel commerce-form homework-form">
        <h2>Recorded running costs</h2>
        <div class="form-grid">
          <p>
            Fuel<br /><strong>{{ money(data.data.value.fuel_cost) }}</strong>
          </p>
          <p>
            Service<br /><strong>{{ money(data.data.value.service_cost) }}</strong>
          </p>
          <p>
            Total<br /><strong>{{ money(data.data.value.recorded_cost) }}</strong>
          </p>
          <p>
            Per km<br /><strong>{{
              data.data.value.cost_per_km === null
                ? 'Unavailable'
                : money(data.data.value.cost_per_km)
            }}</strong>
          </p>
        </div>
        <p class="form-help">{{ data.data.value.distance_note }} {{ data.data.value.cost_note }}</p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Date / bill</th>
                <th>Odometer</th>
                <th>Fuel</th>
                <th>Service</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="l in data.data.value.logs" :key="l.name">
                <td>
                  {{ l.date }}<small>{{ l.invoice || 'Reading only' }} · {{ l.name }}</small>
                </td>
                <td>{{ l.last_odometer }} → {{ l.odometer }} km</td>
                <td>{{ money(l.fuel_cost || 0) }}</td>
                <td>{{ money(l.service_cost || 0) }}</td>
              </tr>
              <tr v-if="!data.data.value.logs.length">
                <td colspan="4" class="table-empty">No vehicle logs recorded.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="section-panel commerce-form homework-form">
        <h2>Assignment history & corrections</h2>
        <label v-if="canEdit" class="correction-field"
          >Review or cancellation reason<input
            v-model="reason"
            minlength="5"
            maxlength="500" /></label
        ><template
          v-for="group in [
            { kind: 'Driver', rows: data.data.value.driver_history },
            { kind: 'Outage', rows: data.data.value.outages },
          ]"
          :key="group.kind"
          ><h3>{{ group.kind === 'Driver' ? 'Drivers' : 'Off-road periods' }}</h3>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Dates</th>
                  <th>Record</th>
                  <th>State</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in group.rows" :key="r.name">
                  <td>{{ r.from_date }} → {{ r.to_date }}</td>
                  <td>
                    {{
                      r.employee
                        ? workspace.data.value.employees.find((e) => e.employee === r.employee)
                            ?.employee_name
                        : r.reason
                    }}
                  </td>
                  <td>{{ r.state }}</td>
                  <td>
                    <button
                      v-if="canEdit && r.state === 'Active'"
                      class="button quiet"
                      :disabled="command.busy.value || reason.length < 5"
                      @click="cancel(group.kind, r)"
                    >
                      Cancel if unused
                    </button>
                  </td>
                </tr>
                <tr v-if="!group.rows.length">
                  <td colspan="4" class="table-empty">No records.</td>
                </tr>
              </tbody>
            </table>
          </div></template
        >
        <h3>Odometer corrections</h3>
        <article v-for="c in data.data.value.corrections" :key="c.name" class="contract-entry">
          <strong>{{ c.old_reading }} → {{ c.new_reading }} km · {{ c.state }}</strong>
          <p>{{ c.reason }}</p>
          <div
            v-if="canApprove && c.state === 'Pending' && c.requested_by !== data.data.value.user"
            class="form-actions"
          >
            <button
              class="button secondary"
              :disabled="command.busy.value || reason.length < 5"
              @click="review(c.name, c.revision, 'Approve')"
            >
              Approve correction</button
            ><button
              class="button quiet"
              :disabled="command.busy.value || reason.length < 5"
              @click="review(c.name, c.revision, 'Reject')"
            >
              Reject
            </button>
          </div>
        </article>
        <p v-if="!data.data.value.corrections.length" class="form-help">No odometer corrections.</p>
      </section>
    </template></RequestState
  >
</template>
