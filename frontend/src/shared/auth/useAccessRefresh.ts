import { onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useSession } from './session';

// Server checks are immediate. A visible page revalidates at most every 30 seconds,
// and when it regains focus. A changed scope remounts the page and clears its resources.
export function useAccessRefresh() {
  const session = useSession();
  const router = useRouter();
  const route = useRoute();
  let checking = false;
  let timer: ReturnType<typeof setInterval>;
  async function refresh() {
    if (checking || !session.ready || !session.state.authenticated || document.hidden) return;
    checking = true;
    const before = session.scope;
    try {
      await session.bootstrap(true);
      if (!session.state.authenticated) await router.replace('/login');
      else if (before !== session.scope && !route.meta.public) {
        await router.replace(
          session.campus
            ? route.fullPath
            : session.state.support_read_only
            ? '/service'
            : session.state.can_setup
            ? '/setup'
            : '/no-access',
        );
      }
    } catch {
      /* A visible banner distinguishes disconnected access checks from success. */
    } finally {
      checking = false;
    }
  }
  onMounted(() => {
    timer = setInterval(() => void refresh(), 30000);
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', refresh);
  });
  onUnmounted(() => {
    clearInterval(timer);
    window.removeEventListener('focus', refresh);
    document.removeEventListener('visibilitychange', refresh);
  });
}
