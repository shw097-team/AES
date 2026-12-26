# OWNER BOUNDARY

- Natvie Codex Goal is the sole goal authority for this run.
- Main agent is the sole canonical writer for `AES`, `AES-PA-ASES`, and `AES-CKRS`.
- Each subagent is read-only; destructive probes must copy material to a private temp directory outside all repos.
- No agent may edit `AMBP/r14`, `AMBP/r16`, `AMBP/r17`, `AMBP/r18`, historical tags, historical ZIPs, or sealed evidence.
- Credentials are read only inside a short-lived process, never written to logs, JSON, argv, or commit content.
