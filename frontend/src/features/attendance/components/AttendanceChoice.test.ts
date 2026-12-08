import { describe, expect, it } from 'vitest';
import { mount } from '@vue/test-utils';
import AttendanceChoice from './AttendanceChoice.vue';
describe('attendance input', () => {
  it('marks unexcused absence and allows explicit excused selection', async () => {
    const wrapper = mount(AttendanceChoice, {
      props: { modelValue: 'Present', studentName: 'Ayesha Ali' },
    });
    expect(wrapper.get('[role="group"]').attributes('aria-label')).toBe(
      'Attendance for Ayesha Ali',
    );
    await wrapper.get('button.absent').trigger('click');
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual(['Absent-unexcused']);
    await wrapper.setProps({ modelValue: 'Absent-unexcused' });
    await wrapper.get('select').setValue('Absent-excused');
    expect(wrapper.emitted('update:modelValue')?.[1]).toEqual(['Absent-excused']);
  });
  it('submitted rows cannot be changed before entering correction mode', async () => {
    const wrapper = mount(AttendanceChoice, {
      props: { modelValue: 'Present', studentName: 'Ayesha Ali', disabled: true },
    });
    await wrapper.get('button.absent').trigger('click');
    expect(wrapper.emitted('update:modelValue')).toBeUndefined();
    expect(wrapper.get('button.present').attributes('aria-pressed')).toBe('true');
  });
});
