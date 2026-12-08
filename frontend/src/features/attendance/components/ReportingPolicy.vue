<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
const emit = defineEmits<{ saved: [] }>();
const session = useSession();
const save = useCommand();
const open = ref(false);
interface Policy {
  name: string;
  version: number;
  effective_from: string;
  late_credit: string;
  excused_denominator: string;
}
const data = useResource<{ policies: Policy[]; can_approve: boolean; definition: string }>();
const form = reactive({
  effective_from: schoolToday(session.campus?.timezone),
  late_credit: 'Full',
  excused_denominator: 'Include',
  reason: '',
});
async function load() {
  await data.load('attendance.policies', { campus: session.selected });
}
async function approve() {
  const result = await save.send('attendance.configure', { ...form, campus: session.selected });
  if (result) {
    open.value = false;
    await load();
    emit('saved');
  }
}
onMounted(load);
</script>
<template>
  <section class="section-panel profile-section">
    <div class="section-title-row">
      <h2>Attendance percentage policy</h2>
      <button v-if="data.data.value?.can_approve" class="button secondary" @click="open = !open">
        Review reporting policy
      </button>
    </div>
    <NoticeBanner :message="save.error.value" kind="error" />
    <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
      ><template v-if="data.data.value">
        <p v-if="!data.data.value.policies.length" class="form-help">
          Unconfigured: daily attendance remains available. An owner or principal must approve the
          percentage policy.
        </p>
        <p v-for="p in data.data.value.policies" :key="p.name" class="record-line">
          Version {{ p.version }} · from {{ p.effective_from
          }}<span
            >Late credit: {{ p.late_credit }} · Excused days: {{ p.excused_denominator }}</span
          >
        </p>
        <p class="form-help">{{ data.data.value.definition }}</p>
      </template></RequestState
    >
    <form v-if="open" class="inline-form" @submit.prevent="approve">
      <div class="form-grid">
        <label
          >Reporting effective from<input v-model="form.effective_from" type="date" required
        /></label>
        <label
          >Late attendance credit<select v-model="form.late_credit">
            <option value="Full">Full day</option>
            <option value="None">No percentage credit</option>
          </select></label
        >
        <label
          >Excused absence denominator<select v-model="form.excused_denominator">
            <option value="Include">Include the day</option>
            <option value="Exclude">Exclude the day</option>
          </select></label
        >
        <label
          >Reporting policy reason<input
            v-model="form.reason"
            required
            minlength="5"
            maxlength="500"
        /></label>
      </div>
      <p class="form-help">
        The first approved policy may cover an existing session. Later versions start on a future
        day and preserve historical calculations.
      </p>
      <button class="button primary" :disabled="save.busy.value">Approve reporting policy</button>
    </form>
  </section>
</template>
