import { flushPromises, mount } from '@vue/test-utils';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, rpc } from '@/shared/api/client';
import RecordSelect from './RecordSelect.vue';

vi.mock('@/shared/auth/session', () => ({ useSession: () => ({ selected: 'campus-a' }) }));
vi.mock('@/shared/api/client', async (original) => ({
  ...(await original<typeof import('@/shared/api/client')>()),
  rpc: vi.fn(),
}));
const ayesha = { value: 'student-a', label: 'Ayesha Ali' };
const hamza = { value: 'student-b', label: 'Hamza Ahmed' };
const result = (options = [ayesha], selected: typeof ayesha | null = null, hasMore = false) => ({
  options,
  selected,
  has_more: hasMore,
  page: 1,
  total: 2,
});
const props = { modelValue: '', label: 'Student', purpose: 'fees', kind: 'Student' as const };

describe('scoped record selection', () => {
  beforeEach(() => vi.mocked(rpc).mockReset());

  it('keeps the authorized selection across pages and resets a new search to page one', async () => {
    vi.mocked(rpc)
      .mockResolvedValueOnce(result([ayesha], null, true))
      .mockResolvedValueOnce(result([hamza], ayesha))
      .mockResolvedValueOnce(result([hamza], ayesha));
    const view = mount(RecordSelect, { props });
    await flushPromises();
    await view.get('select').setValue(ayesha.value);
    expect(view.emitted('update:modelValue')?.[0]).toEqual([ayesha.value]);
    await view.setProps({ modelValue: ayesha.value });
    await view
      .findAll('button')
      .find((b) => b.text() === 'More options')!
      .trigger('click');
    await flushPromises();
    expect(vi.mocked(rpc).mock.calls[1]?.[1]).toMatchObject({ page: 2, selected: ayesha.value });
    expect(view.get('select').element.value).toBe(ayesha.value);
    expect(view.findAll('option').map((o) => o.text())).toContain(hamza.label);
    await view.get('input').setValue('Hamza');
    await view.get('input').trigger('keydown.enter');
    await flushPromises();
    expect(vi.mocked(rpc).mock.calls[2]?.[1]).toMatchObject({ page: 1, q: 'Hamza' });
    expect(view.get('select').element.value).toBe(ayesha.value);
    view.unmount();
  });

  it('clears the selected private label immediately after a denied refresh', async () => {
    vi.mocked(rpc)
      .mockResolvedValueOnce(result([ayesha]))
      .mockRejectedValueOnce(new ApiError('Access revoked', 'FORBIDDEN'));
    const view = mount(RecordSelect, { props });
    await flushPromises();
    await view.get('select').setValue(ayesha.value);
    await view.setProps({ modelValue: ayesha.value });
    await view.get('button').trigger('click');
    await flushPromises();
    expect(view.text()).not.toContain(ayesha.label);
    expect(view.findAll('option')).toHaveLength(1);
    expect(view.text()).toContain('Access revoked');
    view.unmount();
  });

  it('removes previous invoices while a different student is loading', async () => {
    let complete!: (value: unknown) => void;
    vi.mocked(rpc)
      .mockResolvedValueOnce(result([{ value: 'invoice-a', label: 'Private invoice A' }]))
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            complete = resolve;
          }),
      );
    const view = mount(RecordSelect, {
      props: { ...props, kind: 'Invoice', student: 'student-a', modelValue: 'invoice-a' },
    });
    await flushPromises();
    expect(view.text()).toContain('Private invoice A');
    await view.setProps({ student: 'student-b' });
    expect(view.text()).not.toContain('Private invoice A');
    expect(view.get('select').attributes()).toHaveProperty('disabled');
    complete(result([{ value: 'invoice-b', label: 'Invoice B' }]));
    await flushPromises();
    expect(view.text()).toContain('Invoice B');
    expect(view.text()).not.toContain('Private invoice A');
    view.unmount();
  });
});
