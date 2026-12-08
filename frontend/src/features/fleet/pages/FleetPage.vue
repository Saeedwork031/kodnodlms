<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import FleetForm from '../components/FleetForm.vue';
import type { FleetWorkspace } from '../types';
const session = useSession(),
  data = useResource<FleetWorkspace>(),
  adding = ref(false),
  day = ref(schoolToday(session.campus?.timezone));
const canEdit = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal', 'Transport'].includes(r)),
);
async function load() {
  await data.load('fleet.workspace', { campus: session.selected, day: day.value });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Ready for the school run."
    description="Vehicles, drivers, maintenance and dated availability."
    ><button v-if="canEdit" class="button primary" @click="adding = true">
      Add vehicle
    </button></PageHeading
  >
  <form class="form-actions" @submit.prevent="load">
    <label>Check availability on<input v-model="day" type="date" required /></label
    ><button class="button secondary">View date</button
    ><RouterLink class="button quiet" to="/transport">Routes & fares</RouterLink>
  </form>
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><FleetForm
        v-if="adding"
        mode="new"
        :workspace="data.data.value"
        @cancel="adding = false"
        @saved="
          adding = false;
          load();
        "
      />
      <p class="form-help">
        Availability on {{ data.data.value.date }}. Expiry reminders use the dates your school
        recorded.
      </p>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Vehicle</th>
              <th>Seats</th>
              <th>Driver on date</th>
              <th>Availability</th>
              <th>Documents</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="v in data.data.value.vehicles" :key="v.vehicle">
              <td>
                <RouterLink :to="'/fleet/' + encodeURIComponent(v.vehicle)"
                  ><strong>{{ v.vehicle }}</strong></RouterLink
                ><small>{{ v.make }} {{ v.model }} · {{ v.last_odometer }} km</small>
              </td>
              <td>{{ v.capacity }}</td>
              <td>{{ v.driver_name || 'Not assigned' }}</td>
              <td>
                {{
                  !v.enabled
                    ? 'Disabled'
                    : v.off_road
                    ? 'Off-road'
                    : v.expires_in_days < 0
                    ? 'Documents expired'
                    : v.insurance_start > data.data.value.date
                    ? 'Insurance not active'
                    : !v.driver
                    ? 'Needs driver'
                    : 'Available'
                }}
              </td>
              <td>
                {{
                  v.expires_in_days < 0
                    ? 'Expired'
                    : v.expires_in_days <= 30
                    ? 'Expiry in ' + v.expires_in_days + ' days'
                    : 'Dates current'
                }}
              </td>
            </tr>
            <tr v-if="!data.data.value.vehicles.length">
              <td colspan="5" class="table-empty">
                Add a vehicle with its passenger capacity and document dates.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template></RequestState
  >
</template>
