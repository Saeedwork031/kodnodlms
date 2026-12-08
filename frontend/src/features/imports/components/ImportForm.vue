<script setup lang="ts">
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { downloadText } from '@/shared/api/download';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { ImportBatch, ImportWorkspace } from '../types';
const props = defineProps<{ workspace: ImportWorkspace }>();
const emit = defineEmits<{ saved: [batch: string]; cancel: [] }>();
const session = useSession(),
  command = useCommand();
const schoolClass = ref(''),
  sourceSystem = ref(''),
  csvText = ref(''),
  fileError = ref('');
const mapping = reactive<Record<string, string>>({});
const kind = ref<ImportBatch['kind']>(props.workspace.kinds[0] || 'Students');
const fields = computed(() => props.workspace.templates[kind.value] || []);
watch(kind, () => {
  schoolClass.value = '';
  csvText.value = '';
  for (const key of Object.keys(mapping)) delete mapping[key];
});
watch([schoolClass, sourceSystem, csvText], () => {
  session.dirty = true;
});
onBeforeUnmount(() => {
  session.dirty = false;
});
async function chooseFile(event: Event) {
  fileError.value = '';
  const file = (event.target as HTMLInputElement).files?.[0];
  if (!file) return;
  if (file.size > 2_000_000) {
    fileError.value = 'Choose a UTF-8 CSV no larger than 2 MB.';
    return;
  }
  try {
    csvText.value = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
  } catch {
    fileError.value = 'This file is not valid UTF-8 text. Export it as UTF-8 CSV.';
  }
}
function template() {
  downloadText('daymark-import-template.csv', fields.value.join(',') + '\r\n');
}
async function stage() {
  const selected = Object.fromEntries(
    Object.entries(mapping)
      .filter(([, value]) => value.trim())
      .map(([key, value]) => [key, value.trim()]),
  );
  const result = await command.send<{ batch: string }>('imports.stage', {
    campus: session.selected,
    kind: kind.value,
    school_class: schoolClass.value || null,
    source_system: sourceSystem.value,
    csv_text: csvText.value,
    mapping: selected,
  });
  if (result) {
    session.dirty = false;
    emit('saved', result.batch);
  }
}
</script>
<template>
  <form class="section-panel commerce-form homework-form" @submit.prevent="stage">
    <h2>Review records before importing</h2>
    <label
      >Record type<select v-model="kind">
        <option v-for="option in workspace.kinds" :key="option">{{ option }}</option>
      </select></label
    >
    <p v-if="kind === 'Students'" class="form-help">
      Dry run saves a private review. Students are created only after an owner or principal approves
      it. Imported students keep their original dates and do not receive new admission charges.
    </p>
    <p v-else-if="kind === 'Staff Attendance'" class="form-help">
      Import new workdays using employee IDs from the staff register. Existing days require a
      reviewed correction. Validated leave and closed months remain protected.
    </p>
    <p v-else class="form-help">
      Import outstanding receivables using student IDs and original invoice dates. Dry review
      creates no invoices. A different owner or principal must approve the batch; approved rows post
      against the configured opening-balance account. These are existing balances, so no new
      admission charges are created.
    </p>
    <NoticeBanner :message="fileError || command.error.value" kind="error" />
    <div class="form-grid two">
      <label v-if="kind === 'Students'"
        >Enrollment class<select v-model="schoolClass" required>
          <option value="">Choose class</option>
          <option v-for="c in workspace.classes" :key="c.name" :value="c.name">
            {{ c.class_name }}
          </option>
        </select></label
      >
      <label
        >Source system ID<input
          v-model="sourceSystem"
          required
          pattern="[A-Za-z0-9_-]+"
          minlength="2"
          maxlength="60"
          placeholder="legacy-register"
        /><small>Reuse this ID for later imports from the same system.</small></label
      >
    </div>
    <div class="form-actions">
      <button type="button" class="button secondary" @click="template">
        Download empty template</button
      ><label
        >Read a CSV file<input type="file" accept=".csv,text/csv" @change="chooseFile"
      /></label>
    </div>
    <label
      >CSV records<textarea
        v-model="csvText"
        required
        rows="9"
        maxlength="2000000"
        spellcheck="false"
        :placeholder="fields.join(',')"
      />
    </label>
    <p class="form-help">
      UTF-8, at most 2 MB and 5,000 rows. Dates use YYYY-MM-DD. Every row needs a stable external
      ID. Keep the source system and IDs unchanged when retrying an import.
    </p>
    <details>
      <summary>Map different column names</summary>
      <p class="form-help">
        Leave all blank to match template names. When mapping, include each required field in the
        downloaded template. The review reports missing columns and invalid rows.
      </p>
      <div class="form-grid two">
        <label v-for="field in fields" :key="field"
          >{{ field }}<input v-model="mapping[field]" :placeholder="'CSV column for ' + field"
        /></label>
      </div>
    </details>
    <div class="form-actions">
      <button class="button primary" :disabled="command.busy.value">
        {{ command.busy.value ? 'Validating…' : 'Run dry review' }}</button
      ><button type="button" class="button quiet" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>
