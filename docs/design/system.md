# Daymark interface specification

The generated attendance concept is the active visual reference. Its native size is recorded from the saved PNG. This is an implementation reference, not a screenshot of a working application.

- Background: warm pale neutral, approximately `#f6f7f4`; sidebar and table surfaces white.
- Text: navy `#172f3a`; secondary slate `#63777a`; primary teal `#167668`; selected sage `#e8f1ed`; absent state pale terracotta.
- Typography: Inter or a metrically close system sans; explicit control typography; strong heading weight and legible table rows.
- Layout: left navigation rail, top campus/session context, main heading, filters, draft status, eight-row attendance register, summary and save action.
- Components: outlined navigation icons; initials avatars; compact segmented attendance choices; bordered selects; restrained 8px radii; thin rules; no nested dashboard cards.
- Navigation: Overview, Students, Attendance, Learning, Fees & accounts, School operations, People, Reports; Settings at the foot of the sidebar.
- Attendance copy: “Take today’s attendance”; “A clear start to every school day.”; “Draft register”; “Changes are counted only after you save.”; “Reset draft”; “Save register”.
- Confirmed success copy comes from the supplied requirement: “Grade 7 A saved · 7 present, 1 absent.”
- Default rows start Present; absence exposes an Excused/Unexcused choice. A submitted response, not the initial draft, updates dashboard totals.
- Responsive extension: at narrow widths, navigation becomes a drawer, context controls wrap, and register rows become accessible stacked rows with the same visual controls. No horizontal page overflow.
- Motion: short GSAP navigation/status transitions; reduced-motion preference disables displacement. Save status and controls never wait for animation.

Scope variations required by the application—login, onboarding, errors, student forms, payment forms, and module workflows—reuse this component system. Dynamic user names, dates, roster values, and selected campus replace the synthetic concept values with server data.

