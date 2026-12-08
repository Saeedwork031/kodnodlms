<script setup lang="ts">
import { computed, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import {
  LayoutDashboard,
  UsersRound,
  CalendarCheck2,
  Wallet,
  Bell,
  ChevronDown,
  Menu,
  X,
  LogOut,
  Plus,
  CheckCheck,
  CalendarDays,
  ShieldCheck,
  BookOpen,
  Package,
} from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { initials } from '@/shared/formatters';
import { useResource } from '@/shared/api/resource';
import type { Notice } from '@/shared/contracts';
const session = useSession();
const router = useRouter();
const mobileOpen = ref(false);
const noticesOpen = ref(false);
const notices = useResource<Notice[]>();
const nav = computed(() => {
  const roles = session.campus?.roles || [];
  const has = (...values: string[]) => roles.some((role) => values.includes(role));
  if (session.restricted)
    return [
      { to: '/service', label: 'School service', icon: ShieldCheck },
      ...(has('Owner') && session.state.service?.export_policy === 'Owner exports'
        ? [{ to: '/reports', label: 'School exports', icon: LayoutDashboard }]
        : []),
    ];
  if (session.state.support_read_only)
    return [
      { to: '/support', label: 'Classroom support', icon: CalendarCheck2 },
      { to: '/service', label: 'Support access', icon: ShieldCheck },
    ];
  return [
    { to: '/inbox', label: 'Inbox & approvals', icon: Bell },
    ...(has('Owner', 'Principal', 'Coordinator', 'Admissions', 'Teacher')
      ? [
          { to: '/', label: 'Overview', icon: LayoutDashboard },
          { to: '/students', label: 'Students', icon: UsersRound },
        ]
      : []),
    ...(has('Student', 'Guardian')
      ? [{ to: '/portal', label: 'My school', icon: UsersRound }]
      : []),
    ...(has('Owner', 'Principal', 'Coordinator', 'Teacher')
      ? [
          { to: '/attendance', label: 'Attendance', icon: CalendarCheck2 },
          { to: '/timetable', label: 'Timetable', icon: CalendarDays },
          { to: '/exams', label: 'Exams & results', icon: CalendarCheck2 },
        ]
      : []),
    ...(has('Owner', 'Principal', 'Coordinator', 'Teacher', 'Student')
      ? [
          { to: '/learning', label: 'Learning', icon: BookOpen },
          { to: '/homework', label: 'Homework', icon: CalendarCheck2 },
        ]
      : []),
    ...(has('Owner', 'Principal', 'Cashier', 'Accountant')
      ? [{ to: '/fees', label: 'Fees & accounts', icon: Wallet }]
      : []),
    ...(has('Owner', 'Principal', 'Accountant')
      ? [{ to: '/accounting', label: 'Accounting approvals', icon: Wallet }]
      : []),
    ...(has('Owner', 'Principal', 'HR', 'Accountant')
      ? [{ to: '/payroll', label: 'Payroll', icon: Wallet }]
      : []),
    ...(has('Owner', 'Principal', 'Coordinator', 'Inventory', 'Procurement', 'Accountant')
      ? [{ to: '/inventory', label: 'Stock & supplies', icon: Package }]
      : []),
    ...(has('Owner', 'Principal', 'Inventory', 'Procurement', 'Accountant')
      ? [{ to: '/purchasing', label: 'Purchases', icon: Package }]
      : []),
    ...(has('Owner', 'Principal', 'Inventory', 'Cashier', 'Accountant')
      ? [{ to: '/sales', label: 'Shop & returns', icon: Package }]
      : []),
    ...(has('Owner') ? [{ to: '/access', label: 'Access & people', icon: ShieldCheck }] : []),
    ...(has('Owner') ? [{ to: '/service', label: 'School service', icon: ShieldCheck }] : []),
    ...(has('Owner', 'Principal', 'Admissions', 'HR', 'Accountant')
      ? [{ to: '/imports', label: 'Import & export', icon: UsersRound }]
      : []),
    ...(has('Owner', 'Principal')
      ? [{ to: '/operations', label: 'Service health', icon: ShieldCheck }]
      : []),
    ...(has(
      'Owner',
      'Principal',
      'Coordinator',
      'Teacher',
      'Cashier',
      'Accountant',
      'HR',
      'Inventory',
      'Transport',
    )
      ? [{ to: '/reports', label: 'Reports', icon: LayoutDashboard }]
      : []),
    ...(has('Owner', 'Principal', 'Coordinator', 'Transport', 'Accountant')
      ? [
          { to: '/fleet', label: 'Fleet & drivers', icon: Package },
          { to: '/transport', label: 'Routes & fares', icon: CalendarDays },
        ]
      : []),
    ...(has('Owner', 'Principal', 'HR')
      ? [
          { to: '/employees', label: 'Employees & contracts', icon: UsersRound },
          { to: '/staff-attendance', label: 'Staff attendance', icon: CalendarCheck2 },
        ]
      : []),
    ...(has(
      'Owner',
      'Principal',
      'HR',
      'Coordinator',
      'Teacher',
      'Admissions',
      'Cashier',
      'Accountant',
      'Inventory',
      'Procurement',
      'Transport',
    )
      ? [
          { to: '/leave', label: 'Time off', icon: CalendarDays },
          { to: '/payslips', label: 'My payslips', icon: Wallet },
        ]
      : []),
  ];
});
const name = computed(() => session.state.full_name || 'School member');
function changeCampus(event: Event) {
  const el = event.target as HTMLSelectElement;
  if (!session.switchCampus(el.value)) el.value = session.selected;
}
async function logout() {
  if (await session.logout()) await router.push('/login');
}
async function toggleNotices() {
  noticesOpen.value = !noticesOpen.value;
  if (noticesOpen.value) await notices.load('school.notifications', { campus: session.selected });
}
</script>
<template>
  <a class="skip-link" href="#main-content">Skip to content</a>
  <div class="workspace">
    <div v-if="mobileOpen" class="nav-overlay" @click="mobileOpen = false" />
    <aside :class="['sidebar', { open: mobileOpen }]">
      <RouterLink class="wordmark" to="/" aria-label="Daymark home"
        ><span class="brand-icon"><CheckCheck :size="23" /></span>daymark<span class="brand-dot"
          >.</span
        ></RouterLink
      >
      <button
        class="icon-button mobile-close"
        aria-label="Close navigation"
        @click="mobileOpen = false"
      >
        <X :size="20" />
      </button>
      <p class="nav-caption">YOUR SCHOOL</p>
      <nav aria-label="Main navigation">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          :exact-active-class="'selected'"
          class="nav-item"
          @click="mobileOpen = false"
          ><component :is="item.icon" :size="19" /><span>{{ item.label }}</span
          ><span v-if="item.to === '/attendance'" class="nav-indicator"
        /></RouterLink>
      </nav>
      <div class="sidebar-bottom">
        <RouterLink
          v-if="session.state.can_setup && !session.restricted"
          to="/setup"
          class="nav-item"
          ><Plus :size="18" />Add a campus</RouterLink
        >
        <div class="profile">
          <span class="avatar profile-avatar">{{ initials(name) }}</span>
          <div>
            <strong>{{ name }}</strong
            ><small>{{ session.campus?.roles[0] }}</small>
          </div>
          <button class="icon-button" title="Sign out" aria-label="Sign out" @click="logout">
            <LogOut :size="17" />
          </button>
        </div>
      </div>
    </aside>
    <div class="workspace-body">
      <header class="topbar">
        <div class="context-controls">
          <button
            class="icon-button mobile-menu"
            aria-label="Open navigation"
            @click="mobileOpen = true"
          >
            <Menu :size="22" /></button
          ><label class="campus-select"
            ><span class="campus-mark" /><span class="sr-only">Campus</span
            ><select :value="session.selected" @change="changeCampus">
              <option v-for="c in session.state.campuses" :key="c.name" :value="c.name">
                {{ c.campus_name }}
              </option></select
            ><ChevronDown :size="14" /></label
          ><span class="context-divider" /><span class="session-label">{{
            session.campus?.academic_year
          }}</span
          ><span v-if="session.campus?.is_demo" class="demo-label">Demo school</span>
        </div>
        <div class="top-actions">
          <button
            v-if="!session.state.support_read_only && !session.restricted"
            class="icon-button"
            aria-label="Notifications"
            :aria-expanded="noticesOpen"
            @click="toggleNotices"
          >
            <Bell :size="21" /></button
          ><span class="avatar top-avatar">{{ initials(name) }}</span>
        </div>
        <section v-if="noticesOpen" class="notification-panel" aria-label="Notifications">
          <strong>Your updates</strong>
          <p v-if="notices.loading.value">Loading…</p>
          <p v-else-if="notices.error.value" role="alert">{{ notices.error.value }}</p>
          <p v-else-if="!notices.data.value?.length">You’re all caught up.</p>
          <article v-for="notice in notices.data.value" :key="notice.name">
            <strong>{{ notice.title }}</strong>
            <p>{{ notice.body }}</p>
          </article>
        </section>
      </header>
      <main id="main-content" tabindex="-1" class="main-content"><slot /></main>
      <footer class="app-footer">
        <span>One school day at a time.</span
        ><span>Daymark · {{ session.campus?.school_name }}</span>
      </footer>
    </div>
  </div>
</template>
