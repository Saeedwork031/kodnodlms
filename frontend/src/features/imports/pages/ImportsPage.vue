<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { rpc } from '@/shared/api/client';
import { downloadText } from '@/shared/api/download';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import ImportForm from '../components/ImportForm.vue';
import type { ImportWorkspace } from '../types';
const session = useSession(),
  router = useRouter(),
  data = useResource<ImportWorkspace>();
const adding = ref(false),
  exportClass = ref(''),
  exportError = ref(''),
  exporting = ref(false),
  exported = ref('');
async function load() {
  await data.load('imports.workspace', { campus: session.selected });
}
async function open(batch: string) {
  await router.push('/imports/' + batch);
}
async function exportRows() {
  exportError.value = '';
  exporting.value = true;
  try {
    const result = await rpc<{
      filename: string;
      csv: string;
      row_count: number;
      generated_at: string;
    }>(
      'daymark.api.v1.imports.export_students',
      { campus: session.selected, school_class: exportClass.value },
      { post: true },
    );
    downloadText(result.filename, result.csv);
    exported.value = `${result.row_count} enrollment rows exported · ${result.generated_at}`;
  } catch (error) {
    exportError.value = error instanceof Error ? error.message : 'Export could not be completed.';
  } finally {
    exporting.value = false;
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Bring your school records together."
    description="Review school records before import, follow progress and export authorized records."
    ><button class="button primary" @click="adding = true">Import records</button></PageHeading
  >
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <ImportForm
        v-if="adding"
        :workspace="data.data.value"
        @saved="open"
        @cancel="adding = false"
      />
      <section class="section-panel commerce-summary">
        <h2>Import history</h2>
        <p class="form-help">
          Approvals, accepted rows and external IDs are retained when a job pauses or stops.
        </p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Source / created</th>
                <th>Records / class</th>
                <th>Rows</th>
                <th>State</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="b in data.data.value.batches" :key="b.name">
                <td>
                  <RouterLink :to="'/imports/' + b.name">{{ b.source_system }}</RouterLink
                  ><small>{{ b.creation }}</small>
                </td>
                <td>
                  {{ b.kind
                  }}<small>
                    {{
                      data.data.value.classes.find((c) => c.name === b.school_class)?.class_name ||
                      b.school_class
                    }}
                  </small>
                </td>
                <td>{{ b.total }}</td>
                <td>
                  {{ b.state }}<small v-if="b.last_error">{{ b.last_error }}</small>
                </td>
              </tr>
              <tr v-if="!data.data.value.batches.length">
                <td colspan="4" class="table-empty">
                  No imports yet. Start with a dry review of your records.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <form
        v-if="data.data.value.kinds.includes('Students')"
        class="section-panel commerce-form homework-form"
        @submit.prevent="exportRows"
      >
        <h2>Export enrollment history</h2>
        <p class="form-help">
          Includes student identity, birth/admission dates, class enrollment dates and source record
          IDs for the selected class. Keep exported files in your school's approved storage.
        </p>
        <NoticeBanner :message="exportError" kind="error" /><NoticeBanner
          :message="exported"
        /><label
          >Export class<select v-model="exportClass" required>
            <option value="">Choose class</option>
            <option v-for="c in data.data.value.classes" :key="c.name" :value="c.name">
              {{ c.class_name }}
            </option>
          </select></label
        >
        <div><button class="button secondary" :disabled="exporting">Export CSV</button></div>
      </form>
    </template></RequestState
  >
</template>
