import { describe, it, expect, vi } from 'vitest';
import { effectScope } from 'vue';
import { useResource } from './resource';
import { ApiError, rpc } from './client';
vi.mock('./client', async (original) => ({
  ...(await original<typeof import('./client')>()),
  rpc: vi.fn(),
}));

describe('scoped Frappe resources', () => {
  it('a denied refresh clears previously rendered private records', async () => {
    vi.mocked(rpc)
      .mockResolvedValueOnce('private record')
      .mockRejectedValueOnce(new ApiError('Access revoked', 'FORBIDDEN'));
    const scope = effectScope();
    const resource = scope.run(() => useResource<string>())!;
    await resource.load('portals.dashboard');
    expect(resource.data.value).toBe('private record');
    await resource.load('portals.dashboard');
    expect(resource.data.value).toBeNull();
    expect(resource.error.value).toBe('Access revoked');
    scope.stop();
  });
  it('a slow response cannot overwrite the newer campus', async () => {
    let slow!: (value: unknown) => void;
    let fast!: (value: unknown) => void;
    vi.mocked(rpc)
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            slow = resolve;
          }),
      )
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            fast = resolve;
          }),
      );
    const scope = effectScope();
    const resource = scope.run(() => useResource<{ campus: string }>())!;
    const lahore = resource.load('school.overview', { campus: 'lahore' });
    const multan = resource.load('school.overview', { campus: 'multan' });
    fast({ campus: 'multan' });
    await multan;
    slow({ campus: 'lahore' });
    await lahore;
    expect(resource.data.value?.campus).toBe('multan');
    expect(resource.loading.value).toBe(false);
    scope.stop();
    expect(resource.data.value).toBeNull();
  });
  it('reset discards a response that arrives after logout', async () => {
    let resolve!: (value: unknown) => void;
    vi.mocked(rpc).mockImplementationOnce(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    );
    const scope = effectScope();
    const resource = scope.run(() => useResource<string>())!;
    const pending = resource.load('school.roster', { campus: 'lahore' });
    resource.reset();
    resolve('private student data');
    await pending;
    expect(resource.data.value).toBeNull();
    scope.stop();
  });
  it('failed requests expose an error without fabricating data', async () => {
    vi.mocked(rpc).mockRejectedValueOnce(new Error('Connection lost'));
    const scope = effectScope();
    const resource = scope.run(() => useResource<string>())!;
    await resource.load('school.roster');
    expect(resource.error.value).toBe('Connection lost');
    expect(resource.data.value).toBeNull();
    scope.stop();
  });
});
