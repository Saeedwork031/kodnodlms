<script setup lang="ts">
import { onMounted } from 'vue';
import { RouterLink } from 'vue-router';
import { ClipboardList, ArrowUpRight } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import type { HomeworkCard } from '../types';
const session = useSession();
const data = useResource<{ homework: HomeworkCard[]; can_create: boolean }>();
function load() {
  return data.load('assignments.workspace', { campus: session.selected });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Small steps. Deeper understanding."
    description="Set meaningful homework, make room for practice, and keep feedback connected to every version."
    ><RouterLink v-if="data.data.value?.can_create" class="button primary" to="/homework/new"
      >Set homework</RouterLink
    ></PageHeading
  ><RequestState
    :loading="data.loading.value"
    :error="data.error.value"
    :empty="data.data.value?.homework.length === 0"
    empty-title="A little practice goes a long way"
    empty-description="Published homework for your courses will appear here."
    @retry="load"
    ><div class="homework-grid">
      <RouterLink
        v-for="item in data.data.value?.homework"
        :key="item.name"
        :to="`/homework/${item.name}`"
        class="homework-card"
        ><div class="homework-card-top">
          <span class="subject-icon"><ClipboardList :size="21" /></span
          ><span :class="['badge', item.state === 'Published' ? 'success' : 'pending']">{{
            item.state
          }}</span>
        </div>
        <h2>{{ item.title }}</h2>
        <p>Due {{ item.due_at.slice(0, 16) }}</p>
        <div class="homework-card-footer">
          <span v-if="item.submission"
            >{{ item.submission.state }} · version {{ item.submission.version
            }}{{ item.submission.late ? ' · late' : '' }}</span
          ><span v-else-if="item.submission_count !== null"
            >{{ item.submission_count }}
            {{ item.submission_count === 1 ? 'submission' : 'submissions' }}</span
          ><span v-else>Ready when you are</span><ArrowUpRight :size="19" /></div
      ></RouterLink></div
  ></RequestState>
</template>
