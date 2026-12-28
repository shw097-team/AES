# Orca telemetry.md excerpts (fetched 2026-12-28)
# Privacy & Telemetry
This page describes optional product-usage telemetry in packaged Orca desktop builds, what it excludes, and how to opt out. Accounts, mobile connections, notifications, and other online features have separate data flows, described below and in our [Privacy Policy](https://orca.dev/privacy).
- **Opt-out controls.** `DO_NOT_TRACK=1` or `ORCA_TELEMETRY_DISABLED=1` disables product telemetry for supported launches. You can also turn it off in Settings → Privacy.
- **Settings and privacy controls** — changes to an allowlisted set of feature-flag or UX preferences (recorded as boolean or enum values, never free-form strings) and telemetry consent choices.
Turning off optional product telemetry does not turn off processing needed for separately enabled features, erase historical records, or disable your configured AI providers. Website analytics also has a separate scope; see the [Privacy Policy](https://orca.dev/privacy).
1. **In the app.** Settings → Privacy → turn "Share anonymous usage data" off. The stored preference persists across launches. Turning it off immediately clears unflushed remote operation counts from memory and discards summaries Orca is holding until the PostHog SDK starts. Orca may send one final event recording the opt-out. Under the standard opt-out behavior, batches the SDK already queued may still be sent, including remote summaries.
*[Figure: Settings → Privacy — turn usage-data sharing off to disable product telemetry.]*
2. **`DO_NOT_TRACK=1`** — disables product telemetry for that launch. Removing it restores your stored preference on the next launch.
3. **`ORCA_TELEMETRY_DISABLED=1`** — has the same override behavior as `DO_NOT_TRACK`.
- **Requests:** contact [help@stably.ai](mailto:help@stably.ai) or [neil@stably.ai](mailto:neil@stably.ai) for privacy requests or questions about this page.
