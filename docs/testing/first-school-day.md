# First school day — observed evidence

- **Environment:** local Frappe v16.61.0, Education tag v16.1.0, MariaDB 11.8.10, Vue 3.5.46, Vite 8.4.0; synthetic `daymark.localhost`, 2026-12-01. No external messages sent.
- **Flow:** sign in as `owner@daymark.test` → create Crescent School / Lahore campus → create eight sample Grade 7 A students → mark Bilal Raza absent → save → reload → dashboard → sign out/in → reopen saved register.
- **Observed:** one saved daily register; 7 present, 1 absent in the register and dashboard; eight enrolled students; zero registers due. Draft persisted through the initial failed save and succeeded after the adapter fix.
- **Browser:** Codex CUA in-app browser. Desktop 1440 × 1100 and mobile 390 × 844. Mobile document width and scroll width both measured 390px. Mobile menu opened and navigated to the dashboard.
- **Errors found and fixed:** `structuredClone` cannot clone Vue reactive proxies; replaced with explicit row copies. Education's native student-group helper required broad upstream roles; replaced that check in the supported attendance mixin with Daymark class authorization and effective enrollment checks. Native duplicate validation now distinguishes daily and period registers.
- **Console:** the original clone error remains in the tab's historical log; no later errors were observed after the fix. Automated regression evidence is recorded separately when executed.
- **Evidence:** [desktop register](evidence/attendance-desktop.jpg), [mobile register](evidence/attendance-mobile.jpg), [dashboard](evidence/dashboard-desktop.jpg).
- **Limits:** this manual workflow is evidence for the first school-day slice only. It does not establish completion of finance, learning, HR, stock, transport, load, restoration or isolation requirements.

## Concept comparison

- Left rail and 80px context bar preserve the concept's main geometry; active attendance uses the sage highlight.
- Warm background, white register, navy headings, teal actions, and terracotta absence state preserve the selected palette.
- Eight named rows and segmented Present/Late/Absent controls preserve the reference's task structure. Admission IDs are added to disambiguate students.
- Roll numbers moved before names to keep student details aligned; semantic labelled groups support keyboard and screen-reader use.
- Dynamic saved state replaces the concept's draft strip after server confirmation. Correction replaces Save on an already posted register.
- Heading and subtitle match the reference. Missing modules are not presented as working navigation; their links will be added with their workflows.
- Initial desktop typography was too small relative to the concept. Increased operational labels, student names and choice controls and tightened row height; refreshed visual evidence is required after subsequent UI changes.
- Mobile uses stacked rows with the same controls; screenshot-only viewport resizing required a reload in the browser to settle correctly.
