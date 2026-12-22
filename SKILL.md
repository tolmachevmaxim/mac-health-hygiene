---
name: mac-health-hygiene
description: Audit a slow or cluttered Mac, reuse existing telemetry, inventory startup and disk waste, plan safe cleanup, and decide which background jobs belong on Linux. Use for Mac performance decay, storage pressure, Downloads triage, stale developer worktrees, login items, or migration to a new Mac. Do not use it to delete data or disable security controls without a separate approved action.
---

# Mac health hygiene

> **Use at your own risk.** Start read-only. Before any modification or deletion, complete the mandatory target, dependency, backup, checksum and recovery checks in [cleanup safety](references/cleanup-safety.md) and get explicit user approval for the exact change. Never disable SIP.

## Start with the real symptom

Separate these problems because they need different evidence:

- active resource pressure: CPU, memory pressure, swap, disk I/O and thermal state;
- persistent background work: login items, launchd, services, containers and schedulers;
- storage pressure: large active data, regenerable artifacts, abandoned apps and duplicate project copies;
- architecture placement: work that should run on the Mac, a home Linux host or a VPS.

Run `scripts/audit_mac.py` first. Keep output private. Avoid concurrent heavy scans. Obtain consent for disk I/O and writing a new private report before scanning.

## Evidence rules

- Mark each claim as current snapshot, historical measurement, heuristic candidate or unverified.
- Memory "used" is not the target. Prefer memory pressure, swap rate, sustained episodes and user-visible slowdown.
- A process name aggregated across multiple PIDs does not prove a leak. Track one PID or one app session over time.
- A file's modification time does not prove it is unused. Combine usage metadata, running state, login registration and user confirmation.
- Do not blame Apple security or Spotlight from a transient spike. Require repeated samples and correlate them with file churn, installs, indexing state or a specific path.
- Do not recommend scheduled reboots from the single worst sample in an uptime bucket. Use episode frequency, duration and workload context.

## Existing monitoring first

Check existing local telemetry and launchd exit codes before adding monitoring. Separate remote host metrics from local samples.

## Deep storage audit

For storage pressure, read [deep-cleanup.md](references/deep-cleanup.md) after the initial audit. Get consent for the I/O load.

- Deep cleanup requires at least three full APFS scans with `scripts/scan_data_volume.py`. Rescan after each approved wave. See Section 1 for early stops and free-space checks.
- Check `lsof +D <dir>` before flagging or deleting any database directory. SQLite WAL can leave the main file's mtime stale.
- For parallel script tests, forensic audits, GUI checks or archive discovery, follow Section 7. Default delegates to read-only or dry-run work. Serialize heavy ExFAT I/O.
- Inspect hidden `~/.*`, stale `~/Library/Application Support` and duplicate messenger databases.
- Consider pruning only clean, inactive Git worktrees. Check abandoned Git `tmp_pack_*` files and LaunchAgent dependencies before removing `node_modules` or `.venv`.
- Check hidden Codex/T3 Git checkpoints, D3DMetal shader caches, one-off backups and redundant NVM versions.
- For protected `iOSSimulatorRuntime` assets, use temporary Xcode and targeted `simctl` removal with SIP enabled.
- Preserve original transcripts and verify text, indexes and byte offsets before considering any screenshot trimming.
- For cold storage, default to reversible cloud offload over deletion: explicitly ask the user which inactive files and archives to upload to Google Drive (or another approved cloud drive), verify encrypted backups and checksums, and test recovery. Follow the ExFAT and VM safeguards.
- Look for large inactive audio and video recordings (voice memos, calls, raw media). Ask whether the user wants to keep only text, offer local transcription or OpenAI API transcription, verify the saved transcript and only then ask approval to delete the media original.
- For Zero-Inbox Downloads, follow [Section 8](references/deep-cleanup.md#8-zero-inbox-downloads). Leave the last 10 days untouched, isolate secrets first and verify remote copies before cleanup.

## Safe decision flow

1. Establish whether the constraint is RAM/swap, CPU/thermal, storage, disk I/O, network or a broken service.
2. Rank contributors by sustained impact, not presence. An installed or sleeping process is not automatically harmful.
3. Produce an action ledger with evidence, expected gain, risk, rollback and verification.
4. Keep collection read-only. Ask for separate authorization before unload, uninstall, prune, delete, move or remote deployment.
5. Apply approved actions in small reversible batches and re-run the same measurement after each batch.

Read [references/cleanup-safety.md](references/cleanup-safety.md) before any cleanup plan. Read [references/offload-placement.md](references/offload-placement.md) when deciding where a background job should run.

## New Mac migration

Default to a clean setup with selective data migration for a machine that has accumulated years of agents, package managers and background services. Keep the old Mac intact for a validation window. Restore documents and deliberate configuration, then reinstall active apps and services from an inventory. Use full Migration Assistant only when continuity cost clearly exceeds the risk of importing old services and settings.

Do not claim success until the target Mac has passed workload tests and the old Mac or backup remains recoverable.
