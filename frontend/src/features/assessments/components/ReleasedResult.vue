<script setup lang="ts">
import type { ReportCard } from '../types';
defineProps<{ card: ReportCard }>();
</script>
<template>
  <article class="released-result">
    <div class="section-title-row">
      <div>
        <p class="eyebrow">RELEASED SCHOOL RESULT · VERSION {{ card.version }}</p>
        <h3>{{ card.exam }}</h3>
        <p>{{ card.subject.split(' · ')[0] }} · {{ card.exam_date }}</p>
      </div>
      <div class="result-grade">
        <strong>{{ card.grade }}</strong
        ><span>{{ card.total_score }} / {{ card.maximum_score }}</span>
      </div>
    </div>
    <div v-for="criterion in card.criteria" :key="criterion.label" class="record-line">
      <span>{{ criterion.label }}</span
      ><strong>{{ criterion.score }} / {{ criterion.maximum }}</strong>
    </div>
    <p v-if="card.attendance.startsWith('Absent')" class="badge pending">{{ card.attendance }}</p>
    <p v-if="card.comment" class="plain-content">{{ card.comment }}</p>
    <small>Released {{ card.released_at.slice(0, 16) }} · {{ card.class_name }}</small>
  </article>
</template>
