<script setup lang="ts">
import { ref, watch } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
const props = defineProps<{ kind: 'Admission' | 'Employee'; record: string }>();
interface PrivateDocument {
  name: string;
  category: string;
  state: 'Active' | 'Retired';
  creation: string;
}
const session = useSession(),
  data = useResource<{ documents: PrivateDocument[] }>(),
  command = useCommand();
const category = ref(''),
  reason = ref(''),
  image = ref(''),
  error = ref(''),
  message = ref(''),
  retireReason = ref('');
async function load() {
  await data.load('documents.listing', {
    campus: session.selected,
    kind: props.kind,
    record: props.record,
  });
}
async function choose(event: Event) {
  image.value = '';
  error.value = '';
  const file = (event.target as HTMLInputElement).files?.[0];
  if (!file) return;
  if (file.size > 5 * 1024 * 1024 || !['image/png', 'image/jpeg'].includes(file.type)) {
    error.value = 'Choose a PNG or JPEG image no larger than 5 MB.';
    return;
  }
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    let binary = '';
    for (let i = 0; i < bytes.length; i += 16384)
      binary += String.fromCharCode(...bytes.subarray(i, i + 16384));
    image.value = btoa(binary);
  } catch {
    error.value = 'The selected image could not be read.';
  }
}
async function upload() {
  message.value = '';
  if (
    await command.send('documents.upload', {
      campus: session.selected,
      kind: props.kind,
      record: props.record,
      category: category.value,
      reason: reason.value,
      image_base64: image.value,
    })
  ) {
    image.value = '';
    message.value = 'Private document saved.';
    await load();
  }
}
async function retire(document: string) {
  if (
    await command.send('documents.retire', {
      campus: session.selected,
      document,
      reason: retireReason.value,
    })
  ) {
    retireReason.value = '';
    await load();
  }
}
function url(document: string) {
  return (
    '/api/method/daymark.api.v1.documents.download?' +
    new URLSearchParams({ campus: session.selected, document })
  );
}
watch(
  () => [props.kind, props.record],
  async () => {
    category.value = '';
    reason.value = '';
    image.value = '';
    message.value = '';
    await load();
  },
  { immediate: true },
);
</script>
<template>
  <section class="section-panel commerce-form homework-form">
    <h2>Private documents</h2>
    <p v-if="kind === 'Admission'" class="form-help">
      Optional: upload a document only if you want to keep a private copy. Uploads do not affect
      admission approval.
    </p>
    <p class="form-help">
      Only authorized admission or HR staff can open these records. Upload a clear PNG or JPEG scan,
      up to 5 MB. Saved copies have metadata removed; retired copies remain in history.
    </p>
    <NoticeBanner :message="error || command.error.value" kind="error" /><NoticeBanner
      :message="message"
    />
    <form class="form-grid two" @submit.prevent="upload">
      <label
        >Document category<input
          v-model="category"
          minlength="2"
          maxlength="80"
          required
          placeholder="e.g. Birth certificate or signed form"
      /></label>
      <label
        >Document image<input type="file" accept="image/png,image/jpeg" required @change="choose"
      /></label>
      <label
        >Verification note<input v-model="reason" minlength="5" maxlength="500" required
      /></label>
      <div class="form-actions">
        <button class="button secondary" :disabled="!image || command.busy.value">
          Save private document
        </button>
      </div>
    </form>
    <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load">
      <template v-if="data.data.value">
        <p v-if="!data.data.value.documents.length" class="form-help">
          No private documents saved yet.
        </p>
        <label v-else
          >Retirement reason<input
            v-model="retireReason"
            minlength="5"
            maxlength="500"
            placeholder="Explain a replacement or invalid scan"
        /></label>
        <div v-for="doc in data.data.value.documents" :key="doc.name" class="followup-row">
          <div>
            <strong>{{ doc.category }}</strong
            ><small>{{ doc.state }} · {{ doc.creation }}</small>
          </div>
          <a class="text-link" :href="url(doc.name)">Download image</a>
          <button
            v-if="doc.state === 'Active'"
            type="button"
            class="button quiet"
            :disabled="retireReason.length < 5 || command.busy.value"
            @click="retire(doc.name)"
          >
            Retire copy
          </button>
        </div>
      </template>
    </RequestState>
  </section>
</template>
