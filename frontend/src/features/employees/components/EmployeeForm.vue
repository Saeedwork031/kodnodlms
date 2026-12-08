<script setup lang="ts">
import { computed, reactive } from 'vue';
import { useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { EmployeeWorkspace } from '../types';
const props = defineProps<{ workspace: EmployeeWorkspace }>();
const emit = defineEmits<{ cancel: [] }>();
const session = useSession(),
  command = useCommand(),
  router = useRouter();
const users = computed(() => [...new Set(props.workspace.members.map((r) => r.user))]);
const managers = computed(() => [
  ...new Set(
    props.workspace.members
      .filter((r) => ['Owner', 'Principal', 'Coordinator', 'HR'].includes(r.school_role))
      .map((r) => r.user),
  ),
]);
const form = reactive({
  first_name: '',
  last_name: '',
  employee_number: '',
  date_of_birth: '',
  gender: '',
  date_of_joining: '',
  user: '',
  manager: '',
});
async function save() {
  const result = await command.send<{ employee: string }>('employees.create', {
    campus: session.selected,
    ...form,
    user: form.user || null,
  });
  if (result) {
    session.dirty = false;
    await router.push('/employees/' + result.employee);
  }
}
</script>
<template>
  <form
    class="section-panel commerce-form homework-form"
    @submit.prevent="save"
    @input="session.dirty = true"
  >
    <div class="section-title-row">
      <h2>Add an employee</h2>
      <button class="button quiet" type="button" @click="emit('cancel')">Close</button>
    </div>
    <NoticeBanner :message="command.error.value" kind="error" />
    <div class="form-grid">
      <label>First name<input v-model="form.first_name" required maxlength="60" /></label
      ><label>Last name<input v-model="form.last_name" maxlength="60" /></label>
    </div>
    <div class="form-grid">
      <label
        >Employee number<input
          v-model="form.employee_number"
          required
          pattern="[A-Za-z0-9_-]+"
          minlength="2"
          maxlength="40" /></label
      ><label>Joining date<input v-model="form.date_of_joining" type="date" required /></label>
    </div>
    <div class="form-grid">
      <label>Date of birth<input v-model="form.date_of_birth" type="date" required /></label
      ><label
        >Gender<select v-model="form.gender" required>
          <option value="">Choose a value</option>
          <option v-for="gender in workspace.genders" :key="gender">{{ gender }}</option>
        </select></label
      >
    </div>
    <div class="form-grid">
      <label
        >School account (optional)<select v-model="form.user">
          <option value="">No linked account</option>
          <option v-for="user in users" :key="user">{{ user }}</option>
        </select></label
      ><label
        >Reporting manager<select v-model="form.manager" required>
          <option value="">Choose manager</option>
          <option v-for="manager in managers" :key="manager">{{ manager }}</option>
        </select></label
      >
    </div>
    <p class="form-help">
      Contracts and salary changes receive a separate approval after the employee record is created.
    </p>
    <button class="button primary" :disabled="command.busy.value">Create employee</button>
  </form>
</template>
