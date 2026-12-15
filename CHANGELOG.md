# Changelog

## 0.3.0 · 2026-12-15

- Add optional Ideogram 4.6 Dev image generation and editing on Apple Silicon using MLX Q4. The desktop app manages its own worker and downloads verified model files separately after acceptance.
- Choose the image model directly on Canvas, in Image mode and in storyboard settings. Keep existing Seedream and Seedance workflows and project data.
- Show local progress, support cancellation, preserve versions and reference order, and exclude local images from BytePlus costs.
- Review mixed local and cloud image plans before running. Local failures never start a cloud retry.
- Preview status. The automated tests use fixtures. A full model render on a supported Mac is still required for hardware validation.


- Include the Seedream, visual canvas and Seedance feature cards in the app's offline Features gallery.
- Explicitly sign the entire macOS app bundle during packaging and verify its signature in the release workflow.
- Document the first-launch steps for GitHub downloads and the maintainer's Developer ID build process.
- Use the current stable Apple silicon runner for GitHub checks and future Mac releases; the retired macOS 14 runner no longer starts jobs.

## 0.2.0 — 2026-11-23

Prepared for the first public-source release of Seed Studio.

### Added

- Seedance 2.5 Flash integration with its own video capabilities.
- MIT license, contributor guide, public roadmap and issue forms.
- GitHub Actions checks and a manual workflow for draft Mac releases.

### Changed

- Refreshed the app icon and public project presentation.
- Documented free application use, user-supplied API credentials and provider billing.
- New installations open an empty workspace; users name their own projects.
- Removed the bundled example canvas, reference image and private gateway configuration.

### Fixed

- Restricted the development bridge to expected local hosts and UI origins, with POST and JSON validation for RPC requests.
- Kept video task polling tied to the connection selected when the task was created.

### Verification

- Passed 42 Rust tests (41 integration tests and one development-bridge unit test).
- Release verification includes the empty first launch, user-created projects and returning to an empty workspace after deleting the last project.
- Live-provider generation and GitHub-hosted workflows require separate verification.

### Included from the desktop prototype

- Project chat, Seedream image workflows and a visual node canvas.
- Seedance video tasks, storyboards, reference elements and voice clips.
- Local project/media storage and macOS Keychain credentials.
- Optional Supabase accounts and session administration.

Live model access varies by account and region. Release checks use automated tests and local simulation unless the release notes explicitly identify a live-provider check.
