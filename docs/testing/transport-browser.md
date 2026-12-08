# Fleet and transport browser evidence

- Date/environment: 2026-12-01, isolated `daymark.localhost`, Vite 5177 → Frappe 8017; all identities and transactions are synthetic.
- Transport manager `transport@daymark.test` created LHR-DEMO-01, Toyota school van, 12 passenger seats, insurance 2026-12-01–2027-11-30, registration/permit through 2027-11-30.
- Driver Faisal Ahmed, approved native employee/contract, assigned December 1–31. Driver history persisted after reload.
- Native `HR-VLOG-2026-00001`: 1,000 → 1,100 km, 10 litres × PKR 250 plus PKR 1,000 service = PKR 3,500 recorded cost and PKR 35/km. These are recorded bills; no expense or bank payment was asserted. [Vehicle screenshot](evidence/fleet-desktop.jpg).
- Manager created NORTH-01 / North campus school run / Park gate at 07:15 and dated service December 1–31.
- Manager proposed student PKR 1,200 and employee PKR 500 monthly fares from December 1; explicit Calendar Days proration, December billable, due day 10. Manager had no approval controls.
- Separate owner sign-in approved both with reasons and selected `Service - CDA` for student transport income. Owner assigned Bilal Raza and employee Sana Ahmed to the stop for December.
- Preview showed 31/31 days, PKR 1,200 student charge. Owner posted native `ACC-SINV-2026-00005`; posted version 1 survived reload. Staff December deduction remains an input for the still-open month. Native test fixtures separately verify actual staff transport deductions in October/November slips.
- [Posted transport screenshot](evidence/transport-billed-desktop.jpg). [390px screenshot](evidence/transport-mobile.jpg): viewport and document widths both 390; tables scroll within cards. Temporary viewport reset.
- Seven integration tests passed in 19.583 s: effective student/staff fares, native history, duplicate/capacity/foreign checks, off-road service denial, calendar and service-day proration, versioned cancellation, odometer correction, atomic failure, vehicle replacement and expiry guard.
- Not yet exercised in this browser journey: failed network response/retry, full keyboard traversal, accessibility audit, user study and every acceptance companion. No external messages, real payments or production changes.
