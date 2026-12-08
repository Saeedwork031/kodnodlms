# Official result browser verification

- **Environment:** 2026-12-01, synthetic `daymark.localhost`, Vue/Vite preview and real Frappe/Education/Learning backend. No messages were sent externally.
- **Owner prerequisites:** create Mathematics and Room 7; approve grading policy A ≥80, B ≥60, F ≥0, effective 2026 calendar year, absent students explicitly Zero. Schedule “Mathematics · December checkpoint” for December 1, Grade 7 A, Ms. Sana, 14:00–15:00, written work /80 and reasoning /20. Exam reference `u6hd7cmh4e`.
- **Approved mapping:** as owner, map published homework “One half, two quarters — explain why” to reasoning. As teacher, import latest score. Ayesha’s saved 9/10 becomes 18/20; seven students remain unmarked.
- **Exam attendance:** use the exam-specific link, submit eight Present. This is a separate register; daily attendance remains 7/1.
- **Teacher preparation:** enter written work 60 for all eight; keep Ayesha’s mapped 18, enter manual reasoning 12 for the other seven. Add Ayesha’s teacher comment. Save and request independent review.
- **Privacy before release:** sign in as Ayesha. Portal explicitly says no released results. The draft 78/100 is absent.
- **Independent release:** sign in as owner, review the teacher’s marks, approve and release. UI shows Released, version 1.
- **Persistence:** sign in again as student, reload. Portal shows Mathematics, B, 78.00/100.00, written work 60/80 and reasoning 18.00/20 with the teacher comment. Fee balance remains 2,000 with 5,000 charged and 3,000 received.
- **Evidence:** [Released mark sheet](evidence/exam-released-desktop.jpg), [student report after reload](evidence/student-released-result-desktop.jpg).
- **Fix found:** formatter without semicolons broke an existing multi-statement Vue event expression. Enabled semicolons, reformatted, rebuilt and reran frontend tests before completing this flow.
- **Limits:** manual browser verification; quiz browser flow, automated full journey, result correction in browser, mobile results and weighted promotion remain to be verified. The separate native tests cover correction history and changed-source rejection.
