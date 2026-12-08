import { mount } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import PurchaseForm from './PurchaseForm.vue';

vi.mock('@/shared/auth/session', () => ({
  useSession: () => ({ selected: 'campus-a', dirty: false }),
}));
vi.mock('vue-router', () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock('@/shared/api/client', async (original) => ({
  ...(await original<typeof import('@/shared/api/client')>()),
  rpc: vi.fn().mockResolvedValue({ options: [], selected: null, has_more: false, total: 0 }),
}));

describe('Purchase pack quantities', () => {
  it('updates component quantities on input and retains entered costs', async () => {
    const wrapper = mount(PurchaseForm, {
      props: {
        workspace: {
          requests: [],
          suppliers: [],
          can_request: true,
          can_supplier: false,
          items: [
            { item: 'A', title: 'Book A' },
            { item: 'N', title: 'Notebook' },
          ],
          packs: [
            {
              name: 'pack-v1',
              title: 'Grade 7',
              version: 1,
              components: JSON.stringify([
                { item: 'A', quantity: 1 },
                { item: 'N', quantity: 2 },
              ]),
            },
          ],
        },
      },
    });
    const pack = wrapper.findAll('select')[1];
    if (!pack) throw new Error('The pack selector is missing');
    await pack.setValue('pack-v1');
    const numbers = () => wrapper.findAll<HTMLInputElement>('input[type="number"]');
    function input(index: number) {
      const result = numbers()[index];
      if (!result) throw new Error(`Missing numeric input ${index}`);
      return result;
    }
    await input(2).setValue('2000');
    await input(4).setValue('200');
    await input(0).setValue('10');
    expect(numbers().map((input) => input.element.value)).toEqual([
      '10',
      '10',
      '2000',
      '20',
      '200',
    ]);
    expect(input(1).attributes()).toHaveProperty('readonly');
    expect(input(3).attributes()).toHaveProperty('readonly');
  });
});
