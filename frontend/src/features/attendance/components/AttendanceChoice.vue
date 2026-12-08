<script setup lang="ts">
import { Check, Clock3, X } from 'lucide-vue-next';
import type { AttendanceStatus } from '@/shared/contracts';
defineProps<{ modelValue: AttendanceStatus; studentName: string; disabled?: boolean }>();
const emit = defineEmits<{ 'update:modelValue': [value: AttendanceStatus] }>();
</script>
<template>
  <div class="attendance-control">
    <div class="segments" role="group" :aria-label="`Attendance for ${studentName}`">
      <button
        :disabled="disabled"
        :aria-pressed="modelValue === 'Present'"
        :class="{ chosen: modelValue === 'Present' }"
        class="present"
        @click="emit('update:modelValue', 'Present')"
      >
        <Check :size="14" />Present</button
      ><button
        :disabled="disabled"
        :aria-pressed="modelValue === 'Late'"
        :class="{ chosen: modelValue === 'Late' }"
        class="late"
        @click="emit('update:modelValue', 'Late')"
      >
        <Clock3 :size="14" />Late</button
      ><button
        :disabled="disabled"
        :aria-pressed="modelValue.startsWith('Absent')"
        :class="{ chosen: modelValue.startsWith('Absent') }"
        class="absent"
        @click="emit('update:modelValue', 'Absent-unexcused')"
      >
        <X :size="14" />Absent
      </button>
    </div>
    <label v-if="modelValue.startsWith('Absent')" class="absence-reason"
      ><span class="sr-only">Absence type for {{ studentName }}</span
      ><select
        :disabled="disabled"
        :value="modelValue"
        @change="
          emit('update:modelValue', ($event.target as HTMLSelectElement).value as AttendanceStatus)
        "
      >
        <option value="Absent-unexcused">Unexcused</option>
        <option value="Absent-excused">Excused</option>
      </select></label
    >
  </div>
</template>
