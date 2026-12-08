<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { schoolToday } from '@/shared/formatters';
import type { Register, SchoolClass } from '@/shared/contracts';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
const session = useSession(),
  classes = useResource<SchoolClass[]>(),
  register = useResource<Register>();
const selected = ref(''),
  day = ref(schoolToday());
async function load() {
  if (selected.value)
    await register.load('attendance.register', {
      campus: session.selected,
      school_class: selected.value,
      school_date: day.value,
    });
}
onMounted(async () => {
  const rows = await classes.load('school.classes', { campus: session.selected });
  selected.value = rows?.[0]?.name || '';
  await load();
});
</script>
<template>
  <PageHeading
    title="Classroom support."
    description="Read-only access for the school’s approved support window. Reads are recorded in the school audit."
  />
  <form class="date-range list-toolbar" @submit.prevent="load">
    <label
      >Class<select v-model="selected" required>
        <option v-for="item in classes.data.value" :key="item.name" :value="item.name">
          {{ item.class_name }}
        </option>
      </select></label
    ><label>School date<input v-model="day" type="date" required /></label
    ><button class="button primary">View register</button>
  </form>
  <RequestState
    :loading="classes.loading.value || register.loading.value"
    :error="classes.error.value || register.error.value"
    @retry="load"
    ><template v-if="register.data.value"
      ><p>
        {{
          register.data.value.state === 'Submitted'
            ? 'Submitted register'
            : 'Unmarked day — no attendance has been saved'
        }}
      </p>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Student</th>
              <th>Roll</th>
              <th>Attendance</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in register.data.value.entries" :key="row.student">
              <td>{{ row.student_name }}</td>
              <td>{{ row.roll_number }}</td>
              <td>{{ register.data.value.state === 'Submitted' ? row.attendance : 'Unmarked' }}</td>
            </tr>
          </tbody>
        </table>
      </div></template
    ></RequestState
  >
</template>
