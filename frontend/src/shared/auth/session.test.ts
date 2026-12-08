import { beforeEach, describe, expect, it, vi } from 'vitest';
import { createPinia, setActivePinia } from 'pinia';
import { rpc } from '@/shared/api/client';
import { useSession } from './session';
vi.mock('@/shared/api/client', () => ({ rpc: vi.fn(), clearRequests: vi.fn(), setCsrf: vi.fn() }));
const authenticated = {
  authenticated: true,
  site: 'synthetic.localhost',
  user: 'owner@example.test',
  access_revision: 'one',
  campuses: [
    { name: 'campus-a', roles: ['Owner'], academic_year: '2026' },
    { name: 'campus-b', roles: ['Owner'], academic_year: '2026' },
  ],
};

describe('session refresh concurrency', () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.mocked(rpc).mockReset();
  });

  it('shares overlapping navigation and background checks', async () => {
    let complete!: (value: unknown) => void;
    vi.mocked(rpc).mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          complete = resolve;
        }),
    );
    const session = useSession();
    const navigation = session.bootstrap();
    const background = session.bootstrap(true);
    expect(rpc).toHaveBeenCalledTimes(1);
    complete(authenticated);
    await Promise.all([navigation, background]);
    expect(session.ready).toBe(true);
    expect(session.selected).toBe('campus-a');
    expect(session.bootstrapError).toBe('');
  });

  it('a campus switch cancelling an old check cannot replace the app with a startup error', async () => {
    vi.mocked(rpc).mockResolvedValueOnce(authenticated);
    const session = useSession();
    await session.bootstrap();
    let cancel!: (error: unknown) => void;
    vi.mocked(rpc).mockImplementationOnce(
      () =>
        new Promise((_resolve, reject) => {
          cancel = reject;
        }),
    );
    const pending = session.bootstrap();
    expect(session.switchCampus('campus-b')).toBe(true);
    cancel(new DOMException('Scope changed', 'AbortError'));
    await pending;
    expect(session.selected).toBe('campus-b');
    expect(session.state.authenticated).toBe(true);
    expect(session.bootstrapError).toBe('');
    expect(session.revalidationError).toBe('');
  });

  it('reports real connection failures and preserves a draft during a background failure', async () => {
    vi.mocked(rpc).mockResolvedValueOnce(authenticated);
    const session = useSession();
    await session.bootstrap();
    session.dirty = true;
    vi.mocked(rpc).mockRejectedValueOnce(new Error('Offline'));
    await expect(session.bootstrap(true)).rejects.toThrow('Offline');
    expect(session.dirty).toBe(true);
    expect(session.bootstrapError).toBe('');
    expect(session.revalidationError).toContain('Reconnect');
    vi.mocked(rpc).mockRejectedValueOnce(new Error('Offline'));
    await expect(session.bootstrap()).rejects.toThrow('Offline');
    expect(session.bootstrapError).toBe('Offline');
  });
});
