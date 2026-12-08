# Encrypted Daymark data snapshot

`daymark-local-2026-12-08.tar.gz.fernet` contains a complete native backup of the local `daymark.localhost` site. The adjacent manifest records its checksum, capture time, table/sequence count and uploaded-file counts. Only this application site is included; the disposable QA site and unrelated workspace files are excluded.

The encrypted archive includes the SQL dump, public/private file archives, site configuration, installed-app list and pinned upstream versions. Site configuration includes secrets needed to decrypt stored Frappe fields, so it is present **only inside encryption**. Source code is stored normally in the repository; upstream Frappe/ERPNext apps must be installed using `infra/versions.json`.

## Keep the key separately

On the original Mac the key is outside the repository, relative to the original workspace:

`work/github-backup-2026-12-08/daymark-2026-12-08.key`

Copy this key to a separate secure backup/password manager. Losing it prevents recovery of this snapshot. Never commit it, the decrypted archive, site configuration, login credentials or SQL files. `.gitignore` excludes these common filenames.

## Recover into a separate site

1. Clone the repository and prepare the pinned Frappe environment and apps using [local development](../docs/operations/local-development.md). Stop before using any existing live database as a restore target.
2. Obtain the snapshot key through your private storage. The helper requires Python's `cryptography` package, already installed in the pinned Frappe environment.
3. From the cloned repository, create a private folder **outside the repository** and decrypt. Replace the example absolute paths with your own paths; do not paste the key itself into a command:

   ```sh
   mkdir -m 700 /absolute/private/daymark-restore
   /absolute/frappe-bench/env/bin/python scripts/decrypt_snapshot.py \
     backups/daymark-local-2026-12-08.tar.gz.fernet \
     --key-file /absolute/private/daymark-2026-12-08.key \
     --manifest backups/daymark-local-2026-12-08.manifest.json \
     --output /absolute/private/daymark-restore/snapshot.tar.gz
   tar -xzf /absolute/private/daymark-restore/snapshot.tar.gz \
     -C /absolute/private/daymark-restore
   ```

4. Check the extracted files against `snapshot.json`. Create a **new** Frappe site on your recovery bench, with its own database credentials, and restore the native backup from the bench directory:

   ```sh
   bench new-site daymark-recovery.localhost
   bench --site daymark-recovery.localhost restore /absolute/private/daymark-restore/NAME-database.sql.gz \
     --with-public-files /absolute/private/daymark-restore/NAME-files.tgz \
     --with-private-files /absolute/private/daymark-restore/NAME-private-files.tgz
   ```

   Replace each `NAME` with the extracted filename prefix. Do not use `--force` to bypass version checks. Do not install the custom app into an existing unrelated site as part of this procedure.

5. Merge the original site configuration deliberately: preserve the recovery site's database name/password/host, and restore the original Frappe `encryption_key` from the decrypted `*-site_config_backup.json`. Keep this file private. Review original local/demo settings and any external service settings before starting workers; keep outgoing email and integrations muted during recovery testing. Do not copy the old database credentials over the new ones.
6. Run `bench --site daymark-recovery.localhost migrate` with all pinned apps available, build the frontend, and start the recovered site. Use existing private credentials or reset the administrator password locally. Verify login, students/classes, admission statuses, a saved attendance register, and private document access before declaring recovery successful.

## Verification performed

- SQL gzip read successfully, and every source table/sequence definition was found.
- Every public/private uploaded file matched its source SHA-256 checksum.
- Encryption decrypted back to the exact original archive; a modified payload was rejected.
- The repository decryption helper was tested against the snapshot.
- A full restore into a new database has **not** been performed. This snapshot does not establish production readiness or completion of all module QA.

Later edits to the running application database are not part of this snapshot. Take another encrypted backup when a new data checkpoint is needed; GitHub is not the live database or an automatic backup schedule.
