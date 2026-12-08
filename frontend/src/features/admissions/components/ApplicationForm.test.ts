import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { ApiError, command } from '@/shared/api/client';
import ApplicationForm from './ApplicationForm.vue';
import type { AdmissionsWorkspace } from '../types';

vi.mock('@/shared/api/client', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/shared/api/client')>()),
  command: vi.fn(),
  newKey: () => 'validation-regression-key',
}));
vi.mock('@/shared/auth/session', () => ({
  useSession: () => ({ selected: 'qa-campus', dirty: false }),
}));
const workspace: AdmissionsWorkspace = {
  policy: null,
  latest_policy_version: 0,
  can_configure: true,
  applications: [],
  can_approve: true,
  classes: [{ name: 'qa-class', class_name: 'Approved QA class' }],
  guardians: [],
  followups: [],
};
const wrappers: VueWrapper[] = [];
async function render() {
  const wrapper = mount(ApplicationForm, { props: { workspace }, attachTo: document.body });
  wrappers.push(wrapper);
  await wrapper.get('[aria-controls="student-extra-details"]').trigger('click');
  await wrapper.get('#admission-first_name').setValue('QA applicant');
  await wrapper.get('#admission-application_date').setValue('2026-12-03');
  await wrapper.get('#admission-joining_date').setValue('2026-12-03');
  await wrapper.get('#admission-date_of_birth').setValue('2014-05-10');
  return wrapper;
}
beforeEach(() => vi.mocked(command).mockReset());
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
});

describe('admission form validation feedback', () => {
  it('marks and focuses a birth date equal to the application date without sending a request', async () => {
    const wrapper = await render();
    await wrapper.get('#admission-date_of_birth').setValue('2026-12-03');
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(command).not.toHaveBeenCalled();
    const input = wrapper.get('#admission-date_of_birth');
    expect(input.attributes('aria-invalid')).toBe('true');
    expect(input.attributes('aria-describedby')).toBe('admission-date_of_birth-error');
    expect(document.activeElement).toBe(input.element);
    expect(wrapper.get('#admission-date_of_birth-error').text()).toBe(
      'Date of birth must be before the application date and joining date.',
    );
    expect((wrapper.get('#admission-first_name').element as HTMLInputElement).value).toBe(
      'QA applicant',
    );
  });

  it('also rejects birth after joining and allows a corrected form to be submitted', async () => {
    const wrapper = await render();
    await wrapper.get('#admission-joining_date').setValue('2014-05-09');
    await wrapper.get('form').trigger('submit');
    expect(command).not.toHaveBeenCalled();
    expect(wrapper.get('#admission-date_of_birth').attributes('aria-invalid')).toBe('true');
    await wrapper.get('#admission-joining_date').setValue('2026-12-03');
    expect(wrapper.get('#admission-date_of_birth').attributes('aria-invalid')).toBeUndefined();
    vi.mocked(command).mockResolvedValueOnce({ application: 'qa-application' });
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(command).toHaveBeenCalledOnce();
    expect(wrapper.emitted('saved')?.[0]?.[0]).toContain('A school approver must review');
    expect(command).toHaveBeenCalledWith('admissions.apply', expect.any(Object));
  });

  it('renders server field errors, preserves input and clears only the field being edited', async () => {
    const wrapper = await render();
    vi.mocked(command).mockRejectedValueOnce(
      new ApiError('Please check the highlighted fields.', 'VALIDATION', {
        first_name: 'Enter a first name.',
        source_id: 'Choose a different source ID.',
      }),
    );
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(wrapper.get('#admission-first_name-error').text()).toBe('Enter a first name.');
    expect(document.activeElement).toBe(wrapper.get('#admission-first_name').element);
    await wrapper.get('#admission-first_name').setValue('Corrected QA applicant');
    expect(wrapper.find('#admission-first_name-error').exists()).toBe(false);
    expect(wrapper.get('#admission-source_id').attributes('aria-invalid')).toBe('true');
    expect(wrapper.get('#admission-source_id-error').text()).toBe('Choose a different source ID.');
  });

  it('explains a model-wide server error instead of claiming nonexistent highlights', async () => {
    const wrapper = await render();
    vi.mocked(command).mockRejectedValueOnce(
      new ApiError('Please check the highlighted fields.', 'VALIDATION', {
        '': 'Value error, The selected school dates cannot be combined.',
      }),
    );
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toBe(
      'The selected school dates cannot be combined.',
    );
    expect(wrapper.find('[aria-invalid="true"]').exists()).toBe(false);
  });

  it('shows guardian field errors and clears them when returning to the application', async () => {
    const wrapper = await render();
    await wrapper.get('[aria-controls="student-guardian-details"]').trigger('click');
    await wrapper.get('.field-action button').trigger('click');
    await wrapper.get('#admission-guardian_name').setValue('QA guardian');
    vi.mocked(command).mockRejectedValueOnce(
      new ApiError('Please check the highlighted fields.', 'VALIDATION', {
        guardian_name: 'Enter a guardian name.',
      }),
    );
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(wrapper.get('#admission-guardian_name').attributes('aria-invalid')).toBe('true');
    expect(wrapper.get('#admission-guardian_name-error').text()).toBe('Enter a guardian name.');
    await wrapper.get('form .footer-actions button[type="button"]').trigger('click');
    expect(wrapper.find('[aria-invalid="true"]').exists()).toBe(false);
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect((wrapper.get('#admission-first_name').element as HTMLInputElement).value).toBe(
      'QA applicant',
    );
  });

  it('enrolls an authorized manager without uploads and returns the selected class', async () => {
    const wrapper = await render();
    await wrapper.setProps({ enrollImmediately: true });
    vi.mocked(command).mockResolvedValueOnce({
      application: 'qa-application',
      student: 'qa-student',
    });
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(command).toHaveBeenCalledWith(
      'admissions.enroll',
      expect.objectContaining({ b_form_status: 'Not required', school_class: 'qa-class' }),
    );
    expect(wrapper.emitted('saved')?.[0]?.[1]).toEqual({
      application: 'qa-application',
      student: 'qa-student',
      school_class: 'qa-class',
      joining_date: '2026-12-03',
    });
  });

  it('starts with only essential fields and expands hidden server errors automatically', async () => {
    const wrapper = mount(ApplicationForm, {
      props: {
        workspace: {
          ...workspace,
          classes: [...workspace.classes, { name: 'other-class', class_name: 'Other class' }],
        },
        initialClass: 'other-class',
      },
      attachTo: document.body,
    });
    wrappers.push(wrapper);
    expect((wrapper.get('#admission-school_class').element as HTMLSelectElement).value).toBe(
      'other-class',
    );
    expect(wrapper.find('#student-extra-details').exists()).toBe(false);
    expect(wrapper.find('#student-guardian-details').exists()).toBe(false);
    await wrapper.get('#admission-first_name').setValue('QA applicant');
    await wrapper.get('#admission-date_of_birth').setValue('2014-05-10');
    vi.mocked(command).mockRejectedValueOnce(
      new ApiError('Please check the highlighted fields.', 'VALIDATION', {
        source_id: 'This reference is already used.',
      }),
    );
    await wrapper.get('form').trigger('submit');
    await flushPromises();
    expect(wrapper.find('#student-extra-details').exists()).toBe(true);
    expect(document.activeElement).toBe(wrapper.get('#admission-source_id').element);
    expect(wrapper.emitted('saved')).toBeUndefined();
  });
});
