<script setup lang="ts">
import { reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { FleetMode, FleetWorkspace, Vehicle } from '../types';
const props = defineProps<{ mode: FleetMode; workspace: FleetWorkspace; vehicle?: Vehicle }>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession(),
  command = useCommand();
const form = reactive({
  license_plate: '',
  make: '',
  model: '',
  fuel_type: 'Diesel',
  last_odometer: props.vehicle?.last_odometer ?? 0,
  capacity: props.vehicle?.capacity ?? 1,
  registration_expires: props.vehicle?.registration_expires || '',
  permit_expires: props.vehicle?.permit_expires || '',
  insurance_start: props.vehicle?.insurance_start || '',
  insurance_expires: props.vehicle?.insurance_expires || '',
  enabled: !!props.vehicle?.enabled,
  employee: '',
  from_date: '',
  to_date: '',
  date: schoolToday(session.campus?.timezone),
  odometer: props.vehicle?.last_odometer ?? 0,
  fuel_qty: '0',
  fuel_price: '0',
  service_cost: '0',
  bill_reference: '',
  new_reading: '',
  reason: '',
});
const labels: Record<FleetMode, string> = {
  new: 'Add vehicle',
  update: 'Update vehicle details',
  driver: 'Assign driver',
  log: 'Record vehicle log',
  outage: 'Record off-road dates',
  correction: 'Request odometer correction',
};
async function save() {
  const common = { campus: session.selected, vehicle: props.vehicle?.vehicle, reason: form.reason };
  let payload: Record<string, unknown>, method: string;
  switch (props.mode) {
    case 'new':
      method = 'create_vehicle';
      payload = {
        campus: session.selected,
        license_plate: form.license_plate,
        make: form.make,
        model: form.model,
        fuel_type: form.fuel_type,
        last_odometer: form.last_odometer,
        capacity: form.capacity,
        registration_expires: form.registration_expires,
        permit_expires: form.permit_expires,
        insurance_start: form.insurance_start,
        insurance_expires: form.insurance_expires,
      };
      break;
    case 'update':
      method = 'update_vehicle';
      payload = {
        ...common,
        expected_revision: props.vehicle?.revision,
        capacity: form.capacity,
        enabled: form.enabled,
        registration_expires: form.registration_expires,
        permit_expires: form.permit_expires,
        insurance_expires: form.insurance_expires,
      };
      break;
    case 'driver':
      method = 'assign_driver';
      payload = {
        ...common,
        employee: form.employee,
        from_date: form.from_date,
        to_date: form.to_date,
      };
      break;
    case 'outage':
      method = 'outage';
      payload = { ...common, from_date: form.from_date, to_date: form.to_date };
      break;
    case 'correction':
      method = 'correct_odometer';
      payload = {
        ...common,
        old_reading: props.vehicle?.last_odometer,
        new_reading: form.new_reading,
      };
      break;
    case 'log':
      method = 'record_log';
      payload = {
        ...common,
        date: form.date,
        odometer: form.odometer,
        fuel_qty: form.fuel_qty,
        fuel_price: form.fuel_price,
        service_cost: form.service_cost,
        bill_reference: form.bill_reference,
      };
      break;
  }
  if (await command.send('fleet.' + method, payload)) {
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
        <template v-if="mode === 'new'"
          ><label
            >License plate<input
              v-model="form.license_plate"
              pattern="[A-Z0-9 -]+"
              maxlength="40"
              required /></label
          ><label>Make<input v-model="form.make" minlength="2" required /></label
          ><label>Model<input v-model="form.model" required /></label
          ><label
            >Fuel type<select v-model="form.fuel_type">
              <option>Diesel</option>
              <option>Petrol</option>
            </select></label
          ><label
            >Initial odometer (km)<input
              v-model.number="form.last_odometer"
              type="number"
              min="0"
              step="1"
              required /></label
          ><label
            >Insurance starts<input v-model="form.insurance_start" type="date" required /></label
        ></template>
        <template v-if="['new', 'update'].includes(mode)"
          ><label
            >Passenger seats<input
              v-model.number="form.capacity"
              type="number"
              min="1"
              max="100"
              step="1"
              required /></label
          ><label
            >Registration expires<input
              v-model="form.registration_expires"
              type="date"
              required /></label
          ><label>Permit expires<input v-model="form.permit_expires" type="date" required /></label
          ><label
            >Insurance expires<input v-model="form.insurance_expires" type="date" required /></label
          ><label v-if="mode === 'update'" class="check-label"
            ><input v-model="form.enabled" type="checkbox" />Vehicle enabled</label
          ></template
        >
        <label v-if="mode === 'driver'"
          >Driver<select v-model="form.employee" required>
            <option value="">Choose an employee</option>
            <option v-for="e in workspace.employees" :key="e.employee" :value="e.employee">
              {{ e.employee_name }}
            </option>
          </select></label
        >
        <template v-if="['driver', 'outage'].includes(mode)"
          ><label>From date<input v-model="form.from_date" type="date" required /></label
          ><label>Through date<input v-model="form.to_date" type="date" required /></label
        ></template>
        <template v-if="mode === 'log'"
          ><label>Log date<input v-model="form.date" type="date" required /></label
          ><label
            >Odometer (km)<input
              v-model.number="form.odometer"
              type="number"
              min="0"
              step="1"
              required /></label
          ><label
            >Fuel quantity (litres)<input
              v-model="form.fuel_qty"
              type="number"
              min="0"
              step="0.001"
              required /></label
          ><label
            >Fuel unit price (PKR)<input
              v-model="form.fuel_price"
              type="number"
              min="0"
              step="0.01"
              required /></label
          ><label
            >Service bill (PKR)<input
              v-model="form.service_cost"
              type="number"
              min="0"
              step="0.01"
              required /></label
          ><label>Bill reference<input v-model="form.bill_reference" maxlength="100" /></label
        ></template>
        <label v-if="mode === 'correction'"
          >Corrected odometer (km)<input
            v-model="form.new_reading"
            type="number"
            min="0"
            step="1"
            required
        /></label>
      </div>
      <label v-if="mode !== 'new'"
        >Reason<textarea
          v-model="form.reason"
          :minlength="mode === 'correction' ? 10 : 5"
          maxlength="500"
          required
        />
      </label>
      <p v-if="mode === 'correction'" class="form-help">
        Current reading: {{ vehicle?.last_odometer }} km. Another owner or principal must approve
        this correction.
      </p>
      <div class="form-actions">
        <button class="button primary" :disabled="command.busy.value">{{ labels[mode] }}</button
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
