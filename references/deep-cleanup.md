# Deep Cleanup & Cold Offload Module (for `mac-health-hygiene`)

> Audit read-only. Follow [cleanup safety](cleanup-safety.md) and obtain separate approval for changes. Verify local helpers and their options before use. Sizes are examples only.

## 1. Run at least three full APFS scans

A single top-N report favors 10–60+ GB VMs, Simulator runtimes, caches and Git checkpoint packs. They can hide 0.3–5 GB directories. Run the single-pass scanner below afresh for each layer. Use the size ranges as priorities, not filters.

1. **Macro (5–60+ GB).** Inspect VMs, Simulator runtimes, huge caches, abandoned worktrees, cold downloads and media, and large session stores.
2. **Structural (1–10 GB).** Inspect hidden Git refs (`refs/codex/*`, `refs/t3/*`), base64 in AI sessions, inactive `.venv` and `node_modules`, unused apps in `/Applications`, container `buildkit` caches and old backup or archive ZIPs.
3. **Long tail and verification (0.3–3 GB).** Check updater caches, D3DMetal shaders (`d3dm`), duplicate nvm and pyenv versions, old clean repository clones and Playwright browser caches. Verify dependencies and local-only commits.

After each pass, record skipped paths and total actionable bytes without counting nested paths twice. Rescan after every approved cleanup wave, even after pass three. Without approval, leave files intact and continue read-only. Stop before three passes only on user request or when a pass finds less than the chosen 1–2 GB threshold (default 1 GB). Report the reason. Compare final `df -h /System/Volumes/Data` and `diskutil apfs list` with the baseline. Report measured free-space changes separately from estimates.

### Measurement per pass

- Never trust macOS Storage UI categories blindly:
  - **System Data** is a remainder (`Used − categorized buckets`) and fluctuates while Spotlight is still indexing.
  - **Applications** can double-count `.app` bundles by 2x+ in Spotlight.
  - Always measure real allocated blocks (`st_blocks * 512`), deduplicate hardlinks by `(st_dev, st_ino)`, stay on one filesystem (`st_dev == root_dev`), and scan `/System/Volumes/Data` directly to avoid APFS firmlink double-counting.
- Run `report_dir=$(mktemp -d) && nice -n 15 python3 scripts/scan_data_volume.py "$report_dir/disk_scan.json"` (writes only the new report). Keep the report private and inspect skipped paths. APFS clones and snapshots can reduce reclaimable space. Compare against `df -h /System/Volumes/Data` and `diskutil apfs list` (note `/System/Volumes/VM` swap volume separately).
- Sparse files (`Docker.raw`, `com.apple.container/.../rootfs.ext4`) often report 50–500 GB logical size while occupying <2 GB allocated blocks — always check `st_blocks * 512` before recommending removal.
- Treat unreadable system assets and search indexes as gaps in coverage. Never guess their size.

## 2. Deep Hidden Locations (Beyond `~/Library/Caches`)

**SQLite WAL preflight.** Even a `FileProvider/.../database/db` with an mtime over 1,000 days old can be live. SQLite appends changes to `db-wal` and maintains its shared index in `db-shm`. Run `lsof +D <dir>` before flagging any database directory as orphaned and again before approved deletion. Preserve the directory if handles are open or visibility is incomplete. An empty result is only a snapshot. Verify ownership, scheduled readers and recovery separately.

Audit these high-yield layers explicitly, verifying `lsof` / active processes / `LaunchAgents` before any deletion:

1. **Orphaned Developer & System Assets (`/System/Library`, `/Library`):**
   - `/System/Library/AssetsV2/com_apple_MobileAsset_iOSSimulatorRuntime` (often 7–15 GB left behind after uninstalling Xcode; SIP `restricted`).
   - `/Library/Developer/CoreSimulator` (dyld caches, 2–5 GB).
   - `/Library/Application Support/Adobe`, `/Library/Application Support/Logi/LogiOptionsPlus/cache`.
   - `/Library/Frameworks/Python.framework/Versions/*` — **CRITICAL PREFLIGHT:** grep `~/Library/LaunchAgents/*.plist` and inspect `venv/bin/python` symlinks across active projects before touching any Python framework!

