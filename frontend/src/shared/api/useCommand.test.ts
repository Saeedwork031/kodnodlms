import { beforeEach, describe, expect, it, vi } from 'vitest';
import { webcrypto } from 'node:crypto';
import { command } from './client';
import { useCommand } from './useCommand';
vi.mock('./client', () => ({ command: vi.fn(), newKey: () => webcrypto.randomUUID() }));
beforeEach(() => {
  vi.clearAllMocks();
  vi.stubGlobal('crypto', webcrypto);
});
describe('command retry identity', () => {
  it('reuses the command key after an unknown failure and clears it after confirmation', async () => {
    const send = useCommand();
    const mocked = vi.mocked(command);
    mocked.mockRejectedValueOnce(new Error('Connection lost')).mockResolvedValue({ saved: true });
    await send.send('assignments.submit', { campus: 'Lahore', answer: 'My reasoning' });
    await send.send('assignments.submit', { campus: 'Lahore', answer: 'My reasoning' });
    expect(mocked.mock.calls[0]?.[1].idempotency_key).toBe(
      mocked.mock.calls[1]?.[1].idempotency_key,
    );
    await send.send('assignments.submit', { campus: 'Lahore', answer: 'My reasoning' });
    expect(mocked.mock.calls[2]?.[1].idempotency_key).not.toBe(
      mocked.mock.calls[1]?.[1].idempotency_key,
    );
  });
  it('uses a different key when campus or payload changes after failure', async () => {
    const send = useCommand();
    const mocked = vi.mocked(command);
    mocked.mockRejectedValue(new Error('offline'));
    await send.send('assignments.submit', { campus: 'Lahore', answer: 'First' });
    await send.send('assignments.submit', { campus: 'Multan', answer: 'First' });
    await send.send('assignments.submit', { campus: 'Multan', answer: 'Changed' });
    expect(new Set(mocked.mock.calls.map((c) => c[1].idempotency_key)).size).toBe(3);
    expect(send.busy.value).toBe(false);
  });
});
