<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { command, newKey, rpc } from '@/shared/api/client';
import { useResource } from '@/shared/api/resource';
import PageHeading from '@/shared/ui/PageHeading.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import RecoveryForm from '../components/RecoveryForm.vue';
interface Member {
  name: string;
  user: string;
  full_name: string;
  school_role: string;
  active: number;
}
interface AccessWorkspace {
  members: Member[];
  invitations: {
    name: string;
    invited_user: string;
    school_role: string;
    state: string;
    expires_at: string;
  }[];
}
const session = useSession();
const workspace = useResource<AccessWorkspace>();
const busy = ref(false);
const error = ref('');
const success = ref('');
const inviteLink = ref('');
const showForm = ref(false);
const revokeName = ref('');
const revokeReason = ref('');
const revokeKey = ref(newKey());
async function revoke() {
  busy.value = true;
  error.value = '';
  try {
    await command('identity.revoke_invitation', {
      campus: session.selected,
      invitation: revokeName.value,
      reason: revokeReason.value,
      idempotency_key: revokeKey.value,
    });
    revokeName.value = '';
    inviteLink.value = '';
    success.value = 'Invitation revoked. Its private link no longer grants access.';
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not revoke invitation.';
  } finally {
    busy.value = false;
  }
}
const selected = ref<Member>();
const reason = ref('');
const changeKey = ref(newKey());
const roles = [
  'Principal',
  'Coordinator',
  'Admissions',
  'Teacher',
  'Cashier',
  'Accountant',
  'Inventory',
  'Procurement',
  'HR',
  'Transport',
  'Student',
  'Guardian',
];
const form = reactive({
  email: '',
  full_name: '',
  school_role: 'Teacher',
  idempotency_key: newKey(),
});
async function load() {
  await workspace.load('identity.workspace', { campus: session.selected });
}
async function link(name: string) {
  error.value = '';
  try {
    const result = await rpc<{ path: string }>(
      'daymark.api.v1.identity.invitation_link',
      { campus: session.selected, name },
      { post: true },
    );
    inviteLink.value = new URL(result.path, window.location.origin).href;
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not open invitation.';
  }
}
async function invite() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{ invitation: string }>('identity.invite', {
      ...form,
      campus: session.selected,
    });
    form.idempotency_key = newKey();
    showForm.value = false;
    success.value = 'Invitation created. Share its private link directly with the intended person.';
    await load();
    await link(result.invitation);
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not create invitation.';
  } finally {
    busy.value = false;
  }
}
async function change() {
  if (!selected.value) return;
  busy.value = true;
  error.value = '';
  try {
    await command('identity.membership', {
      campus: session.selected,
      idempotency_key: changeKey.value,
      membership: selected.value.name,
      active: !selected.value.active,
      reason: reason.value,
    });
    selected.value = undefined;
    success.value = 'Campus access updated. Existing sessions have been revoked.';
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not update access.';
  } finally {
    busy.value = false;
  }
}
function select(member: Member) {
  selected.value = member;
  reason.value = '';
  changeKey.value = newKey();
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="The right people, the right access."
    description="Invite your school team and manage campus roles."
    ><button class="button primary" @click="showForm = !showForm">
      Invite someone
    </button></PageHeading
  ><NoticeBanner :message="error" kind="error" /><NoticeBanner :message="success" kind="success" />
  <section v-if="inviteLink" class="inline-form">
    <div class="section-title-row">
      <h2>A private invitation link</h2>
      <button class="text-link" @click="inviteLink = ''">Hide link</button>
    </div>
    <label
      >Invitation link<input
        :value="inviteLink"
        readonly
        @focus="($event.target as HTMLInputElement).select()"
    /></label>
    <p class="form-help">
      Valid for seven days and one acceptance. Email delivery is not configured; no email has been
      sent.
    </p>
  </section>
  <form v-if="showForm" class="inline-form" @submit.prevent="invite">
    <h2>Welcome someone to your school</h2>
    <div class="form-grid three">
      <label
        >Full name<input v-model="form.full_name" required minlength="2" maxlength="100" /></label
      ><label>Email<input v-model="form.email" type="email" required /></label
      ><label
        >Campus role<select v-model="form.school_role">
          <option v-for="role in roles" :key="role">{{ role }}</option>
        </select></label
      >
    </div>
    <p class="form-help">
      This invitation grants access only to {{ session.campus?.campus_name }}. Student and guardian
      records require a separately verified relationship.
    </p>
    <button class="button primary" :disabled="busy">
      {{ busy ? 'Creating invitation…' : 'Create invitation' }}
    </button>
  </form>
  <form v-if="selected" class="inline-form" @submit.prevent="change">
    <h2>
      {{ selected.active ? 'Remove' : 'Restore' }} {{ selected.full_name }}’s
      {{ selected.school_role.toLowerCase() }} access
    </h2>
    <label>Reason<input v-model="reason" required minlength="5" maxlength="500" /></label>
    <div class="footer-actions">
      <button class="button primary" :disabled="busy">Confirm access change</button
      ><button class="button secondary" type="button" @click="selected = undefined">Cancel</button>
    </div>
  </form>
  <form v-if="revokeName" class="inline-form" @submit.prevent="revoke">
    <h2>Revoke pending invitation</h2>
    <label>Revocation reason<input v-model="revokeReason" required minlength="5" /></label
    ><button class="button primary" :disabled="busy">Revoke invitation</button
    ><button class="button secondary" type="button" @click="revokeName = ''">Cancel</button>
  </form>
  <RequestState :loading="workspace.loading.value" :error="workspace.error.value" @retry="load"
    ><template v-if="workspace.data.value"
      ><div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>School member</th>
              <th>Campus role</th>
              <th>Access</th>
              <th><span class="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="member in workspace.data.value.members" :key="member.name">
              <td>
                <strong>{{ member.full_name }}</strong
                ><small>{{ member.user }}</small>
              </td>
              <td>{{ member.school_role }}</td>
              <td>
                <span :class="['badge', member.active ? 'success' : 'pending']">{{
                  member.active ? 'Active' : 'Removed'
                }}</span>
              </td>
              <td>
                <button
                  v-if="member.user !== session.state.user && member.school_role !== 'Owner'"
                  class="text-link"
                  @click="select(member)"
                >
                  {{ member.active ? 'Remove access' : 'Restore access' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <RecoveryForm :members="workspace.data.value.members" />
      <h2 class="subsection-heading">Invitations</h2>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Invited person</th>
              <th>Role</th>
              <th>Status</th>
              <th>Expires</th>
              <th><span class="sr-only">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="invite in workspace.data.value.invitations" :key="invite.name">
              <td>{{ invite.invited_user }}</td>
              <td>{{ invite.school_role }}</td>
              <td>{{ invite.state }}</td>
              <td>{{ invite.expires_at.slice(0, 10) }}</td>
              <td>
                <button
                  v-if="invite.state === 'Pending'"
                  class="text-link"
                  @click="link(invite.name)"
                >
                  Open link</button
                ><button
                  v-if="invite.state === 'Pending'"
                  class="text-link"
                  @click="
                    revokeName = invite.name;
                    revokeReason = '';
                    revokeKey = newKey();
                  "
                >
                  Revoke
                </button>
              </td>
            </tr>
            <tr v-if="!workspace.data.value.invitations.length">
              <td colspan="5" class="table-empty">
                No pending welcomes. Invite your first colleague above.
              </td>
            </tr>
          </tbody>
        </table>
      </div></template
    ></RequestState
  >
</template>
