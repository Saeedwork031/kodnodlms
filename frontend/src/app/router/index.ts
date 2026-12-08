import { createRouter, createWebHistory } from 'vue-router';
import { useSession } from '@/shared/auth/session';

export const router = createRouter({
  history: createWebHistory('/daymark/'),
  routes: [
    {
      path: '/login',
      component: () => import('@/features/identity/pages/LoginPage.vue'),
      meta: { public: true },
    },
    {
      path: '/accept',
      component: () => import('@/features/identity/pages/AcceptPage.vue'),
      meta: { public: true },
    },
    {
      path: '/recover',
      component: () => import('@/features/identity/pages/RecoverPage.vue'),
      meta: { public: true },
    },
    { path: '/no-access', component: () => import('@/features/identity/pages/NoAccessPage.vue') },
    { path: '/access', component: () => import('@/features/identity/pages/AccessPage.vue') },
    { path: '/service', component: () => import('@/features/onboarding/pages/ServicePage.vue') },
    { path: '/support', component: () => import('@/features/onboarding/pages/SupportPage.vue') },
    { path: '/inbox', component: () => import('@/features/notifications/pages/InboxPage.vue') },
    { path: '/setup', component: () => import('@/features/onboarding/pages/SetupPage.vue') },
    { path: '/', component: () => import('@/features/reporting/pages/OverviewPage.vue') },
    {
      path: '/students/admissions',
      component: () => import('@/features/admissions/pages/AdmissionsPage.vue'),
    },
    {
      path: '/students/new',
      component: () => import('@/features/admissions/pages/AddStudentPage.vue'),
    },
    {
      path: '/students/:student',
      component: () => import('@/features/students/pages/StudentPage.vue'),
    },
    { path: '/students', component: () => import('@/features/students/pages/StudentsPage.vue') },
    { path: '/portal', component: () => import('@/features/portals/pages/PortalPage.vue') },
    {
      path: '/quizzes/new',
      component: () => import('@/features/assessments/pages/NewQuizPage.vue'),
    },
    {
      path: '/quizzes/:quiz',
      component: () => import('@/features/assessments/pages/QuizPage.vue'),
    },
    { path: '/exams', component: () => import('@/features/assessments/pages/ExamsPage.vue') },
    { path: '/exams/:exam', component: () => import('@/features/assessments/pages/ExamPage.vue') },
    { path: '/homework', component: () => import('@/features/assignments/pages/HomeworkPage.vue') },
    {
      path: '/homework/new',
      component: () => import('@/features/assignments/pages/NewHomeworkPage.vue'),
    },
    {
      path: '/homework/:homework',
      component: () => import('@/features/assignments/pages/HomeworkDetailPage.vue'),
    },
    { path: '/learning', component: () => import('@/features/courses/pages/CoursesPage.vue') },
    {
      path: '/learning/:course',
      component: () => import('@/features/courses/pages/CoursePage.vue'),
    },
    { path: '/timetable', component: () => import('@/features/scheduling/pages/SchedulePage.vue') },
    { path: '/academics', component: () => import('@/features/academics/pages/AcademicsPage.vue') },
    {
      path: '/attendance/monthly',
      component: () => import('@/features/attendance/pages/MonthlyPage.vue'),
    },
    {
      path: '/attendance',
      component: () => import('@/features/attendance/pages/AttendancePage.vue'),
    },
    {
      path: '/purchasing',
      component: () => import('@/features/purchasing/pages/PurchasesPage.vue'),
    },
    {
      path: '/purchasing/:request',
      component: () => import('@/features/purchasing/pages/PurchasePage.vue'),
    },
    { path: '/sales', component: () => import('@/features/sales/pages/SalesPage.vue') },
    { path: '/sales/:sale', component: () => import('@/features/sales/pages/SalePage.vue') },
    { path: '/inventory', component: () => import('@/features/inventory/pages/InventoryPage.vue') },
    { path: '/study-packs', component: () => import('@/features/study_packs/pages/PacksPage.vue') },
    { path: '/employees', component: () => import('@/features/employees/pages/EmployeesPage.vue') },
    {
      path: '/employees/:employee',
      component: () => import('@/features/employees/pages/EmployeePage.vue'),
    },
    {
      path: '/staff-attendance',
      component: () => import('@/features/staff_attendance/pages/StaffAttendancePage.vue'),
    },
    { path: '/leave', component: () => import('@/features/leave/pages/LeavePage.vue') },
    { path: '/fleet', component: () => import('@/features/fleet/pages/FleetPage.vue') },
    { path: '/fleet/:vehicle', component: () => import('@/features/fleet/pages/VehiclePage.vue') },
    { path: '/transport', component: () => import('@/features/transport/pages/TransportPage.vue') },
    { path: '/imports', component: () => import('@/features/imports/pages/ImportsPage.vue') },
    { path: '/imports/:batch', component: () => import('@/features/imports/pages/ImportPage.vue') },
    { path: '/reports', component: () => import('@/features/reporting/pages/ReportsPage.vue') },
    { path: '/reports/:job', component: () => import('@/features/reporting/pages/ReportPage.vue') },
    {
      path: '/operations',
      component: () => import('@/features/operations/pages/OperationsPage.vue'),
    },
    { path: '/payroll', component: () => import('@/features/payroll/pages/PayrollPage.vue') },
    {
      path: '/payroll/:run',
      component: () => import('@/features/payroll/pages/PayrollRunPage.vue'),
    },
    { path: '/payslips', component: () => import('@/features/payroll/pages/PayslipsPage.vue') },
    { path: '/fees', component: () => import('@/features/fees/pages/FeesPage.vue') },
    { path: '/fees/setup', component: () => import('@/features/fees/pages/FinanceSetupPage.vue') },
    {
      path: '/accounting',
      component: () => import('@/features/accounting/pages/AccountingPage.vue'),
    },
    {
      path: '/accounting/:request',
      component: () => import('@/features/accounting/pages/RequestPage.vue'),
    },
    { path: '/fees/policies', component: () => import('@/features/fees/pages/PoliciesPage.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior: () => ({ top: 0 }),
});
router.beforeEach(async (to) => {
  const session = useSession();
  if (!session.ready || session.state.authenticated) {
    try {
      await session.bootstrap();
    } catch {
      return false;
    }
  }
  if (session.dirty && !window.confirm('Leave this page without saving your changes?'))
    return false;
  session.dirty = false;
  if (!session.state.authenticated && !to.meta.public) return '/login';
  if (
    session.state.authenticated &&
    session.state.support_read_only &&
    !session.campus &&
    to.path !== '/service'
  )
    return '/service';
  if (session.state.authenticated && session.restricted && to.path !== '/service') {
    const ownerExport =
      session.campus?.roles.includes('Owner') &&
      session.state.service?.export_policy === 'Owner exports' &&
      /^\/reports(?:\/|$)/.test(to.path);
    if (!ownerExport) return '/service';
  }
  if (
    session.state.authenticated &&
    session.state.support_read_only &&
    !['/service', '/support', '/no-access'].includes(to.path)
  )
    return session.campus ? '/support' : '/service';
  if (
    session.state.authenticated &&
    to.path === '/' &&
    session.campus &&
    !session.campus.roles.some((r) =>
      ['Owner', 'Principal', 'Coordinator', 'Admissions', 'Teacher'].includes(r),
    )
  ) {
    if (session.campus.roles.some((r) => ['Student', 'Guardian'].includes(r))) return '/portal';
    if (session.campus.roles.some((r) => ['Cashier', 'Accountant'].includes(r))) return '/fees';
    if (session.campus.roles.some((r) => ['Inventory', 'Procurement'].includes(r)))
      return '/inventory';
    if (session.campus.roles.includes('HR')) return '/employees';
    if (session.campus.roles.includes('Transport')) return '/transport';
  }
  if (session.state.authenticated && to.path === '/login')
    return session.campus ? '/' : session.state.can_setup ? '/setup' : '/no-access';
  if (
    session.state.authenticated &&
    !session.campus &&
    !to.meta.public &&
    !['/setup', '/no-access', '/service'].includes(to.path)
  )
    return session.state.can_setup ? '/setup' : '/no-access';
});
