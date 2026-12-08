<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { command, newKey } from '@/shared/api/client';
import { useResource } from '@/shared/api/resource';
import { money, schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import { PrivateDocuments } from '@/features/documents';
import ExitAdjustment from '../components/ExitAdjustment.vue';
interface Profile {
  attendance_period: string;
  attendance: { school_date: string; attendance: string }[];
  subjects: { name: string; course_name: string }[];
  results: {
    name: string;
    exam_id: string;
    exam: string;
    exam_date: string;
    grade: string;
    total_score: string;
    maximum_score: string;
    version: number;
    promotion_eligible: boolean;
    school_class: string;
  }[];
  admissions: string[];
  receipts:
    | { name: string; posting_date: string; paid_amount: number; unallocated_amount: number }[]
    | null;
  fee_plans:
    | {
        name: string;
        policy: string;
        effective_from: string;
        effective_to: string | null;
        discount_kind: string;
        discount_percent: number;
      }[]
    | null;
  name: string;
  student_name: string;
  date_of_birth: string;
  can_manage: boolean;
  can_link: boolean;
  student_email?: string;
  enrollments: {
    name: string;
    school_class: string;
    start_date: string;
    end_date?: string;
    roll_number: number;
  }[];
  guardians: { name: string; guardian_name: string; relation: string; email?: string }[];
  events: {
    name: string;
    event_type: string;
    effective_date: string;
    reason: string;
    actor: string;
  }[];
  balances:
    | { name: string; posting_date: string; grand_total: number; outstanding_amount: number }[]
    | null;
  target_classes: {
    name: string;
    class_name: string;
    campus: string;
    campus_name: string;
    academic_year: string;
  }[];
}
const route = useRoute();
const session = useSession();
const profile = useResource<Profile>();
const showLink = ref(false);
const attendancePeriod = ref(schoolToday().slice(0, 7));
const portalLink = reactive({
  kind: 'Guardian',
  user: '',
  guardian: '',
  verified: true,
  reason: '',
  idempotency_key: newKey(),
});
const showMove = ref(false);
const busy = ref(false);
const error = ref('');
const success = ref('');
const form = reactive({
  action: 'Transfer',
  effective_date: schoolToday(),
  target_class: '',
  promotion_exam: '',
  reason: '',
  idempotency_key: newKey(),
});
const active = computed(() => profile.data.value?.enrollments.find((e) => !e.end_date));
async function load() {
  const result = await profile.load('students.profile', {
    campus: session.selected,
    student: String(route.params.student),
    period: attendancePeriod.value,
  });
  form.action = result?.enrollments.some((e) => !e.end_date) ? 'Transfer' : 'Readmit';
}
async function save() {
  busy.value = true;
  error.value = '';
  const target = profile.data.value?.target_classes.find((c) => c.name === form.target_class);
  try {
    const result = await command<{ state: string }>('students.transition', {
      ...form,
      campus: session.selected,
      student: String(route.params.student),
      current_enrollment: active.value?.name || null,
      target_campus: form.action === 'Leave' ? null : target?.campus,
      target_class: form.action === 'Leave' ? null : form.target_class,
    });
    success.value = `Student ${result.state.toLowerCase()}. Previous records and balances stay with their original campus.`;
    showMove.value = false;
    form.idempotency_key = newKey();
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not save enrollment change.';
  } finally {
    busy.value = false;
  }
}
async function saveLink() {
  busy.value = true;
  error.value = '';
  try {
    await command('identity.student_link', {
      ...portalLink,
      campus: session.selected,
      student: String(route.params.student),
      guardian: portalLink.kind === 'Guardian' ? portalLink.guardian : null,
    });
    success.value = portalLink.verified
      ? 'Portal relationship verified. The user can sign in again to see this student.'
      : 'Portal relationship revoked.';
    showLink.value = false;
    portalLink.idempotency_key = newKey();
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not update relationship.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    :title="profile.data.value?.student_name || 'Student profile'"
    description="A clear history of each step through school."
    ><button
      v-if="profile.data.value?.can_link"
      class="button secondary"
      @click="showLink = !showLink"
    >
      Portal access</button
    ><button
      v-if="profile.data.value?.can_manage"
      class="button secondary"
      @click="showMove = !showMove"
    >
      Change enrollment
    </button></PageHeading
  >
  <NoticeBanner :message="error" kind="error" /><NoticeBanner :message="success" kind="success" />
  <RequestState :loading="profile.loading.value" :error="profile.error.value" @retry="load"
    ><template v-if="profile.data.value">
      <div class="profile-details section-panel">
        <div>
          <p class="eyebrow">ADMISSION ID</p>
          <strong>{{ profile.data.value.name }}</strong>
        </div>
        <div>
          <p class="eyebrow">DATE OF BIRTH</p>
          <strong>{{ profile.data.value.date_of_birth }}</strong>
        </div>
        <div v-for="guardian in profile.data.value.guardians" :key="guardian.name">
          <p class="eyebrow">{{ guardian.relation }}</p>
          <strong>{{ guardian.guardian_name }}</strong>
        </div>
      </div>
      <form v-if="showMove" class="inline-form" @submit.prevent="save">
        <h2>Plan the next step</h2>
        <div class="form-grid">
          <label
            >Change<select v-model="form.action">
              <option v-if="active" value="Transfer">Transfer to another class or campus</option>
              <option v-if="active" value="Promote">Promote to the next class</option>
              <option v-if="active" value="Leave">Leave school</option>
              <option v-if="!active" value="Readmit">Readmit this student</option>
            </select></label
          ><label
            >Effective from<input
              v-model="form.effective_date"
              type="date"
              required
              :min="schoolToday()" /></label
          ><label v-if="form.action !== 'Leave'"
            >Target class<select v-model="form.target_class" required>
              <option value="" disabled>Choose class and campus</option>
              <option v-for="c in profile.data.value.target_classes" :key="c.name" :value="c.name">
                {{ c.class_name }} · {{ c.campus_name }} · {{ c.academic_year }}
              </option>
            </select></label
          ><label
            >Reason<input v-model="form.reason" required minlength="5" maxlength="500"
          /></label>
          <label v-if="form.action === 'Promote'"
            >Released promotion assessment<select v-model="form.promotion_exam" required>
              <option value="">Choose an eligible result</option>
              <option
                v-for="result in profile.data.value.results.filter(
                  (r) => r.promotion_eligible && r.school_class === active?.school_class,
                )"
                :key="result.name"
                :value="result.exam_id"
              >
                {{ result.exam }} · {{ result.grade }} · version {{ result.version }}
              </option></select
            ><small
              >The assessment's approved grading policy must explicitly permit promotion for the
              released grade.</small
            ></label
          >
        </div>
        <p class="form-help">
          The previous enrollment ends the day before this date. Fees already posted stay unchanged;
          future fee plans must be reviewed separately.
        </p>
        <button class="button primary" :disabled="busy">
          {{ busy ? 'Saving…' : 'Confirm enrollment change' }}
        </button>
      </form>
      <form v-if="showLink" class="inline-form" @submit.prevent="saveLink">
        <h2>Verify the school connection</h2>
        <div class="form-grid">
          <label
            >Account type<select v-model="portalLink.kind">
              <option>Guardian</option>
              <option>Student</option>
            </select></label
          ><label v-if="portalLink.kind === 'Guardian'"
            >Recorded guardian<select
              v-model="portalLink.guardian"
              required
              @change="
                portalLink.user =
                  profile.data.value?.guardians.find((g) => g.name === portalLink.guardian)
                    ?.email || ''
              "
            >
              <option value="" disabled>Choose guardian</option>
              <option v-for="g in profile.data.value.guardians" :key="g.name" :value="g.name">
                {{ g.guardian_name }}
              </option>
            </select></label
          ><label
            >Account email<input
              v-model="portalLink.user"
              type="email"
              required
              :placeholder="
                profile.data.value.student_email || 'Email on the student or guardian record'
              " /></label
          ><label
            >Verification note<input
              v-model="portalLink.reason"
              required
              minlength="5"
              maxlength="500" /></label
          ><label
            >Access<select v-model="portalLink.verified">
              <option :value="true">Verified access</option>
              <option :value="false">Revoke access</option>
            </select></label
          >
        </div>
        <p class="form-help">
          The account must have accepted a matching Student or Guardian role in this campus. Its
          email must match the recorded person; changing this link revokes current sessions.
        </p>
        <button class="button primary" :disabled="busy">Save verified relationship</button>
      </form>
      <section class="section-panel profile-section">
        <h2>Enrollment history</h2>
        <div
          v-for="enrollment in profile.data.value.enrollments"
          :key="enrollment.name"
          class="followup-row"
        >
          <div>
            <strong>Roll {{ enrollment.roll_number }}</strong
            ><small>{{ enrollment.start_date }} → {{ enrollment.end_date || 'Ongoing' }}</small>
          </div>
          <RouterLink
            class="text-link"
            :to="{ path: '/attendance', query: { class: enrollment.school_class } }"
            >Class register</RouterLink
          >
        </div>
      </section>
      <section class="section-panel profile-section">
        <h2>Subjects and attendance</h2>
        <p>
          {{
            profile.data.value.subjects.map((s) => s.course_name.split(' · ')[0]).join(', ') ||
            'No subjects scheduled for the authorized classes yet.'
          }}
        </p>
        <form class="form-grid two" @submit.prevent="load">
          <label>Attendance month<input v-model="attendancePeriod" type="month" required /></label>
          <div class="form-actions">
            <button class="button secondary" :disabled="profile.loading.value">Open month</button>
          </div>
        </form>
        <p class="form-help">
          Submitted daily records · {{ profile.data.value.attendance_period }}. An unmarked day is
          not counted as present or absent.
        </p>
        <div
          v-for="row in profile.data.value.attendance"
          :key="row.school_date"
          class="followup-row"
        >
          <span>{{ row.school_date }}</span
          ><strong>{{ row.attendance }}</strong>
        </div>
        <p v-if="!profile.data.value.attendance.length" class="form-help">
          No submitted daily records for this month.
        </p>
      </section>
      <section class="section-panel profile-section">
        <h2>Released results</h2>
        <p v-if="!profile.data.value.results.length" class="form-help">
          No released results are available to your role.
        </p>
        <div v-for="result in profile.data.value.results" :key="result.name" class="followup-row">
          <div>
            <strong>{{ result.exam }}</strong
            ><small>{{ result.exam_date }} · version {{ result.version }}</small>
          </div>
          <strong
            >{{ result.total_score }} / {{ result.maximum_score }} · {{ result.grade }}</strong
          >
        </div>
      </section>
      <PrivateDocuments
        v-for="admission in profile.data.value.admissions"
        :key="admission"
        kind="Admission"
        :record="admission"
      />
      <section v-if="profile.data.value.balances" class="section-panel profile-section">
        <h2>Fees in this campus</h2>
        <p v-if="!profile.data.value.balances.length" class="form-help">No posted fees yet.</p>
        <div
          v-for="invoice in profile.data.value.balances"
          :key="invoice.name"
          class="followup-row"
        >
          <div>
            <strong>{{ invoice.name }}</strong
            ><small>{{ invoice.posting_date }} · {{ money(invoice.grand_total) }} charged</small>
          </div>
          <strong>{{ money(invoice.outstanding_amount) }} due</strong>
        </div>
        <RouterLink class="text-link next-action" to="/fees">Open fees & accounts</RouterLink>
        <h3>Approved fee plans</h3>
        <p v-if="!profile.data.value.fee_plans?.length" class="form-help">
          No fee plan approved yet.
        </p>
        <div v-for="plan in profile.data.value.fee_plans" :key="plan.name" class="followup-row">
          <span>{{ plan.effective_from }} → {{ plan.effective_to || 'Ongoing' }}</span
          ><span>{{ plan.discount_kind }} concession · {{ plan.discount_percent }}%</span>
        </div>
        <h3>Receipts and advances</h3>
        <p v-if="!profile.data.value.receipts?.length" class="form-help">No posted receipts yet.</p>
        <div
          v-for="receipt in profile.data.value.receipts"
          :key="receipt.name"
          class="followup-row"
        >
          <div>
            <strong>{{ receipt.name }}</strong
            ><small
              >{{ receipt.posting_date }} ·
              {{ money(receipt.unallocated_amount) }} unallocated</small
            >
          </div>
          <strong>{{ money(receipt.paid_amount) }} received</strong>
        </div>
      </section>
      <section class="section-panel profile-section">
        <h2>Student timeline</h2>
        <p v-if="!profile.data.value.events.length" class="form-help">
          Enrollment records are shown above. New changes will appear here.
        </p>
        <div v-for="event in profile.data.value.events" :key="event.name" class="timeline-entry">
          <span class="badge success">{{ event.event_type }}</span
          ><span>{{ event.effective_date }}</span>
          <p>{{ event.reason || 'Recorded by the school' }}</p>
        </div>
      </section>
      <ExitAdjustment
        v-if="profile.data.value.can_link"
        :student="profile.data.value.name"
        :has-open-enrollment="!!active"
        @saved="load"
      /> </template
  ></RequestState>
</template>
