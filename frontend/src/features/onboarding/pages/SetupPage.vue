<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useRouter, RouterLink } from 'vue-router';
import { CheckCheck, ArrowRight, Check } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { command, newKey } from '@/shared/api/client';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const session = useSession();
const router = useRouter();
const busy = ref(false);
const error = ref('');
const stage = ref(session.campus && session.campus.setup_step < 3 ? 2 : 1);
const year = new Date().getFullYear();
const form = reactive({
  school_name: '',
  campus_name: '',
  abbreviation: '',
  academic_year: `${year}–${year + 1}`,
  starts_on: `${year}-04-01`,
  ends_on: `${year + 1}-03-31`,
  working_days: [0, 1, 2, 3, 4],
  idempotency_key: newKey(),
});
const sampleKey = newKey();
async function saveCampus() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{ campus: string }>('onboarding.campus', form);
    await session.bootstrap();
    session.switchCampus(result.campus);
    stage.value = 2;
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Setup failed.';
  } finally {
    busy.value = false;
  }
}
async function addSamples() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{ school_class: string }>('onboarding.samples', {
      campus: session.selected,
      idempotency_key: sampleKey,
    });
    await session.bootstrap();
    await router.push({ path: '/attendance', query: { class: result.school_class } });
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not create sample class.';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="setup-layout">
    <header>
      <a class="wordmark" href="/daymark/"
        ><span class="brand-icon"><CheckCheck :size="23" /></span>daymark.</a
      ><RouterLink v-if="session.campus" to="/" class="text-link">Back to my school</RouterLink>
    </header>
    <section class="setup-content">
      <ol class="setup-steps">
        <li :class="{ active: stage === 1, done: stage > 1 }">
          <span><Check v-if="stage > 1" :size="16" /><template v-else>1</template></span
          >Your campus
        </li>
        <li :class="{ active: stage === 2 }"><span>2</span>Your first class</li>
        <li><span>3</span>Your first register</li>
      </ol>
      <NoticeBanner :message="error" kind="error" /><template v-if="!session.state.can_setup"
        ><h1>Your account is ready.</h1>
        <p>Ask your school owner to assign your campus and role.</p></template
      ><template v-else-if="stage === 1"
        ><p class="eyebrow">LET’S START WITH THE BASICS</p>
        <h1>Make Daymark your school.</h1>
        <p class="page-description">Just a few details. You can set up the rest as you go.</p>
        <form class="setup-form" @submit.prevent="saveCampus">
          <label
            >School name<input
              v-model="form.school_name"
              required
              maxlength="120"
              placeholder="e.g. Crescent School"
          /></label>
          <div class="form-grid">
            <label
              >Campus name<input
                v-model="form.campus_name"
                required
                maxlength="100"
                placeholder="e.g. Lahore campus" /></label
            ><label
              >Short code<input
                v-model="form.abbreviation"
                required
                maxlength="8"
                pattern="[A-Za-z0-9]{2,8}"
                placeholder="LHR"
            /></label>
          </div>
          <label>Academic session<input v-model="form.academic_year" required /></label>
          <div class="form-grid">
            <label>Starts on<input v-model="form.starts_on" type="date" required /></label
            ><label>Ends on<input v-model="form.ends_on" type="date" required /></label>
          </div>
          <fieldset>
            <legend>School days</legend>
            <div class="day-choices">
              <label
                v-for="(day, index) in ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']"
                :key="day"
                ><input v-model="form.working_days" type="checkbox" :value="index" />{{
                  day
                }}</label
              >
            </div>
          </fieldset>
          <p class="form-help">Pilot settings: Pakistan rupees (PKR) · Asia/Karachi.</p>
          <button class="button primary" :disabled="busy">
            {{ busy ? 'Saving your campus…' : 'Save and continue' }}<ArrowRight :size="17" />
          </button></form></template
      ><template v-else
        ><p class="eyebrow">YOUR CAMPUS IS READY</p>
        <h1>A small start. A real school day.</h1>
        <p class="page-description">Add your first class, then take attendance.</p>
        <div v-if="session.campus?.is_demo" class="setup-choice">
          <span class="choice-number">08</span>
          <div>
            <h2>Try 8 sample students</h2>
            <p>
              A Grade 7 A class in your isolated demo school.<br />No messages or real charges are
              sent.
            </p>
          </div>
          <button class="button primary" :disabled="busy" @click="addSamples">
            {{ busy ? 'Adding your class…' : 'Try sample students' }}<ArrowRight :size="17" />
          </button>
        </div>
        <RouterLink class="button secondary" to="/students">Add my own class</RouterLink></template
      >
    </section>
    <footer>Everything you finish here is saved to your school.</footer>
  </main>
</template>
