import { ref } from 'vue';
import { command, newKey } from './client';

export function useCommand() {
  const busy = ref(false);
  const error = ref('');
  const keys = new Map<string, string>();
  async function send<T>(method: string, payload: Record<string, unknown>): Promise<T | undefined> {
    if (busy.value) return;
    busy.value = true;
    error.value = '';
    try {
      const bytes = new TextEncoder().encode(JSON.stringify([method, payload]));
      const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)))
        .map((b) => b.toString(16).padStart(2, '0'))
        .join('');
      const key = keys.get(digest) || newKey();
      keys.set(digest, key);
      const result = await command<T>(method, { ...payload, idempotency_key: key });
      keys.delete(digest);
      return result;
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Could not confirm this change. Please retry.';
    } finally {
      busy.value = false;
    }
  }
  return { busy, error, send };
}