2. **Hidden Dot-Folders (`~/.*`) — invisible in Finder/Storage:**
   - `~/.codex/sessions` (often 5–15 GB from embedded base64 screenshots in `.jsonl`/`.zst` rollouts; see Section 4).
   - `~/.claude/projects/**/*.jsonl` can hold gigabytes of screenshots. See Section 4 for Claude-specific trimming.
   - `~/.t3/worktrees` and `~/Projects/.worktrees` — inspect each worktree with `git status --porcelain --ignored --untracked-files=all`; remove **only `dirty == 0`** worktrees via `git -C <parent_repo> worktree remove <wt>` (first verify registration, branch, remotes, detached commits, ignored files and inactivity; never touch dirty worktrees or paths referenced in `~/Library/LaunchAgents`).
   - `~/.lmstudio/extensions` (can hold 3–4 GB even with 0 models installed).
   - Check retired development tools, security audit archives and browser profile backups for active dependencies and unique data.

3. **Stale App Data in `~/Library/Application Support` & `Group Containers`:**
   - Compare older app versions, updater caches and duplicate messenger stores. Verify the active profile, open files, sync state and local-only messages before proposing changes.
   - `~/Library/pnpm` (global store; APFS hardlinks may reduce net `df` gain).
   - `~/Library/Application Support/Google/GoogleUpdater/crx_cache`.
   - `~/Library/Application Support/com.apple.container/containers/buildkit` (verify active containers so active images in `content/` and `snapshots/` remain intact).

4. **Repository & Dev Bloat (`.git`, `node_modules`, `.venv`, Automation Dumps):**
   - Check large `.git/objects/` for abandoned `tmp_pack_*` and `tmp_objdir-bulk-fsync-*` files (`lsof` + verify `HEAD` unchanged + `git count-objects -v`). Exclude ongoing fetch, repack and maintenance jobs. If uncertain, leave files intact.
   - Audit `node_modules` and `venv`/`.venv` >= 150 MB: cross-check every parent directory against `~/Library/LaunchAgents/*.plist` and active project status. Keep all active/LaunchAgent repos; offer inactive/closed projects for cleanup (source code + lockfiles remain intact).
   - Inspect project docstores and backup folders for one-off JSON snapshots (`*.before-*`). Verify the current store, retention needs and a recoverable copy before retiring any snapshot.
   - Compare same-major patch releases in `~/.nvm/versions/node/`. Check `~/Library/LaunchAgents/*.plist`, `~/.nvm/alias`, project `.nvmrc` pins, running processes and version-specific global tools before proposing removal. Keep referenced versions.
   - Audit automation folders for unrotated JSON/SQLite dumps (e.g., `**/export-*.json`, `**/*.backup`).

5. **Applications Audit (`/Applications`, `~/Applications`):**
   - Rank top 30 `.app` bundles by actual allocated size alongside `mdls -raw -name kMDItemLastUsedDate`.
   - Inspect `Info.plist` / `WrappedBundle` for ambiguous apps (e.g., `Defenders.app` = game vs security tool) before recommending removal.
   - Flag large rarely-used suites (e.g., unused Office apps like Outlook, duplicate PDF readers, old games/SDKs like `/opt/homebrew/share/flutter`).

6. **CrossOver and D3DMetal shaders**
   - Inspect user-owned `/private/var/folders/*/*/C/d3dm/` for per-game caches older than 90 days. A single game can exceed 2 GB. Check the newest files, game usage and open handles. Quit the game and CrossOver before approved cleanup. Expect shader recompilation. Leave unrelated system caches alone.

### Hidden Git checkpoints

Codex App and T3 Code can pin deleted media indefinitely in `.git/objects/pack/` even when branch and remote history contains no large blobs. Run these read-only checks inside the repository.

```sh
git count-objects -vH
git for-each-ref --sort=-committerdate --format='%(committerdate:iso8601) %(objectname) %(refname)' refs/codex/ refs/t3/
git rev-list --objects --branches --remotes
git rev-list --objects --glob='refs/codex/turn-diffs/checkpoints/*' --glob='refs/codex/snapshots/*' --glob='refs/t3/checkpoints/*' --glob='refs/t3/orchestration-v2/checkpoints/*' --not --branches --remotes
```

1. Run `git verify-pack -v <pack.idx>` for each index under `git rev-parse --git-path objects/pack`. Rank blob rows by packed bytes (column 4). Compare object IDs with both lists above. The second list shows checkpoint objects outside branches and remotes. Confirm each suspect ID with `git rev-list --objects <full-ref>`. Check tags, stash, other refs, worktrees and reflogs before calling it checkpoint-only. Packed bytes are an estimate.
2. Keep checkpoints from the last 14 days for thread reverts. Keep active or undated checkpoints regardless of age. Review older refs individually and require explicit approval for any confirmed media-pinning exception. Never delete a namespace wholesale.
3. Before approved removal, stop writers across all worktrees, verify a recoverable backup and record `git rev-parse HEAD`, the current branch and `git for-each-ref --format='%(refname) %(objectname)' refs/heads/ refs/remotes/`. Use `git update-ref -d <full-ref> <recorded-oid>` per approved checkpoint. Stop on mismatch.
4. Immediate cleanup can discard unrelated recovery history and unreachable objects. Only with approval for that repository-wide loss and exclusive access, run `git reflog expire --expire-unreachable=now --all && git gc --prune=now`. Otherwise defer to normal maintenance. Compare HEAD, branch and remote records exactly, verify preserved checkpoints and repeat the size checks.

