# mac-health-hygiene

> [!CAUTION]
> **Use at your own risk.** Running scripts or cleaning up macOS caches, build artifacts, Git refs, virtual machines or application data can cause irreversible data loss or break apps and services.
>
> Provided **"AS IS"**, without warranty of any kind. The author accepts no liability for data loss, broken environments or system issues. Inspect every command, verify backups and checksums, and test recovery before deleting anything. Never disable SIP. Require explicit confirmation before any destructive action.
>
> ⚠️ Используйте на свой страх и риск: любые операции очистки, переноса данных и удаления файлов могут привести к потере данных или сбою программ. Всегда проверяйте команды и делайте бэкапы до удаления.

An [Agent Skill](https://agentskills.io) for diagnosing a slow Mac, finding disk usage and planning safe cleanup. The two Python scripts collect evidence. Neither performs cleanup.

[Zero-Inbox Downloads](references/deep-cleanup.md#8-zero-inbox-downloads) covers weekly triage with a 10-day cooling-off window and verified uploads.

## Quick start

On macOS with Git and Python 3.9 or newer, review the scripts and run the initial snapshot locally. No third-party Python packages or administrator privileges are required.

```sh
git clone https://github.com/tolmachevmaxim/mac-health-hygiene.git
cd mac-health-hygiene
python3 scripts/audit_mac.py
```

The JSON includes CPU and memory rankings, swap, thermal state, free space and launchd entries. A snapshot cannot establish a trend. Check failed commands and compare with historical measurements.

For an optional disk inventory, start with one directory. The scanner creates a new private report and refuses to overwrite files.

```sh
report_dir=$(mktemp -d) &&
  python3 scripts/scan_data_volume.py --root "$HOME/Downloads" "$report_dir/downloads.json"
```

Omit `--root` to scan the macOS Data volume after approving the extra I/O. Report paths beginning with a slash are relative to the scan root in the directory rankings. Check skipped paths. APFS snapshots and shared blocks can limit actual savings. Keep both reports private because they can expose filenames, process names and local paths.

## Install as a skill

From the cloned repository, choose the appropriate command for your agent. Use a fresh destination and inspect any existing installation first.

```sh
# Codex, Cursor, Gemini CLI and Antigravity in the target project
dest="/path/to/project/.agents/skills/mac-health-hygiene"

# For Claude Code, use this destination instead
# dest="$HOME/.claude/skills/mac-health-hygiene"

mkdir -p "$(dirname "$dest")" && mkdir "$dest" &&
  git archive HEAD | tar -x -C "$dest"
```

Replace `/path/to/project` with the project directory. Restart the agent and try this prompt.

> Use mac-health-hygiene to investigate slowdowns. Start with a read-only snapshot. Rank likely causes, show the evidence and explain how to verify each one. Ask before scanning the disk or making changes.

See [cleanup safety](references/cleanup-safety.md), [deep cleanup](references/deep-cleanup.md) and [background job placement](references/offload-placement.md).

## License

[MIT](LICENSE)
