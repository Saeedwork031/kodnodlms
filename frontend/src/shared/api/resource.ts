import { shallowRef, ref, onScopeDispose } from 'vue';
import { createResource } from 'frappe-ui';
import { ApiError, rpc } from './client';

// A fresh, non-persistent Frappe resource per request. Only the newest request may update a view.
export function useResource<T>() {
  const data = shallowRef<T | null>(null);
  const loading = ref(false);
  const error = ref('');
  let generation = 0;
  let current: ReturnType<typeof createResource> | undefined;
  function reset() {
    generation++;
    current?.abort();
    data.value = null;
    loading.value = false;
    error.value = '';
  }
  async function load(method: string, params: Record<string, unknown> = {}): Promise<T | null> {
    const own = ++generation;
    current?.abort();
    loading.value = true;
    error.value = '';
    const resource = createResource({
      url: method,
      resourceFetcher: ({ signal }: { signal: AbortSignal }) =>
        rpc<T>(`daymark.api.v1.${method}`, params, { signal }),
      onError: () => {},
    });
    current = resource;
    try {
      const result = await resource.fetch();
      if (own !== generation) return null;
      if (resource.error) throw resource.error;
      data.value = result as T;
      return data.value;
    } catch (e) {
      if (own === generation && !(e instanceof DOMException && e.name === 'AbortError')) {
        error.value = e instanceof Error ? e.message : 'Please retry this request.';
        if (e instanceof ApiError && ['FORBIDDEN', 'UNAUTHENTICATED', 'NOT_FOUND'].includes(e.code))
          data.value = null;
      }
      return null;
    } finally {
      if (own === generation) loading.value = false;
    }
  }
  onScopeDispose(reset);
  return { data, loading, error, load, reset };
}
