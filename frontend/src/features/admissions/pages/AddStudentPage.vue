<script setup lang="ts">
import { onMounted } from 'vue';
import { RouterLink, useRoute, useRouter } from 'vue-router';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import ApplicationForm from '../components/ApplicationForm.vue';
import type { AdmissionsWorkspace } from '../types';
const session = useSession();
const route = useRoute();
const router = useRouter();
const workspace = useResource<AdmissionsWorkspace>();
async function load() {
  await workspace.load('admissions.workspace', { campus: session.selected });
}
async function saved(
  _message: string,
  result: { application: string; student?: string; school_class: string; joining_date: string },
) {
  if (result.student)
    await router.push({
      path: '/students',
      query: { class: result.school_class, added: result.student, date: result.joining_date },
    });
  else
    await router.push({ path: '/students/admissions', query: { application: result.application } });
}
function cancel() {
  void router.push({
    path: '/students',
    query: route.query.class ? { class: String(route.query.class) } : {},
  });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Add a student"
    description="Choose a class, add the student's details, then save."
  >
    <RouterLink class="button secondary" to="/students">Back to students</RouterLink>
  </PageHeading>
  <ol class="student-steps" aria-label="Add student steps">
    <li>1 · Choose a class</li>
    <li aria-current="step">2 · Student details</li>
    <li>
      {{ workspace.data.value?.can_approve ? '3 · Save and enroll' : '3 · Submit for approval' }}
    </li>
  </ol>
  <RequestState :loading="workspace.loading.value" :error="workspace.error.value" @retry="load">
    <template v-if="workspace.data.value">
      <p v-if="session.state.support_read_only" role="alert">
        Support access is read-only. Ask a school administrator to add a student.
      </p>
      <RequestState
        v-else
        :empty="workspace.data.value.classes.length === 0"
        empty-title="Create a class first"
        empty-description="Every student needs a class. Add a class, then return here."
      >
        <template #action
          ><RouterLink class="button primary" to="/students">Go to classes</RouterLink></template
        >
        <ApplicationForm
          :workspace="workspace.data.value"
          :initial-class="String(route.query.class || '')"
          :enroll-immediately="workspace.data.value.can_approve"
          @saved="saved"
          @close="cancel"
        />
      </RequestState>
    </template>
  </RequestState>
</template>
<style scoped>
.student-steps {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 28px;
  padding: 16px 20px;
  margin: 0 0 24px;
  list-style: none;
  background: #e8f1e9;
  border-radius: 10px;
  color: #355b50;
}
.student-steps [aria-current] {
  font-weight: 700;
}
</style>
