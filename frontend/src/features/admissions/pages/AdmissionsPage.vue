<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue';
import { Plus, Search } from 'lucide-vue-next';
import { RouterLink, useRoute } from 'vue-router';
import { command, newKey } from '@/shared/api/client';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import PolicyForm from '../components/PolicyForm.vue';
import { PrivateDocuments } from '@/features/documents';
import type { Application, AdmissionsWorkspace } from '../types';
const session = useSession();
const route = useRoute();
const workspace = useResource<AdmissionsWorkspace>();
const showFollowups = ref(false);
const policyForm = ref(false);
const documentsFor = ref<Application>();
const documentsPanel = ref<HTMLElement>();
const reviewPanel = ref<HTMLElement>();
let documentsTrigger: HTMLElement | undefined;
let reviewTrigger: HTMLElement | undefined;
const concession = reactive({
  discount_kind: 'Manual',
  discount_percent: '0',
  discount_reason: '',
  sibling: '',
  staff_parent: '',
});
const search = ref('');
const status = ref('All');
const success = ref('');
const enrolledClass = ref<{ schoolClass: string; joiningDate: string }>();
const error = ref('');
const busy = ref(false);
const review = ref<Application>();
const decisionError = ref('');
const decision = ref<'Approve' | 'Reject'>('Approve');
const reason = ref('');
const decisionKey = ref(newKey());
const followup = ref('');
const notes = ref('');
const followupKey = ref(newKey());
const rows = computed(
  () =>
    workspace.data.value?.applications.filter(
      (r) =>
        (status.value === 'All' || r.state === status.value) &&
        `${r.student_name} ${r.name}`.toLowerCase().includes(search.value.toLowerCase()),
    ) || [],
);
async function load() {
  await workspace.load('admissions.workspace', { campus: session.selected });
}
async function revealPanel(panel: typeof reviewPanel) {
  await nextTick();
  panel.value?.scrollIntoView({ block: 'start', behavior: 'auto' });
  panel.value?.focus({ preventScroll: true });
}
async function openDocuments(row: Application, event: Event) {
  documentsTrigger = event.currentTarget as HTMLElement;
  documentsFor.value = row;
  await revealPanel(documentsPanel);
}
async function closeDocuments() {
  documentsFor.value = undefined;
  await nextTick();
  documentsTrigger?.focus();
}
async function cancelReview() {
  review.value = undefined;
  decisionError.value = '';
  await nextTick();
  reviewTrigger?.focus();
}
async function startReview(row: Application, event: Event) {
  reviewTrigger = event.currentTarget as HTMLElement;
  review.value = row;
  decision.value = 'Approve';
  reason.value = '';
  decisionKey.value = newKey();
  decisionError.value = '';
  Object.assign(concession, {
    discount_kind: 'Manual',
    discount_percent: '0',
    discount_reason: '',
    sibling: '',
    staff_parent: '',
  });
  await revealPanel(reviewPanel);
}
async function decide() {
  if (!review.value) return;
  busy.value = true;
  decisionError.value = '';
  try {
    const result = await command<{ state: string }>('admissions.decide', {
      campus: session.selected,
      idempotency_key: decisionKey.value,
      application: review.value.name,
      expected_revision: review.value.revision,
      decision: decision.value,
      reason: reason.value,
      ...concession,
      discount_percent: concession.discount_kind === 'Manual' ? concession.discount_percent : '0',
      sibling: concession.discount_kind === 'Sibling' ? concession.sibling : null,
      staff_parent: concession.discount_kind === 'Staff' ? concession.staff_parent : null,
    });
    enrolledClass.value =
      result.state === 'Approved'
        ? { schoolClass: review.value.school_class, joiningDate: review.value.joining_date }
        : undefined;
    review.value = undefined;
    success.value = `Application ${result.state.toLowerCase()}.`;
    await load();
  } catch (e) {
    decisionError.value = e instanceof Error ? e.message : 'Could not save decision.';
    await revealPanel(reviewPanel);
  } finally {
    busy.value = false;
  }
}
async function complete() {
  busy.value = true;
  error.value = '';
  try {
    await command('admissions.complete_followup', {
      campus: session.selected,
      idempotency_key: followupKey.value,
      followup: followup.value,
      notes: notes.value,
    });
    followup.value = '';
    notes.value = '';
    success.value = 'B-Form received and follow-up completed.';
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not complete follow-up.';
  } finally {
    busy.value = false;
  }
}
onMounted(async () => {
  await load();
  const submitted = workspace.data.value?.applications.find(
    (row) => row.name === route.query.application,
  );
  if (submitted) {
    search.value = submitted.student_name;
    if (submitted.state === 'Applied')
      success.value =
        'Student details saved. A school approver must approve this application before the student appears in class.';
  }
});
</script>
<template>
  <PageHeading
    title="Admissions & approvals"
    description="Review pending students, enroll them in class, and keep optional documents together."
    ><RouterLink class="button secondary" to="/students">Student list</RouterLink
    ><RouterLink v-if="!session.state.support_read_only" class="button primary" to="/students/new"
      ><Plus :size="17" />Add student</RouterLink
    ></PageHeading
  >
  <NoticeBanner :message="success" kind="success">
    <RouterLink
      v-if="enrolledClass"
      class="button secondary"
      :to="{
        path: '/students',
        query: { class: enrolledClass.schoolClass, date: enrolledClass.joiningDate },
      }"
      >Open class student list</RouterLink
    > </NoticeBanner
  ><NoticeBanner :message="error" kind="error" />
  <RequestState :loading="workspace.loading.value" :error="workspace.error.value" @retry="load"
    ><template v-if="workspace.data.value">
      <div class="admission-guide">
        <div>
          <strong
            >{{
              workspace.data.value.applications.filter((row) => row.state === 'Applied').length
            }}
            awaiting approval</strong
          >
          <p>
            1 · Check student details → 2 · Approve and enroll → 3 · Open the class student list
          </p>
        </div>
        <span class="badge success">Documents optional</span>
      </div>
      <div class="admission-tools">
        <button
          type="button"
          class="button secondary"
          :aria-expanded="showFollowups"
          aria-controls="admission-followups"
          @click="showFollowups = !showFollowups"
        >
          B-Form follow-ups ({{ workspace.data.value.followups.length }})
        </button>
        <button
          v-if="workspace.data.value.can_configure"
          type="button"
          class="button secondary"
          :aria-expanded="policyForm"
          @click="policyForm = !policyForm"
        >
          Admission settings
        </button>
      </div>
      <PolicyForm
        v-if="policyForm"
        :version="workspace.data.value.latest_policy_version"
        :policy="workspace.data.value.policy"
        @saved="
          policyForm = false;
          load();
        "
        @cancel="policyForm = false"
      />
      <section
        v-if="documentsFor"
        id="admission-documents"
        ref="documentsPanel"
        class="admission-action-panel"
        tabindex="-1"
        aria-labelledby="admission-documents-title"
      >
        <div class="section-title-row document-panel-heading">
          <h2 id="admission-documents-title">Documents for {{ documentsFor.student_name }}</h2>
          <button type="button" class="button secondary" @click="closeDocuments">
            Close documents
          </button>
        </div>
        <PrivateDocuments :key="documentsFor.name" kind="Admission" :record="documentsFor.name" />
      </section>
      <form
        v-if="review"
        id="admission-review"
        ref="reviewPanel"
        class="inline-form admission-action-panel"
        tabindex="-1"
        aria-labelledby="admission-review-title"
        @submit.prevent="decide"
      >
        <div class="review-heading">
          <div>
            <p class="form-help">STEP 2 · REVIEW AND ENROLL</p>
            <h2 id="admission-review-title">Review {{ review.student_name }}</h2>
          </div>
          <div class="review-actions">
            <button class="button primary" :disabled="busy">
              {{
                busy
                  ? 'Saving…'
                  : decision === 'Approve'
                  ? 'Approve and enroll'
                  : 'Reject application'
              }}</button
            ><button type="button" class="button secondary" :disabled="busy" @click="cancelReview">
              Cancel
            </button>
          </div>
        </div>
        <p class="form-help">
          Approval adds this student to their class. No document upload is required.
        </p>
        <button class="button secondary" type="button" @click="openDocuments(review, $event)">
          Documents (optional)
        </button>
        <dl class="review-facts">
          <div>
            <dt>Class</dt>
            <dd>
              {{
                workspace.data.value.classes.find((c) => c.name === review?.school_class)
                  ?.class_name || 'Unavailable'
              }}
            </dd>
          </div>
          <div>
            <dt>Date of birth</dt>
            <dd>{{ review.date_of_birth || 'Not recorded' }}</dd>
          </div>
          <div>
            <dt>Joining date</dt>
            <dd>{{ review.joining_date }}</dd>
          </div>
          <div>
            <dt>Guardian</dt>
            <dd>
              {{
                workspace.data.value.guardians.find((g) => g.name === review?.guardian)
                  ?.guardian_name || 'Not linked (optional)'
              }}
            </dd>
          </div>
        </dl>
        <NoticeBanner :message="decisionError" kind="error" />
        <p class="form-help">
          {{ review.kind }} student · B-Form {{ review.b_form_status.toLowerCase() }} · Joining
          {{ review.joining_date }}
        </p>
        <div class="form-grid">
          <label
            >Decision<select v-model="decision">
              <option value="Approve">Approve and enroll</option>
              <option value="Reject">Reject application</option>
            </select></label
          ><label
            >Review note<input
              v-model="reason"
              :required="decision === 'Reject'"
              :minlength="decision === 'Reject' ? 5 : 0"
              maxlength="500"
          /></label>
        </div>
        <details v-if="decision === 'Approve' && review.kind === 'New'">
          <summary>Fee discount (optional)</summary>
          <p class="form-help">
            Requires automatic class-policy assignment and an owner or principal's review. Sibling
            and staff rates come from the approved fee policy; relationships are checked again when
            billing.
          </p>
          <div class="form-grid two">
            <label
              >Discount kind<select v-model="concession.discount_kind">
                <option>Manual</option>
                <option>Sibling</option>
                <option>Staff</option>
              </select></label
            ><label v-if="concession.discount_kind === 'Manual'"
              >Discount percent<input
                v-model="concession.discount_percent"
                type="number"
                min="0"
                max="100"
                step="0.01" /></label
            ><label v-if="concession.discount_kind === 'Sibling'"
              >Verified sibling student ID<input v-model="concession.sibling" /></label
            ><label v-if="concession.discount_kind === 'Staff'"
              >Staff parent employee ID<input v-model="concession.staff_parent" /></label
            ><label
              >Concession approval evidence<input
                v-model="concession.discount_reason"
                maxlength="500"
            /></label>
          </div>
        </details>
        <div class="footer-actions">
          <button class="button primary" :disabled="busy">
            {{
              busy
                ? 'Saving…'
                : decision === 'Approve'
                ? 'Approve and enroll'
                : 'Reject application'
            }}</button
          ><button class="button secondary" type="button" :disabled="busy" @click="cancelReview">
            Cancel
          </button>
        </div>
      </form>
      <section v-if="showFollowups" id="admission-followups" class="section-panel followups-panel">
        <p v-if="!workspace.data.value.followups.length" class="form-help">
          No B-Form follow-ups are pending.
        </p>
        <div class="section-title-row">
          <h2>Keep an eye on these</h2>
          <span class="badge pending">{{ workspace.data.value.followups.length }} follow-ups</span>
        </div>
        <div v-for="task in workspace.data.value.followups" :key="task.name" class="followup-row">
          <div>
            <strong>{{ task.title }}</strong
            ><small>Due {{ task.due_date }}</small>
          </div>
          <button
            class="text-link"
            @click="
              followup = task.name;
              notes = '';
              followupKey = newKey();
            "
          >
            Mark received
          </button>
        </div>
        <form v-if="followup" class="inline-form" @submit.prevent="complete">
          <label
            >Document check note<input
              v-model="notes"
              required
              minlength="3"
              maxlength="500"
              placeholder="Who checked the document, and when?"
          /></label>
          <div class="footer-actions">
            <button class="button primary" :disabled="busy">Confirm received</button
            ><button class="button secondary" type="button" @click="followup = ''">Cancel</button>
          </div>
        </form>
      </section>
      <div class="list-toolbar">
        <label class="search-input"
          ><Search :size="17" /><input
            v-model="search"
            aria-label="Find an application"
            placeholder="Find a student…" /></label
        ><label class="compact-filter"
          >Status<select v-model="status">
            <option>All</option>
            <option value="Applied">Awaiting approval</option>
            <option>Approved</option>
            <option>Rejected</option>
          </select></label
        >
      </div>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Applicant</th>
              <th>Joining</th>
              <th>Type</th>
              <th>B-Form</th>
              <th>Status</th>
              <th><span class="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.name">
              <td>
                <strong>{{ row.student_name }}</strong
                ><small>{{ row.applicant }}</small>
              </td>
              <td data-label="Joining date">{{ row.joining_date }}</td>
              <td data-label="Student type">{{ row.kind }}</td>
              <td data-label="B-Form">{{ row.b_form_status }}</td>
              <td data-label="Status">
                <span :class="['badge', row.state === 'Approved' ? 'success' : 'pending']">{{
                  row.state === 'Applied' ? 'Awaiting approval' : row.state
                }}</span>
              </td>
              <td>
                <div class="applicant-actions">
                  <button
                    type="button"
                    class="button secondary"
                    :aria-expanded="documentsFor?.name === row.name"
                    aria-controls="admission-documents"
                    @click="openDocuments(row, $event)"
                  >
                    Documents (optional)
                  </button>
                  <button
                    v-if="row.state === 'Applied' && workspace.data.value.can_approve"
                    type="button"
                    class="button primary"
                    :aria-expanded="review?.name === row.name"
                    aria-controls="admission-review"
                    :disabled="busy"
                    @click="startReview(row, $event)"
                  >
                    Review
                  </button>
                  <RouterLink
                    v-else-if="row.student"
                    class="button secondary"
                    :to="`/students/${row.student}`"
                  >
                    View student
                  </RouterLink>
                </div>
              </td>
            </tr>
            <tr v-if="!rows.length">
              <td class="table-empty" colspan="6">
                No applications in this view. Use Add student to get started.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template></RequestState
  >
