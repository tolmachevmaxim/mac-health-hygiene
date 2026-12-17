# Background job placement

Choose the host per job, not per language or repository.

## Keep on the Mac

Use the Mac when the job needs a logged-in GUI session, macOS automation, Keychain items that should not leave the device, local-only app databases, Apple frameworks, local microphone or media capture, or files that are not synchronized safely.

## Home Linux or Windows Docker/WSL

Use an always-on home host for private, bandwidth-heavy or GPU-capable jobs where occasional power or ISP interruption is acceptable. Candidates include local transcription, media conversion, model inference, repository indexing, backups to local storage and development containers.

Require unattended boot, restart policy, disk monitoring, remote access through a private network, encrypted secret storage and a tested update path. WSL tied to an interactive Windows session is not automatically an always-on service.

## VPS

Use a VPS for webhooks, public HTTPS, bot polling, scheduled API work, uptime-sensitive lightweight services and cross-location coordination. Keep personal bulk files and compute-heavy work off a small VPS unless cost and privacy are acceptable.

## Migration gate

Before moving a job, record its entrypoint and schedule, resource profile, local dependencies, secrets, data sensitivity, failure tolerance, backup, rollback and authoritative state owner. Prove output and delivery with an end-to-end canary on the new host. Disable the Mac copy only after the canary passes and duplicate execution is prevented.