## 3. Removing SIP-Protected `iOSSimulatorRuntime` Without Disabling SIP

Keep SIP enabled. Identify the orphaned runtime and check dependent devices first.

1. Record `xcode-select -p`. If needed, obtain approval for temporary Xcode installation and have the user handle license acceptance and first launch.
2. Run `DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcrun simctl runtime list`. Check `runtime help` for the installed version.
3. With explicit approval, use the same environment and `xcrun simctl runtime delete <approved-runtime-id>` for that runtime alone. Stop if it is absent or ambiguous.
4. Repeat the list, verify free space and confirm the developer path is unchanged. Remove only a separately approved temporary installation. Preserve shared CoreSimulator data.

## 4. Trimming embedded screenshots

### Codex sessions (`~/.codex/sessions`)

Inspect a closed copy for embedded images and offset indexes. If an index references decompressed byte positions, preserve every offset with same-length padded placeholders. Check the installed format first. Skip live, recent or unknown formats.

### Claude Code transcripts

Check the session index for timestamps and paths. Invalid base64 can break resumed requests. Where supported, convert whole image blocks to text placeholders on a disposable copy.

For either format, get explicit approval, archive untouched originals, verify SHA-256 and test restoration first. Dry-run on copies, validate JSONL, text, offsets, timestamps and session resume. Require separate approval before atomic replacement. Keep originals for image recovery. No transcript editor is bundled.

## 5. Encrypted cold storage

Prefer reversible offload over permanent deletion. Before proposing removal of inactive files, old project dumps or archives, explicitly ask the user what should be uploaded to Google Drive (or another approved cloud drive) so they can always recover it later — and mention that recurring offload can be automated once approved.

1. Verify the mounted destination, available space and ownership. Stage inactive data on an external drive. Write a private manifest with SHA-256 hashes and restore instructions.
2. Compress and encrypt before upload. Keep keys separately and test decryption. Use resumable transfers to an approved private destination.
3. Verify remote access, size and checksum. Download and restore into a separate directory and compare against the manifest. Keep both originals until recovery is proven and deletion is explicitly approved. Recheck that the source is unchanged.

## 6. External ExFAT SSD & Parallels VM Guardrails

- Check `diskutil info /Volumes/<SSD>` and verify the physical device and filesystem.
- **ExFAT gotchas on macOS:**
  - `com.apple.fskit.exfat` can deadlock Finder/Trash in kernel `U`-state on bulk deletes (especially with multiple FinderSync extensions). Avoid bulk deletes. Verify the mount and backup before any approved removal.
  - Serialize heavy I/O across all agents per external ExFAT SSD. Reserve the drive exclusively for a VM smoke test or a large copy. Pause other bulk writes, including compression and `fsync`, until it finishes to prevent `com.apple.fskit.exfat` stalls.
  - After interruption, stop writes and verify volume health before considering an approved repair.
- **Moving Parallels `.pvm` to external SSD safely:**
  1. Confirm the VM is fully shut down and Parallels is closed and `lsof +D <pvm>` is empty.
  2. Stream-copy all files while computing source SHA-256, `os.sync()`, then full readback SHA-256 verify on destination.
  3. Rename local original to `.OLD` (do **NOT** delete yet).
  4. Boot the SSD copy on an **idle** SSD, verify desktop load & clean **Shut Down** (never Suspend/Pause), confirm `lsof` = 0 handles.
  5. Only after verified clean boot + shutdown, obtain approval to delete `.OLD` and check `df -h`.

## 7. Delegate independent work across models

When delegation is available and authorized, match each bounded task to a capable model. Run independent checks in parallel while the lead handles approved copies or cleanup on disjoint paths. Observe Section 6 across all threads.

Every brief must specify allowed paths, permitted actions, evidence to return and an explicit protection list covering active projects, other threads’ staging directories and live databases. Default to read-only or dry-run work. The lead verifies findings against current state and obtains explicit user approval before any destructive `--apply` or deletion. Only the lead executes those changes.

