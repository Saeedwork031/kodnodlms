<script setup lang="ts">
import { ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const props = defineProps<{ accounts: { name: string; account_name: string }[] }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession();
const command = useCommand();
const title = ref('School store');
const account = ref('');
async function save() {
  if (
    await command.send('inventory.configure', {
      campus: session.selected,
      warehouse_name: title.value,
      adjustment_account: account.value,
    })
  ) {
    session.dirty = false;
    emit('saved');
  }
}
</script>
<template>
  <form class="section-panel homework-form" @submit.prevent="save" @input="session.dirty = true">
    <h2>Set up your campus store</h2>
    <p class="form-help">
      Choose where stock will be kept and which approved expense account records stock adjustments.
      Each campus has its own warehouse.
    </p>
    <NoticeBanner :message="command.error.value" kind="error" /><label
      >Warehouse name<input v-model="title" required maxlength="80" /></label
    ><label
      >Stock adjustment account<select v-model="account" required>
        <option value="">Choose account</option>
        <option v-for="a in props.accounts" :key="a.name" :value="a.name">
          {{ a.account_name }}
        </option>
      </select></label
    ><button class="button primary" :disabled="command.busy.value">Configure store</button>
  </form>
</template>
