# Explicit company and account setup — executed journey

- **Environment:** new synthetic `daymark-provision.localhost`, local Chrome, 2026-12-01. The school was created by the resumable provisioning workflow and its owner accepted the initial invitation. This is the normal account-setup workflow exercised on synthetic data; the demo accounting shortcut was not called.
- **Actions:** owner prepared one PKR/Pakistan legal company and reviewed its fiscal period; created a campus cost center; selected receivable, fee-income, cash and dedicated student-deposit accounts; approved mappings; reloaded and approved a second revision; activated Fees in School service.
- **Financial result:** posted one 5,000 tuition invoice, collected 3,000 and reloaded the Fees page. One invoice remained with 2,000 due. No payment provider or external message was involved. These postings occurred after the earlier provisioning drill's zero-invoice snapshot.
- **Browser result:** one complete Chrome test passed in 8.1 seconds. [Test output](evidence/finance-setup-browser.log), [observed Fees screen](evidence/finance-setup-browser.png).
- **Native result:** four finance-setup tests passed in 19.002 seconds, covering mapping retries, real balanced invoice/receipt posting without stock movement, invalid account type, stale revision, locked posted cost-center mapping, foreign legal company, shared cost-center denial and role denial. [Evidence](evidence/finance-setup-native.log).
- **Accounting guard:** seven accounting tests passed in 12.241 seconds, including revoked requester denial and a second campus's deposit account blocked from generic journals in a shared company. [Evidence](evidence/accounting-controls-native.log).
- **Limits:** no hosted deployment, tax-policy certification, bank-provider connection or production data migration. The dedicated browser case requires a freshly provisioned school without finance mappings; the reusable nine-test school suite remains separate.

```sh
DAYMARK_PROVISION_FIXTURE=/private/provision-browser.json pnpm exec playwright test -c tests/e2e/finance_setup.config.ts
```

The private fixture supplies `site`, `campus`, `user` and `password`; the test refuses any site other than the named synthetic provisioning target. Keep it outside the repository.
