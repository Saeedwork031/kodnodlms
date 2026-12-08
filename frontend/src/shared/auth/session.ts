import { defineStore } from 'pinia';
import { computed, ref } from 'vue';
import type { Session } from '@/shared/contracts';
import { rpc, setCsrf, clearRequests } from '@/shared/api/client';

export const useSession = defineStore('session', () => {
  const state = ref<Session>({ authenticated: false, campuses: [] });
  const selected = ref('');
  const ready = ref(false);
  const dirty = ref(false);
  const bootstrapError = ref('');
  const revalidationError = ref('');
  let bootstrapRequest: Promise<void> | undefined;
  const campus = computed(() => state.value.campuses.find((c) => c.name === selected.value));
  const restricted = computed(
    () => !!state.value.service && !['Demo', 'Active', 'Trial'].includes(state.value.service.state),
  );
  const scope = computed(() =>
    [
      state.value.site,
      state.value.user,
      state.value.access_revision,
      selected.value,
      campus.value?.academic_year,
      campus.value?.roles.slice().sort().join(','),
      state.value.service?.state,
      state.value.service?.revision,
    ].join(':'),
  );
  const manager = computed(
    () =>
      campus.value?.roles.some((r) => ['Owner', 'Principal', 'Coordinator'].includes(r)) ?? false,
  );
  async function bootstrap(background = false) {
    if (!background) bootstrapError.value = '';
    try {
      if (!bootstrapRequest)
        bootstrapRequest = (async () => {
          const before = scope.value;
          state.value = await rpc<Session>('daymark.api.v1.session.bootstrap');
          setCsrf(state.value.csrf_token || '');
          if (!state.value.campuses.some((c) => c.name === selected.value))
            selected.value = state.value.campuses[0]?.name || '';
          if (before !== scope.value) {
            clearRequests();
            setCsrf(state.value.csrf_token || '');
            dirty.value = false;
          }
          ready.value = true;
        })().finally(() => {
          bootstrapRequest = undefined;
        });
      await bootstrapRequest;
      revalidationError.value = '';
    } catch (error) {
      // A campus switch or logout deliberately cancels requests from the old scope.
      // Keep the established session state; this is not a failed startup.
      if (error instanceof DOMException && error.name === 'AbortError' && ready.value) return;
      const message =
        error instanceof Error ? error.message : 'Could not connect to your school. Please retry.';
      if (background)
        revalidationError.value = 'Access could not be refreshed. Reconnect before saving changes.';
      else bootstrapError.value = message;
      throw error;
    }
  }
  async function login(user: string, password: string) {
    await rpc('login', { usr: user, pwd: password }, { post: true });
    await bootstrap();
  }
  async function logout() {
    if (dirty.value && !window.confirm('Leave without saving your changes?')) return false;
    await rpc('logout', {}, { post: true });
    clearRequests();
    state.value = { authenticated: false, campuses: [] };
    selected.value = '';
    dirty.value = false;
    return true;
  }
  function switchCampus(id: string) {
    if (!state.value.campuses.some((c) => c.name === id)) return false;
    if (dirty.value && !window.confirm('Change campus and leave your unsaved changes?'))
      return false;
    clearRequests();
    setCsrf(state.value.csrf_token || '');
    selected.value = id;
    dirty.value = false;
    return true;
  }
  return {
    state,
    selected,
    ready,
    dirty,
    bootstrapError,
    revalidationError,
    campus,
    scope,
    manager,
    restricted,
    bootstrap,
    login,
    logout,
    switchCampus,
  };
});
