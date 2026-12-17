# Cleanup safety

Record the exact target, measured impact, confidence, recovery method, expected gain, dependency checks, proposed action and post-action verification for every candidate.

## Hard stops

- Never bulk-delete `~/Library`, `/Library`, Docker data, package caches, virtual environments, worktrees or application support folders from a generic list.
- Never remove a repository copy until its remote, branch, worktree registration, dirty files, ignored files and unique commits are checked.
- Never disable SIP, Gatekeeper, XProtect, notarization checks or Spotlight globally as a performance tweak.
- Never use access time alone. It may be disabled, changed by scanners or absent.
- Never treat `du` output as permission to delete.

## Preferred recovery order

1. Stop or relaunch a confirmed runaway user workload after preserving active work.
2. Disable an unwanted user service reversibly and observe at least one normal work cycle.
3. Move a stale project or artifact to a dated quarantine or archive on another volume.
4. Uninstall through the app's supported uninstaller or package manager.
5. Delete only after a successful recovery window and explicit approval.

Keep a manifest of every moved or disabled item. Re-run disk free space, memory pressure and relevant workload tests after each batch.