</template>
<style scoped>
.data-table-wrap {
  position: relative;
}
.applicant-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.applicant-actions .button {
  min-height: 36px;
  white-space: nowrap;
}
.admission-action-panel {
  scroll-margin-block-start: 24px;
}
.admission-action-panel:focus {
  outline: 2px solid var(--primary, #197a6b);
  outline-offset: 4px;
}
.document-panel-heading {
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}
.admission-guide {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 24px;
  margin-bottom: 20px;
  background: #e8f1e9;
  border-radius: 12px;
}
.admission-guide p {
  margin: 8px 0 0;
  color: #49685e;
}
.admission-tools,
.review-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.admission-tools {
  margin-bottom: 24px;
}
.review-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.review-facts {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 16px;
  padding: 16px 0;
}
.review-facts dt {
  color: #60756d;
  font-size: 0.8125rem;
}
.review-facts dd {
  margin: 4px 0 0;
  font-weight: 600;
}
@media (max-width: 640px) {
  .data-table thead {
    display: none;
  }
  .data-table,
  .data-table tbody {
    display: block;
    min-width: 0;
  }
  .data-table tr {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 16px;
    padding: 20px 16px;
    border-top: 1px solid var(--line);
  }
  .data-table tr:first-child {
    border-top: 0;
  }
  .data-table td {
    padding: 0;
    border: 0;
    min-width: 0;
    overflow-wrap: anywhere;
  }
  .data-table td:first-child,
  .data-table td:last-child {
    grid-column: 1 / -1;
  }
  .data-table td[data-label]::before {
    content: attr(data-label);
    display: block;
    color: var(--muted);
    font-size: 11px;
    margin-bottom: 6px;
  }
}
</style>
