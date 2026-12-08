<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { Rider, Service, TransportMode, TransportWorkspace } from '../types';
const props = defineProps<{
  mode: TransportMode;
  workspace: TransportWorkspace;
  record?: Rider | Service;
  recordKind?: 'Rider' | 'Service';
}>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession(),
  command = useCommand();
const form = reactive({
  route_code: '',
  title: '',
  route: props.record?.route || '',
  stop_code: '',
  rider_kind: 'Student',
  rider: '',
  vehicle: '',
  from_date: '',
  to_date: '',
  effective_from: '',
  amount: '',
  proration: '',
  due_day: 10,
  policy_reference: '',
  reason: '',
  ends_on: '',
});
const months = ref<number[]>([]),
  stops = ref([{ code: '', title: '', pickup_time: '' }]);
const selectedRoute = computed(() => props.workspace.routes.find((r) => r.name === form.route));
const labels: Record<TransportMode, string> = {
  route: 'Create route',
  service: 'Assign vehicle & driver',
  fare: 'Propose a fare',
  rider: 'Assign a rider',
  end: 'Change assignment end',
  replace: 'Replace vehicle service',
};
function changeRoute() {
  form.stop_code = '';
}
async function save() {
  const common = { campus: session.selected, reason: form.reason };
  let method: string, payload: Record<string, unknown>;
  switch (props.mode) {
    case 'route':
      method = 'create_route';
      payload = {
        campus: session.selected,
        route_code: form.route_code,
        title: form.title,
        stops: stops.value,
      };
      break;
    case 'service':
      method = 'assign_service';
      payload = {
        ...common,
        route: form.route,
        vehicle: form.vehicle,
        from_date: form.from_date,
        to_date: form.to_date,
      };
      break;
    case 'fare':
      method = 'propose_fare';
      payload = {
        campus: session.selected,
        route: form.route,
        stop_code: form.stop_code,
        rider_kind: form.rider_kind,
        amount: form.amount,
        effective_from: form.effective_from,
        proration: form.proration,
        billable_months: months.value,
        due_day: form.due_day,
        policy_reference: form.policy_reference,
      };
      break;
    case 'rider':
      method = 'assign_rider';
      payload = {
        ...common,
        route: form.route,
        stop_code: form.stop_code,
        rider_kind: form.rider_kind,
        student: form.rider_kind === 'Student' ? form.rider : null,
        employee: form.rider_kind === 'Employee' ? form.rider : null,
        from_date: form.from_date,
        to_date: form.to_date,
      };
      break;
    case 'end':
      method = 'end_assignment';
      payload = {
        ...common,
        kind: props.recordKind,
        record: props.record?.name,
        expected_revision: props.record?.revision,
        ends_on: form.ends_on,
      };
      break;
    case 'replace':
      method = 'replace_service';
      payload = {
        ...common,
        service: props.record?.name,
        expected_revision: props.record?.revision,
        vehicle: form.vehicle,
        effective_from: form.effective_from,
      };
      break;
  }
  if (await command.send('transport.' + method, payload)) {
    session.dirty = false;
    emit('saved');
  }
}
</script>
<template>
  <section class="section-panel commerce-form homework-form">
    <h2>{{ labels[mode] }}</h2>
    <NoticeBanner :message="command.error.value" kind="error" />
    <form class="homework-form" @submit.prevent="save" @input="session.dirty = true">
      <div class="form-grid">
        <template v-if="mode === 'route'"
          ><label
            >Route code<input
              v-model="form.route_code"
              pattern="[A-Z0-9_-]+"
              minlength="2"
              maxlength="30"
              required /></label
          ><label
            >Route name<input v-model="form.title" minlength="2" maxlength="100" required /></label
        ></template>
        <label v-if="['service', 'fare', 'rider'].includes(mode)"
          >Route<select v-model="form.route" required @change="changeRoute">
            <option value="">Choose route</option>
            <option v-for="r in workspace.routes" :key="r.name" :value="r.name">
              {{ r.title }}
            </option>
          </select></label
        >
        <template v-if="['fare', 'rider'].includes(mode)"
          ><label
            >Stop<select v-model="form.stop_code" required>
              <option value="">Choose stop</option>
              <option v-for="s in selectedRoute?.stops || []" :key="s.code" :value="s.code">
                {{ s.title }} · {{ s.pickup_time }}
              </option>
            </select></label
          ><label
            >Rider type<select v-model="form.rider_kind" @change="form.rider = ''">
              <option>Student</option>
              <option>Employee</option>
            </select></label
          ></template
        >
        <label v-if="mode === 'rider'"
          >Rider<select v-model="form.rider" required>
            <option value="">Choose rider</option>
            <template v-if="form.rider_kind === 'Student'"
              ><option v-for="s in workspace.students" :key="s.student" :value="s.student">
                {{ s.student_name }}
              </option></template
            ><template v-else
              ><option v-for="e in workspace.employees" :key="e.employee" :value="e.employee">
                {{ e.employee_name }}
              </option></template
            >
          </select></label
        >
        <label v-if="['service', 'replace'].includes(mode)"
          >Vehicle<select v-model="form.vehicle" required>
            <option value="">Choose vehicle</option>
            <option
              v-for="v in workspace.vehicles.filter((v) => v.enabled)"
              :key="v.vehicle"
              :value="v.vehicle"
            >
              {{ v.vehicle }} · {{ v.capacity }} seats
            </option>
          </select></label
        >
        <template v-if="['service', 'rider'].includes(mode)"
          ><label>From date<input v-model="form.from_date" type="date" required /></label
          ><label>Through date<input v-model="form.to_date" type="date" required /></label
        ></template>
        <label v-if="['fare', 'replace'].includes(mode)"
          >Effective from<input v-model="form.effective_from" type="date" required
        /></label>
        <template v-if="mode === 'fare'"
          ><label
            >Monthly fare (PKR)<input
              v-model="form.amount"
              type="number"
              min="0.01"
              step="0.01"
              required /></label
          ><label
            >Approved proration<select v-model="form.proration" required>
              <option value="">Choose a policy</option>
              <option>Calendar Days</option>
              <option>Service Days</option>
            </select></label
          ><label
            >Invoice due day<input
              v-model.number="form.due_day"
              type="number"
              min="1"
              max="28"
              step="1"
              required /></label
        ></template>
        <label v-if="mode === 'end'"
          >New last date<input v-model="form.ends_on" type="date" required
        /></label>
      </div>
      <template v-if="mode === 'route'"
        ><h3>Stops & pickup times</h3>
        <div v-for="(s, i) in stops" :key="i" class="form-grid">
          <label
            >Stop code<input
              v-model="s.code"
              pattern="[A-Z0-9_-]+"
              maxlength="30"
              required /></label
          ><label>Stop name<input v-model="s.title" minlength="2" maxlength="100" required /></label
          ><label>Pickup time<input v-model="s.pickup_time" type="time" required /></label
          ><button
            v-if="stops.length > 1"
            class="button quiet"
            type="button"
            @click="stops.splice(i, 1)"
          >
            Remove stop
          </button>
        </div>
        <button
          class="button secondary"
          type="button"
          :disabled="stops.length >= 50"
          @click="stops.push({ code: '', title: '', pickup_time: '' })"
        >
          Add stop
        </button>
        <p class="form-help">
          Saved routes preserve stop history. Create a new route version when stops change.
        </p></template
      >
      <template v-if="mode === 'fare'"
        ><fieldset class="month-picker">
          <legend>Billable months</legend>
          <label v-for="m in 12" :key="m" class="check-label"
            ><input v-model="months" type="checkbox" :value="m" />{{
              new Intl.DateTimeFormat('en', { month: 'short', timeZone: 'UTC' }).format(
                new Date(Date.UTC(2026, m - 1, 1)),
              )
            }}</label
          >
        </fieldset>
        <label
          >Approved policy reference<textarea
            v-model="form.policy_reference"
            minlength="10"
            maxlength="1000"
            required
          />
        </label>
        <p class="form-help">
          A separate owner or principal approves the fare. Calendar Days prorates by days in the
          month; Service Days uses the campus working calendar.
        </p></template
      >
      <label v-if="!['route', 'fare'].includes(mode)"
        >Reason<textarea v-model="form.reason" minlength="5" maxlength="500" required />
      </label>
      <p v-if="mode === 'service' || mode === 'replace'" class="form-help">
        A valid driver assignment, vehicle documents and sufficient passenger capacity must cover
        the full service interval.
      </p>
      <p v-if="mode === 'end'" class="form-help">
        Choose the day before the original start to cancel an unused assignment. Posted charges
        require a reviewed reversal or adjustment.
      </p>
      <div class="form-actions">
        <button
          class="button primary"
          :disabled="command.busy.value || (mode === 'fare' && !months.length)"
        >
          {{ labels[mode] }}</button
        ><button
          type="button"
          class="button quiet"
          @click="
            session.dirty = false;
            emit('cancel');
          "
        >
          Cancel
        </button>
      </div>
    </form>
  </section>
</template>
