<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { Check, Paperclip, Download } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { readImage } from '@/shared/validation/image';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { HomeworkDetail } from '../types';
const session = useSession();
const route = useRoute();
const save = useCommand();
const data = useResource<HomeworkDetail>();
const selected = ref('');
const success = ref('');
const fileName = ref('');
const uploadError = ref('');
const fileInput = ref<HTMLInputElement | null>(null);
const response = reactive({ answer: '', image_base64: null as string | null });
const marking = reactive({ marks: [] as number[], feedback: '' });
const current = computed(
  () =>
    data.data.value?.submissions.find((s) => s.name === selected.value) ||
    data.data.value?.submissions[0],
);
function resetMarking() {
  marking.marks = data.data.value?.rubric.map(() => 0) || [];
  marking.feedback = '';
}
async function load() {
  const result = await data.load('assignments.detail', {
    campus: session.selected,
    homework: String(route.params.homework),
  });
  if (result) {
    selected.value ||= result.submissions[0]?.name || '';
    resetMarking();
  }
}
async function publish() {
  const result = await save.send('assignments.publish', {
    campus: session.selected,
    homework: String(route.params.homework),
    expected_revision: data.data.value?.revision,
  });
  if (result) {
    success.value = 'Homework published. Your class can see it when the course is open.';
    await load();
  }
}
async function selectImage(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0];
  uploadError.value = '';
  response.image_base64 = null;
  fileName.value = '';
  if (file) {
    try {
      response.image_base64 = await readImage(file);
      fileName.value = file.name;
    } catch (e) {
      uploadError.value = e instanceof Error ? e.message : 'Could not read image.';
      if (fileInput.value) fileInput.value.value = '';
    }
  }
}
async function submit() {
  const result = await save.send('assignments.submit', {
    campus: session.selected,
    homework: String(route.params.homework),
    expected_revision: current.value?.revision || 0,
    ...response,
  });
  if (result) {
    response.answer = '';
    response.image_base64 = null;
    fileName.value = '';
    if (fileInput.value) fileInput.value.value = '';
    session.dirty = false;
    success.value = 'Your work is saved. Your teacher can now review it.';
    await load();
    session.dirty = false;
  }
}
async function grade() {
  if (!current.value) return;
  const result = await save.send('assignments.grade', {
    campus: session.selected,
    homework: String(route.params.homework),
    submission: current.value.name,
    expected_revision: current.value.revision,
    ...marking,
  });
  if (result) {
    success.value = 'Feedback saved. The student can see it now.';
    session.dirty = false;
    await load();
    session.dirty = false;
  }
}
function download(file: string) {
  return `/api/method/daymark.api.v1.assignments.download?${new URLSearchParams({
    campus: session.selected,
    file,
  })}`;
}
watch(response, () => {
  session.dirty = true;
});
onMounted(load);
</script>
<template>
  <PageHeading
    :title="data.data.value?.title || 'Homework'"
    description="Think it through. Share your work. Learn from the feedback."
    ><button
      v-if="data.data.value?.can_grade && data.data.value.state === 'Draft'"
      class="button primary"
      :disabled="save.busy.value"
      @click="publish"
    >
      Publish homework
    </button></PageHeading
  ><NoticeBanner :message="save.error.value || uploadError" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value"
      ><div class="homework-detail-layout">
        <section class="section-panel homework-brief">
          <div class="section-title-row">
            <span
              :class="['badge', data.data.value.state === 'Published' ? 'success' : 'pending']"
              >{{ data.data.value.state }}</span
            ><RouterLink class="text-link" :to="`/learning/${data.data.value.course_link}`"
              >Back to course</RouterLink
            >
          </div>
          <h2>The task</h2>
          <p class="plain-content">{{ data.data.value.instructions }}</p>
          <a
            v-if="data.data.value.attachment"
            :href="download(data.data.value.attachment)"
            class="button secondary"
            ><Download :size="16" />Download worksheet image</a
          >
          <div class="homework-policy">
            <div>
              <small>DUE · {{ session.campus?.timezone }}</small
              ><strong>{{ data.data.value.due_at.slice(0, 16) }}</strong>
            </div>
            <div>
              <small>YOUR SUBMISSION POLICY</small
              ><strong
                >{{ data.data.value.max_versions }}
                {{ data.data.value.max_versions === 1 ? 'version' : 'versions' }} ·
                {{
                  data.data.value.late_policy === 'Allow'
                    ? 'Late work accepted'
                    : 'Closes at deadline'
                }}</strong
              >
            </div>
          </div>
          <h3>What good work looks like</h3>
          <div
            v-for="criterion in data.data.value.rubric"
            :key="criterion.label"
            class="record-line"
          >
            <span>{{ criterion.label }}</span
            ><strong>{{ criterion.max_points }} pts</strong>
          </div>
          <p class="form-help">Pass threshold: {{ data.data.value.pass_percent }}%.</p>
        </section>
        <div>
          <form
            v-if="
              data.data.value.can_submit &&
              (!current || current.version < data.data.value.max_versions)
            "
            class="section-panel homework-response"
            @submit.prevent="submit"
          >
            <h2>{{ current ? 'Build on your last attempt' : 'Your thinking, in your words' }}</h2>
            <label
              >Your response<textarea
                v-model="response.answer"
                maxlength="20000"
                rows="8"
                placeholder="Take your time. Explain how you arrived at your answer."
              /></label
            ><label class="file-picker"
              ><Paperclip :size="17" />Attach a photo of your work<input
                ref="fileInput"
                type="file"
                accept="image/png,image/jpeg"
                @change="selectImage"
              /><small>{{ fileName || 'PNG or JPEG · up to 5 MB' }}</small></label
            >
            <p class="form-help">
              A new version keeps earlier submissions and feedback in your history.
            </p>
            <button
              class="button primary"
              :disabled="save.busy.value || (!response.answer.trim() && !response.image_base64)"
            >
              <Check :size="16" />{{ save.busy.value ? 'Saving…' : 'Submit my work' }}
            </button>
          </form>
          <section v-if="data.data.value.can_grade" class="section-panel homework-response">
            <h2>Review your class</h2>
            <label v-if="data.data.value.submissions.length"
              >Student<select v-model="selected" @change="resetMarking">
                <option
                  v-for="submission in data.data.value.submissions"
                  :key="submission.name"
                  :value="submission.name"
                >
                  {{ submission.student_name }} · {{ submission.state }}
                </option>
              </select></label
            >
            <p v-else class="form-help">No submissions yet. Saved student work will appear here.</p>
            <form v-if="current" @submit.prevent="grade">
              <div
                v-for="(criterion, index) in data.data.value.rubric"
                :key="criterion.label"
                class="marking-row"
              >
                <label :for="`mark-${index}`"
                  >{{ criterion.label }}<small>Out of {{ criterion.max_points }}</small></label
                ><input
                  :id="`mark-${index}`"
                  v-model.number="marking.marks[index]"
                  type="number"
                  min="0"
                  :max="criterion.max_points"
                  step="0.01"
                  required
                />
              </div>
              <label
                >Your feedback<textarea
                  v-model="marking.feedback"
                  required
                  minlength="3"
                  maxlength="10000"
                  rows="4"
                  placeholder="What worked well? What should they try next?"
                  @input="session.dirty = true"
                /></label
              ><button class="button primary" :disabled="save.busy.value">
                {{ save.busy.value ? 'Saving…' : 'Save feedback' }}
              </button>
            </form>
          </section>
        </div>
      </div>
      <section v-if="current" class="section-panel submission-history">
        <div class="section-title-row">
          <h2>
            {{
              data.data.value.can_grade ? current.student_name + '’s work' : 'Your work & feedback'
            }}
          </h2>
          <span class="badge">{{ current.state }}</span>
        </div>
        <article
          v-for="version in current.versions"
          :key="version.version"
          class="submission-version"
        >
          <div class="section-title-row">
            <h3>Version {{ version.version }}</h3>
            <small
              >{{ version.submitted_at.slice(0, 16)
              }}<span v-if="version.late" class="badge pending">Late</span></small
            >
          </div>
          <p class="plain-content">{{ version.answer }}</p>
          <a v-if="version.attachment" :href="download(version.attachment)" class="button secondary"
            ><Download :size="16" />Download submitted image</a
          >
          <div
            v-for="feedback in current.feedback.filter((f) => f.version === version.version)"
            :key="feedback.revision"
            class="feedback-note"
          >
            <strong>{{ feedback.score }} / {{ feedback.max_score }} points</strong>
            <p class="plain-content">{{ feedback.feedback }}</p>
            <small>Feedback saved {{ feedback.graded_at.slice(0, 16) }}</small>
          </div>
        </article>
      </section></template
    ></RequestState
  >
</template>