- **Script engineering.** Assign a strong coding and reasoning agent to build and unit-test helpers on private copies in a private temporary directory, then run `--dry-run`. For JSONL/zstd base64 trimming, verify preserved text, SQLite byte offsets and lossless restoration from originals. For resumable `age` + `zstd` uploaders, simulate interruption and checksum mismatch against a local mock. Return test results and the proposed write set.
- **Forensics.** Trace recurring multi-GB dumps to scheduled jobs and scripts read-only. Identify active readers and retention dependencies before proposing rotation or removal.
- **Computer use.** Give a GUI-capable agent only the approved steps to smoke-test a relocated Parallels VM (Section 6) or temporarily install Xcode via the Mac App Store for `simctl` inspection (Section 3). Return boot and shutdown evidence or runtime IDs. Never delete `.OLD`, touch unrelated drives or accept licenses.
- **App and archive discovery.** Before requesting uninstall approval, inventory local projects and hidden container snapshots read-only. Check the destination cloud folder, ownership, access and archive coverage. Report missing or unverified copies.

## 8. Zero-Inbox Downloads

Review `~/Downloads` weekly or every two weeks. Only consider items older than 10 days by mtime (adjustable, e.g. 7–14 days). Leave recent files and folders untouched. Skip partial downloads (`.crdownload`, `.part`), items open in `lsof` and active project folders. Never move a parent containing skipped items.

Start read-only. Before any move or deletion, complete a private local ledger outside Downloads with `source, size, mtime, SHA-256, destination, action, confidence, status`. Record skips and reasons without reading skipped content. Hash eligible files individually. Get approval for the proposed actions and recheck eligibility and hashes before acting.

0. **Isolate secrets first.** Screen locally for passwords, recovery codes, VPN `.conf` or `.ovpn` files containing `PrivateKey`, OAuth `client_secret_*.json`, VPN QR images and private key backups. Route suspects to a local, unsynced `0700` review folder for import into Apple Passwords, Google Password Manager or an encrypted vault. Keep secret values out of logs. Never upload plaintext secrets to cloud drives.
1. **Inspect content.** Read PDF/DOCX text, list archive members (generic ZIPs may contain medical DICOM scans) and preview image thumbnails locally. Inspect nested app folders recursively. Never bulk-delete `Telegram Desktop` (chat exports, passports, insurance or vehicle records) or `FireShot` (contracts and bills). Hold uninspectable items locally until cleared.
2. **Route by owner and purpose.** Choose permanent homes for identity, family health, property, finance, client, employer, learning, media and local project files. Avoid dated dumps in each destination. Reserve one dated cloud inbox for genuinely ambiguous, cloud-safe items and review within seven days.
3. **Deduplicate locally and remotely.** Compare local SHA-256 hashes. Before uploading, compare remote size and `md5Checksum` or equivalent against the same local algorithm. Skip verified matches. For a name collision with different content, append a date suffix and ensure the new name is free. Name or size alone never proves equality.
4. **Verify transfers.** Use 3–4 concurrent resumable uploads and checkpoint progress in the ledger. Verify each remote checksum after upload. Before removing an approved local original, verify the remote copy, test-restore complex archives and confirm the source is unchanged. Keep originals on any failure.
5. **Trash confirmed junk only.** Show the exact list and obtain explicit approval. Move approved items to macOS Trash for 14–30 days. Never use `rm -rf` or automatically empty Trash.

## 9. Audio and video recordings to text only

Large or forgotten audio and video recordings (`.m4a`, `.wav`, `.mp3`, `.aac`, `.ogg`, `.flac`, `.mp4`, `.mov`, `.mkv`, voice memos, call recordings, raw screen captures) can silently consume tens of gigabytes.

1. **Audit read-only.** List large or inactive media files with size, duration (if available) and mtime. Skip files open in `lsof`, active media projects and recent recordings.
2. **Ask the user first.** Present the candidate list and explicitly ask which recordings must keep their original media, which can be offloaded to Google Drive (or another approved cloud drive), and which only need a text transcript.
3. **Choose transcription mode.** Offer **local transcription** (e.g. local Whisper / `mlx-whisper` — keeps private audio on-device) or **cloud transcription** (e.g. OpenAI audio transcription API — faster on weaker hardware). Obtain explicit consent before uploading any recording to an external API.
4. **Verify before deleting.** Save the transcript with source filename, date, duration and checksum. Confirm the output text is non-empty, complete and readable.
5. **Remove originals safely.** Only after separate user approval (and after archiving the original if requested), move approved media originals to macOS Trash and re-check `df`. Never bulk-delete recordings blindly.
