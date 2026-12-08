# Architecture decision

The user's confirmed choice is one custom Frappe application with a Vue 3 and strict TypeScript frontend in the same repository. The existing `wawcd-be` repository supplies a feature/module organization reference only. It remains unmodified.

Daymark APIs delegate to focused services and upstream document operations. The initial custom DocTypes are registered in a single Daymark School module; use-case code is grouped by domain. This avoids creating dozens of empty Frappe modules while preserving the feature boundaries in the supplied specification.

Each independent customer has a separate site/database. Campus membership is checked server-side; teacher class assignments narrow their access. Cost centers remain accounting dimensions rather than permission mechanisms.

The requested Frappe server cannot run in the Sites plugin's Cloudflare Worker runtime. Development therefore uses a local Frappe environment; no replacement backend or hosted production deployment is introduced.

## Version selection

On December 1, 2026, official release manifests declared compatible Frappe 16 dependencies for these candidate pins:

| App | Tag | Commit |
| --- | --- | --- |
| Frappe | v16.61.0 | 8b19f8c8e334b48e14ecee7231a1a98774c2ebd5 |
| ERPNext | v16.61.0 | d770a3a62e21113b61c0c9fb932ad5ee236b74ef |
| Education | v16.1.0 | 93bc7075753369457919720690f80c6d2207b5f2 |
| HRMS | v16.60.1 | c1a2f8a0b0ef946ff11fd5c4c33bb81129574999 |
| Learning | v16.5.0 | b2aa43580f583d5c07cec286f2ed02af473febea |
| Payments | v16.0.2 | b51f7a9887e1182d114598f0b8ab3ff06150ca0e |

Manifest compatibility is not runtime verification. Installation and test evidence will be recorded separately. Python 3.14 is required by the selected Frappe/ERPNext manifests. Node 24 is available locally. Education and Learning development branches target Frappe 17 and are deliberately not selected.

Official sources: [Frappe](https://github.com/frappe/frappe/releases/tag/v16.61.0), [ERPNext](https://github.com/frappe/erpnext/releases/tag/v16.61.0), [Education](https://github.com/frappe/education/releases/tag/v16.1.0), [HRMS](https://github.com/frappe/hrms/releases/tag/v16.60.1), [Learning](https://github.com/frappe/lms/releases/tag/v16.5.0), [Payments](https://github.com/frappe/payments/releases/tag/v16.0.2).

