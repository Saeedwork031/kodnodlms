<script setup lang="ts">
import { computed, nextTick, onUnmounted, reactive, ref, watch } from 'vue';
import { ApiError, command, newKey } from '@/shared/api/client';
import { useSession } from '@/shared/auth/session';
import { schoolToday as today } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { AdmissionsWorkspace } from '../types';
const props = defineProps<{
  workspace: AdmissionsWorkspace;
  initialClass?: string;
  enrollImmediately?: boolean;
}>();
const emit = defineEmits<{
  saved: [
    message: string,
    result: { application: string; student?: string; school_class: string; joining_date: string },
  ];
  close: [];
}>();
const session = useSession();
const busy = ref(false);
const error = ref('');
const fieldErrors = ref<Record<string, string>>({});
const formSection = ref<HTMLElement>();
const addingGuardian = ref(false);
const showGuardian = ref(false);
const showExtra = ref(false);
const showDocuments = ref(false);
const saveLabel = computed(() =>
  props.enrollImmediately ? 'Save and enroll' : 'Submit for approval',
);
const form = reactive({
  first_name: '',
  last_name: '',
  date_of_birth: '',
  school_class:
    props.workspace.classes.find((c) => c.name === props.initialClass)?.name ||
    props.workspace.classes[0]?.name ||
    '',
  application_date: today(),
  joining_date: today(),
  kind: 'New',
  guardian: '',
  relation: 'Others',
  b_form_status: 'Not required',
  source_id: '',
  idempotency_key: newKey(),
});
const guardian = reactive({ guardian_name: '', email: '', mobile: '', idempotency_key: newKey() });
const localGuardians = ref([...props.workspace.guardians]);
watch(form, () => {
  session.dirty = true;
});
watch(guardian, () => {
  session.dirty = true;
});
onUnmounted(() => {
  session.dirty = false;
});
function fieldAttributes(name: string) {
  return {
    id: `admission-${name}`,
    name,
    'aria-invalid': fieldErrors.value[name] ? ('true' as const) : undefined,
    'aria-describedby': fieldErrors.value[name] ? `admission-${name}-error` : undefined,
  };
}
function clearErrors() {
  error.value = '';
  fieldErrors.value = {};
}
function changeGuardianForm(open: boolean) {
  clearErrors();
  addingGuardian.value = open;
  showGuardian.value = true;
}
function clearFieldError(event: Event) {
  const control = event.target as HTMLInputElement | HTMLSelectElement;
  delete fieldErrors.value[control.name];
  if (['application_date', 'joining_date'].includes(control.name))
    delete fieldErrors.value.date_of_birth;
  if (!Object.keys(fieldErrors.value).length) error.value = '';
}
function showInvalidField(event: Event) {
  const control = event.target as HTMLInputElement | HTMLSelectElement;
  if (!control.name) return;
  fieldErrors.value[control.name] = control.validationMessage;
  error.value = 'Please correct the fields marked below.';
}
async function focusFirstError() {
  await nextTick();
  formSection.value?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
}
async function showSaveError(caught: unknown, fallback: string) {
  const details = caught instanceof ApiError ? caught.fields : {};
  if (
    Object.keys(details).some((name) =>
      ['application_date', 'kind', 'source_id', 'b_form_status'].includes(name),
    )
  )
    showExtra.value = true;
  if (Object.keys(details).some((name) => ['guardian', 'relation'].includes(name)))
    showGuardian.value = true;
  await nextTick();
  const controls = Array.from(
    formSection.value?.querySelectorAll<HTMLInputElement | HTMLSelectElement>('[name]') || [],
  );
  const general: string[] = [];
  for (const [name, message] of Object.entries(details)) {
    const text = message.replace(/^Value error, /, '');
    if (controls.some((control) => control.name === name)) fieldErrors.value[name] = text;
    else general.push(text);
  }
  error.value = Object.keys(fieldErrors.value).length
    ? ['Please correct the fields marked below.', ...general].join(' ')
    : general.join(' ') || (caught instanceof Error ? caught.message : fallback);
  if (error.value === 'Please check the highlighted fields.')
    error.value = 'Please review the form and try again.';
  await focusFirstError();
  if (!Object.keys(fieldErrors.value).length) formSection.value?.scrollIntoView({ block: 'start' });
}
async function saveGuardian() {
  busy.value = true;
  clearErrors();
  try {
    const result = await command<{ guardian: string }>('admissions.guardian', {
      ...guardian,
      campus: session.selected,
    });
    localGuardians.value.push({
      name: result.guardian,
      guardian_name: guardian.guardian_name,
      email_address: guardian.email,
      mobile_number: guardian.mobile,
    });
    form.guardian = result.guardian;
    changeGuardianForm(false);
    guardian.idempotency_key = newKey();
  } catch (e) {
    await showSaveError(e, 'Could not save guardian.');
  } finally {
    busy.value = false;
  }
}
async function save() {
  clearErrors();
  if (
    form.date_of_birth &&
    ((form.application_date && form.date_of_birth >= form.application_date) ||
      (form.joining_date && form.date_of_birth >= form.joining_date))
  ) {
    fieldErrors.value.date_of_birth =
      'Date of birth must be before the application date and joining date.';
    error.value = 'Please correct the fields marked below.';
    await focusFirstError();
    return;
  }
  busy.value = true;
  try {
    const result = await command<{ application: string; student?: string }>(
      props.enrollImmediately ? 'admissions.enroll' : 'admissions.apply',
      {
        ...form,
        guardian: form.guardian || null,
        campus: session.selected,
      },
    );
    session.dirty = false;
    emit(
      'saved',
      props.enrollImmediately
        ? 'Student enrolled successfully.'
        : 'Application saved. A school approver must review it before the student appears in class.',
      { ...result, school_class: form.school_class, joining_date: form.joining_date },
    );
  } catch (e) {
    await showSaveError(e, 'Could not save application.');
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section ref="formSection" class="inline-form student-form">
    <div class="section-title-row">
      <div>
        <h2>Student details</h2>
        <p class="form-help">Fill in the required details below. Documents are optional.</p>
      </div>
      <button
        v-if="addingGuardian"
        type="button"
        class="button secondary"
        :disabled="busy"
        @click="emit('close')"
      >
        Cancel
      </button>
    </div>
    <NoticeBanner :message="error" kind="error" />
    <div v-if="!addingGuardian" class="student-form-actions">
      <button type="submit" form="student-details-form" class="button primary" :disabled="busy">
        {{ busy ? 'Saving…' : saveLabel }}
      </button>
      <button type="button" class="button secondary" :disabled="busy" @click="emit('close')">
        Cancel
      </button>
      <span class="form-help">{{
        enrollImmediately
          ? 'This saves the student and adds them to the selected class.'
          : 'Your application will go to an owner, principal or coordinator.'
      }}</span>
    </div>
    <nav v-if="!addingGuardian" class="optional-actions" aria-label="Optional student details">
      <button
        type="button"
        class="button secondary"
        :aria-expanded="showGuardian"
        aria-controls="student-guardian-details"
        @click="showGuardian = !showGuardian"
      >
        Guardian (optional)
      </button>
      <button
        type="button"
        class="button secondary"
        :aria-expanded="showExtra"
        aria-controls="student-extra-details"
        @click="showExtra = !showExtra"
      >
        More details &amp; checks
      </button>
      <button
        type="button"
        class="button secondary"
        :aria-expanded="showDocuments"
        aria-controls="student-document-help"
        @click="showDocuments = !showDocuments"
      >
        Documents (optional)
      </button>
    </nav>
    <p v-if="showDocuments && !addingGuardian" id="student-document-help" class="optional-help">
      No upload is needed to enroll a student. After saving, open Admissions → Documents to keep a
      private copy if you want to.
    </p>
    <form
      v-if="addingGuardian"
      @submit.prevent="saveGuardian"
      @invalid.capture="showInvalidField"
      @input="clearFieldError"
      @change="clearFieldError"
    >
      <h3>Add a guardian</h3>
      <p class="form-help">
        For siblings, select the existing guardian. Each child keeps a separate fee account.
      </p>
      <div class="form-grid three">
        <label
          >Guardian name (required)<input
            v-model="guardian.guardian_name"
            v-bind="fieldAttributes('guardian_name')"
            required
            minlength="2"
            maxlength="120"
          /><small
            v-if="fieldErrors.guardian_name"
            id="admission-guardian_name-error"
            class="field-error"
            >{{ fieldErrors.guardian_name }}</small
          ></label
        >
        <label
          >Email (optional)<input
            v-model="guardian.email"
            v-bind="fieldAttributes('email')"
            type="email"
            maxlength="140"
          /><small v-if="fieldErrors.email" id="admission-email-error" class="field-error">{{
            fieldErrors.email
          }}</small></label
        >
        <label
          >Mobile (optional)<input
            v-model="guardian.mobile"
            v-bind="fieldAttributes('mobile')"
            type="tel"
            maxlength="30"
          /><small v-if="fieldErrors.mobile" id="admission-mobile-error" class="field-error">{{
            fieldErrors.mobile
          }}</small></label
        >
      </div>
      <div class="footer-actions">
        <button class="button primary" :disabled="busy">Save guardian</button
        ><button type="button" class="button secondary" @click="changeGuardianForm(false)">
          Back to student details
        </button>
      </div>
    </form>
    <form
      v-else
      id="student-details-form"
      @submit.prevent="save"
      @invalid.capture="showInvalidField"
      @input="clearFieldError"
      @change="clearFieldError"
    >
      <div class="form-grid three">
        <label
          >First name (required)<input
            v-model="form.first_name"
            v-bind="fieldAttributes('first_name')"
            required
            maxlength="80"
          /><small
            v-if="fieldErrors.first_name"
            id="admission-first_name-error"
            class="field-error"
            >{{ fieldErrors.first_name }}</small
          ></label
        >
        <label
          >Last name (optional)<input
            v-model="form.last_name"
            v-bind="fieldAttributes('last_name')"
            maxlength="80"
          /><small
            v-if="fieldErrors.last_name"
            id="admission-last_name-error"
            class="field-error"
            >{{ fieldErrors.last_name }}</small
          ></label
        >
        <label
          >Date of birth (required)<input
            v-model="form.date_of_birth"
            v-bind="fieldAttributes('date_of_birth')"
            type="date"
            required
            :max="today()"
          /><small
            v-if="fieldErrors.date_of_birth"
            id="admission-date_of_birth-error"
            class="field-error"
            >{{ fieldErrors.date_of_birth }}</small
          ></label
        >
        <label
          >Class & section (required)<select
            v-model="form.school_class"
            v-bind="fieldAttributes('school_class')"
            required
          >
            <option v-for="c in workspace.classes" :key="c.name" :value="c.name">
              {{ c.class_name }}
            </option></select
          ><small
            v-if="fieldErrors.school_class"
            id="admission-school_class-error"
            class="field-error"
            >{{ fieldErrors.school_class }}</small
          ></label
        >
        <label
          >Joining date (required)<input
            v-model="form.joining_date"
            v-bind="fieldAttributes('joining_date')"
            type="date"
            required
          /><small
            v-if="fieldErrors.joining_date"
            id="admission-joining_date-error"
            class="field-error"
            >{{ fieldErrors.joining_date }}</small
          ></label
        >
      </div>
      <div v-if="showExtra" id="student-extra-details" class="optional-section">
        <h3>More details &amp; checks</h3>
        <p class="form-help">
          The application date defaults to today. Choose “Existing student” only when importing a
          student who already attends your school.
        </p>
        <div class="form-grid three">
          <label
            >Application date<input
              v-model="form.application_date"
              v-bind="fieldAttributes('application_date')"
              type="date"
              required
              :max="today()"
            /><small
              v-if="fieldErrors.application_date"
              id="admission-application_date-error"
              class="field-error"
              >{{ fieldErrors.application_date }}</small
            ></label
          >
          <label
            >Student type<select v-model="form.kind" v-bind="fieldAttributes('kind')">
              <option value="New">New admission</option>
              <option value="Existing">Existing student</option></select
            ><small v-if="fieldErrors.kind" id="admission-kind-error" class="field-error">{{
              fieldErrors.kind
            }}</small></label
          >
          <label
            >B-Form follow-up (optional)<select
              v-model="form.b_form_status"
              v-bind="fieldAttributes('b_form_status')"
            >
              <option>Not required</option>
              <option>Pending</option>
              <option>Received</option></select
            ><small
              v-if="fieldErrors.b_form_status"
              id="admission-b_form_status-error"
              class="field-error"
              >{{ fieldErrors.b_form_status }}</small
            ></label
          >
          <label
            >Previous admission / source ID (optional)<input
              v-model="form.source_id"
              v-bind="fieldAttributes('source_id')"
              maxlength="100"
              placeholder="Unique reference from your existing records"
            /><small
              v-if="fieldErrors.source_id"
              id="admission-source_id-error"
              class="field-error"
              >{{ fieldErrors.source_id }}</small
            ></label
          >
        </div>
        <p v-if="form.b_form_status === 'Pending'" class="form-help">
          A reminder will be due seven days after the application date. It does not stop enrollment.
        </p>
      </div>
      <div v-if="showGuardian" id="student-guardian-details" class="optional-section">
        <h3>Guardian (optional)</h3>
        <p class="form-help">Choose an existing guardian for siblings, or add a new guardian.</p>
        <div class="form-grid three">
          <label
            >Guardian<select v-model="form.guardian" v-bind="fieldAttributes('guardian')">
              <option value="">Not linked yet</option>
              <option v-for="g in localGuardians" :key="g.name" :value="g.name">
                {{ g.guardian_name }} · {{ g.mobile_number || g.email_address }}
              </option></select
            ><small v-if="fieldErrors.guardian" id="admission-guardian-error" class="field-error">{{
              fieldErrors.guardian
            }}</small></label
          >
          <label
            >Relationship<select v-model="form.relation" v-bind="fieldAttributes('relation')">
              <option>Mother</option>
              <option>Father</option>
              <option>Others</option></select
            ><small v-if="fieldErrors.relation" id="admission-relation-error" class="field-error">{{
              fieldErrors.relation
            }}</small></label
          >
          <div class="field-action">
            <button class="text-link" type="button" @click="changeGuardianForm(true)">
              Add a new guardian
            </button>
          </div>
        </div>
      </div>
      <p class="form-help">
        Names, dates, class capacity and permissions are checked when you save. Enrollment does not
        issue an invoice.
      </p>
      <div class="footer-actions">
        <button class="button primary" :disabled="busy">{{ busy ? 'Saving…' : saveLabel }}</button
        ><button type="button" class="button secondary" :disabled="busy" @click="emit('close')">
          Cancel
        </button>
      </div>
    </form>
  </section>
</template>
<style scoped>
[aria-invalid='true'] {
  border-color: #b13c28;
  box-shadow: 0 0 0 1px #b13c28;
}
.field-error {
  color: #a13524;
  font-size: 0.8125rem;
  line-height: 1.4;
  font-weight: 500;
}
.student-form-actions,
.optional-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}
.student-form-actions {
  margin-bottom: 20px;
}
.optional-actions {
  margin-bottom: 24px;
}
.optional-section {
  border-top: 1px solid #dce3dd;
  padding-top: 20px;
  margin-top: 24px;
}
.optional-section h3 {
  margin: 0 0 8px;
}
.optional-help {
  padding: 16px;
  background: #edf4ee;
  border-radius: 10px;
  margin-bottom: 24px;
}
</style>
