import { flushPromises, mount } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import { ref, shallowRef } from 'vue';
import StaffAttendancePage from './StaffAttendancePage.vue';

vi.mock('@/shared/auth/session', () => ({
  useSession: () => ({
    selected: 'campus-a',
    dirty: false,
    campus: { roles: ['Owner'], timezone: 'Asia/Karachi' },
  }),
}));
vi.mock('@/shared/formatters', () => ({ schoolToday: () => '2026-11-04' }));
vi.mock('@/shared/api/resource', () => ({
  useResource: () => {
    const data = shallowRef<unknown>(null);
    return {
      data,
      loading: ref(false),
      error: ref(''),
      load: async (method: string) => {
        data.value = method.endsWith('.register')
          ? {
              date: '2026-11-04',
              revision: 2,
              state: 'Open',
              holiday: false,
              entries: [
                { employee: 'employee-a', employee_name: 'Sana', attendance: null, status: null },
              ],
            }
          : { period: '2026-11', state: 'Open', revision: 2, rows: [], exceptions: [] };
        return data.value;
      },
    };
  },
}));

describe('Staff period selection', () => {
  it('requires opening the selected date or month before saving against its revision', async () => {
    const wrapper = mount(StaffAttendancePage, {
      global: { stubs: { RouterLink: { template: '<a><slot /></a>' } } },
    });
    await flushPromises();
    const button = (label: string) => {
      const match = wrapper.findAll<HTMLButtonElement>('button').find((b) => b.text() === label);
      if (!match) throw new Error('Missing action ' + label);
      return match;
    };
    expect(button('Save staff register').element.disabled).toBe(false);
    await wrapper.find('input[type="date"]').setValue('2026-11-05');
    expect(button('Save staff register').element.disabled).toBe(true);
    await button('Review month').trigger('submit');
    await flushPromises();
    expect(button('Finalize month for payroll').element.disabled).toBe(false);
    await wrapper.find('input[type="month"]').setValue('2026-12');
    expect(button('Finalize month for payroll').element.disabled).toBe(true);
  });
});
