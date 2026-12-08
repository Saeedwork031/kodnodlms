import { flushPromises, mount } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import { ref, shallowRef } from 'vue';
import PreparePayroll from './PreparePayroll.vue';
import type { PayrollWorkspace } from '../types';
vi.mock('vue-router', () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock('@/shared/auth/session', () => ({ useSession: () => ({ selected: 'campus-a' }) }));
vi.mock('@/shared/api/resource', () => ({
  useResource: () => {
    const data = shallowRef<unknown>(null);
    return {
      data,
      loading: ref(false),
      error: ref(''),
      load: async () => {
        data.value = {
          period: '2026-10',
          employees: [{ employee: 'employee-a', employee_name: 'Sana' }],
        };
        return data.value;
      },
    };
  },
}));
describe('Payroll month review', () => {
  it('requires loading the chosen month before its withholding rows can be submitted', async () => {
    const workspace = {
      settings: { tax_mode: 'Reviewed withholding' },
      periods: [
        { period: '2026-10', state: 'Finalized' },
        { period: '2026-11', state: 'Finalized' },
      ],
    } as PayrollWorkspace;
    const wrapper = mount(PreparePayroll, { props: { workspace } });
    await wrapper.find('select').setValue('2026-10');
    await wrapper.find('form').trigger('submit');
    await flushPromises();
    const prepare = () =>
      wrapper
        .findAll<HTMLButtonElement>('button')
        .find((b) => b.text() === 'Prepare payroll preview')!;
    expect(prepare().element.disabled).toBe(false);
    expect(wrapper.find<HTMLInputElement>('input[type="number"]').element.value).toBe('');
    await wrapper.find('select').setValue('2026-11');
    expect(prepare().element.disabled).toBe(true);
  });
});
