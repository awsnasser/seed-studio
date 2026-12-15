<p align="center">
  <img src="assets/seed-studio-icon.png" width="112" alt="Seed Studio app icon">
</p>

<h1 align="center">Seed Studio</h1>

<p align="center"><strong>A Mac workspace for Ideogram, Seedream and Seedance.</strong></p>
<p align="center">Turn an idea into images, storyboards and video in one desktop app.<br>Run Ideogram locally or use your own BytePlus ModelArk API key.</p>

<p align="center">
  <a href="LICENSE">MIT licensed</a> ·
  <a href="https://github.com/awsnasser/seed-studio/releases">Releases</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="ROADMAP.md">Roadmap</a> ·
  <a href="https://github.com/awsnasser/seed-studio/issues/new/choose">Suggest a feature</a>
</p>

Seed Studio brings ByteDance's Seed model family into a Mac workflow through **BytePlus ModelArk**, its international API service. Chat, reference images, a visual node canvas and generated video stay together inside each project.

**The app is free and open source.** You can use, modify and share it under the MIT license. BytePlus bills cloud generation to your provider account. The 0.3.0 source also includes an optional Apple Silicon image engine. After setup, Ideogram renders on your Mac without per-image API charges. The model has its own [licence](https://github.com/ideogram-oss/ideogram4.6/blob/main/model_licenses/LICENSE-IDEOGRAM-4-6-NON-COMMERCIAL).

### New in 0.3.0 · Local images (preview)

1. Open **Settings → Local images** in the 0.3.0 desktop build. Review the agreement and usage policy, then choose **Install or resume**. Allow 11 GB of free space and use native Python 3.12 on Apple Silicon.
2. Choose **Use as default** for new images, or select **Ideogram 4.6 Dev · Local** inside an existing image node. Your existing nodes keep their models.
3. Generate from Image mode, Canvas or a storyboard. Use **Draft** (8 steps) to explore, then **Standard** (12 steps) at 1 MP or 2 MP. Connect up to four reference images in Canvas. Local images appear alongside other versions in your project.

[Setup, privacy, troubleshooting and credits](docs/LOCAL-IMAGES.md)

![Seed Studio clean first launch](docs/assets/seed-studio-preview.jpg)

## Make a complete sequence

1. **Start with an idea.** Write in chat, add project instructions, or import a storyboard and references.
2. **Build the frames.** Generate and edit with Seedream, reuse character references, and keep earlier image versions.
3. **Connect the shots.** Arrange prompts, images, voice clips and video nodes on one canvas.
4. **Make it move.** Generate with Seedance 2.5 or **Seedance 2.5 Flash**, then save the results to your Mac.

### Feature previews

![Seedream image generation and reference editing, illustrated with a desert drone close-up](docs/assets/feature-seedream.jpg)

![Visual Canvas and storyboard import, illustrated with three connected storyboard shots](docs/assets/feature-canvas.jpg)

![Seedance 2.5 and Seedance 2.5 Flash video generation, illustrated with a low tracking shot](docs/assets/feature-seedance.jpg)

Open **Features** in the Seed Studio toolbar to view these cards in the app. The illustrated *Dune Survey* stills are bundled with Seed Studio and available offline.

### Enterprise connection and macOS privacy

![Use your organisation's BytePlus ModelArk API key and select Save & check](docs/assets/feature-enterprise-modelark.jpg)

If your organisation already uses BytePlus ModelArk, use an API key approved by your organisation. **Save & check** verifies the key against the selected region by listing models. Access to a specific model depends on what your organisation has enabled. [BytePlus API authentication](https://docs.byteplus.com/en/docs/ModelArk/base-url-and-authentication)

![Built for macOS with local project storage and API keys stored in macOS Keychain](docs/assets/feature-macos-privacy.jpg)

Seed Studio is a desktop app built for macOS. It stores projects and media on your Mac and keeps API keys in macOS Keychain. When you use cloud generation, the app sends the prompts and selected media needed for the request to your provider. See [Download for Mac](#download-for-mac) for the current release's signing status.

## What you can do

| Workflow | Included |
| --- | --- |
| Images | Text-to-image, reference-based editing, aspect ratios, image versions and a project gallery |
| Video | Seedance tasks from chat and canvas, first/last-frame or reference-image workflows, audio references and saved task progress |
| Seedance 2.5 Flash | 480p and 720p video, 4–30 seconds, with model-specific controls |
| Canvas | Connectable nodes, groups, notes, undo/redo, batch runs and a tool-using canvas assistant |
| Storyboards | Import prompts, image sets and shot packages to build repeatable sequences |
| Creative continuity | Named character, environment and prop references through Elements |
| Local workspace | SQLite projects, local media, macOS Keychain credentials, light/dark/system appearance |

Seedance 2.5 supports draft-to-final workflows. Flash generates directly at its supported resolutions. Model access depends on activation and availability in your provider account. [BytePlus Seedance documentation](https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5)

## Get started

### Download for Mac

**The notarised 0.2.0 build below predates local generation.** For the 0.3.0 preview, [build the current source](#build-on-your-mac) or check [Releases](https://github.com/awsnasser/seed-studio/releases) for a newer package.

[Download Seed Studio 0.2.0 for Apple silicon](https://github.com/awsnasser/seed-studio/releases/download/v0.2.0/Seed-Studio-0.2.0-Apple-Silicon-Notarized.zip). Double-click the ZIP in Finder, then drag **Seed Studio** into **Applications**.

Aws Nasser signed this macOS app with Developer ID. Apple accepted it for notarisation. Connect to the internet for the first launch so Gatekeeper can retrieve the ticket. The release includes a SHA-256 checksum for this ZIP.

Create your first project, then add your own BytePlus key in Settings or choose local simulation. The app is free. Your provider bills live generation. Intel Mac users can build from source below.

### Build on your Mac

Install Xcode Command Line Tools, a current stable Rust toolchain, Node.js 22 or later, and pnpm 10.33.2. The application targets macOS 11 or later. Builds and compatibility checks are being developed on Apple silicon. [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/)

```bash
git clone https://github.com/awsnasser/seed-studio.git
cd seed-studio
pnpm install --frozen-lockfile
pnpm tauri dev
```

To create a Mac application and disk image for your machine's architecture, run

```bash
pnpm package:mac
```

The build writes the `.app` to `src-tauri/target/release/bundle/macos/` and the `.dmg` to `src-tauri/target/release/bundle/dmg/`.

Check each [GitHub release](https://github.com/awsnasser/seed-studio/releases) for available downloads, supported architecture and signing status.

### Sign a distribution build

Local packages use an ad-hoc app bundle signature by default. For GitHub distribution with Apple's Gatekeeper trust, install a **Developer ID Application** certificate and its private key in Keychain. Set `APPLE_SIGNING_IDENTITY` to that identity and supply one of the [notarisation credential sets documented by Tauri](https://v2.tauri.app/distribute/sign/macos/#notarization) before running `pnpm package:mac`. Keep those credentials outside the repository.

Verify the signature, stapled ticket and Gatekeeper assessment before distributing the resulting disk image.

```bash
app="src-tauri/target/release/bundle/macos/Seed Studio.app"
codesign --verify --deep --strict --verbose=2 "$app"
xcrun stapler validate "$app"
spctl --assess --type execute --verbose=4 "$app"
```

The GitHub draft workflow currently produces ad-hoc builds. Check the installed app from the final disk image before publishing a Developer ID release. [Apple's notarisation guide](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

### Connect your API key

1. Use your organisation's approved BytePlus ModelArk API key if you have one, or create a ModelArk account and activate the models you want to use.
2. In Seed Studio, open **Settings → BytePlus models → BytePlus ModelArk**.
3. Choose the same region as your provider account.
4. Enter your key in the app and click **Save & check**. The native app stores it in macOS Keychain.
5. Use **Test** beside a chat model to verify access. That test sends a small, billable request. Image and video access is verified when you generate with those models.

Use **Local simulation** in Settings to try the interface with sample results. Simulation applies to BytePlus models. Ideogram always uses the local engine. The cloud connection targets BytePlus ModelArk. A key for another ByteDance platform may require a different API integration.

The release contains no API keys, signed-in accounts, configured team server, saved projects or imported media. First launch opens an empty workspace. Create and name your own project, then connect your own provider account. Only the official BytePlus regions are preconfigured.

### Your first storyboard

Create a project, open **Canvas**, and right-click to add an image generation node. Enter a prompt and generate a frame. Connect the result to a video generation node, choose a Seedance model, and describe the movement. The node shows progress and keeps the completed output in your project.

For a larger sequence, use the storyboard importer to create several shots, then run the selected nodes. The interface displays the number of requests and offers **Stop the rest** during a batch. Requests already submitted can incur provider charges.

## Data and privacy

Projects and media live in `~/Library/Application Support/com.seedstudio.desktop/`. API keys and optional team sign-in tokens use macOS Keychain. Local Ideogram renders stay on the Mac. Prompts and selected media are sent to the provider when you request cloud generation or use the cloud assistant.

The request log records request metadata, statuses and reported usage. Provider error messages can contain request details, so review logs before sharing them. Back up your local application data before experimenting with development builds or migrations.

Optional team features provide accounts and eight-seat sessions using a Supabase project you operate. Shared project editing is planned. Individual creative work works without a Supabase setup. [Team setup](docs/TEAM-SETUP.md)

## Built to keep growing

We aim to ship **new features and improvements each month**. The roadmap is public, and release notes document what has shipped. Feature requests, reproducible bug reports, documentation improvements and pull requests are welcome.

If Seed Studio helps your workflow, star the repository, share a creation you have permission to publish, or help someone get started. [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Develop and test

```bash
pnpm check:release
pnpm build
cargo test --manifest-path src-tauri/Cargo.toml --locked --features devserver
```

On Python 3.11 or later, run `python3 -B scripts/test-local.py` for the offline model installer and worker contract tests. Tests use simulation, local subprocess fixtures or local mock servers. Provider credentials are supplied only through the application for manual testing.

For browser-based UI development, run `pnpm devserver` in one terminal and `pnpm dev` in another. This development bridge uses memory-only credentials and a separate `.devdata` folder. Stop it when you finish development.

| Area | Source |
| --- | --- |
| React interface | `src/` |
| Rust core, storage and validation | `src-tauri/src/` |
| Model IDs and capabilities | `config/seed-catalog.json` |
| Integration tests | `src-tauri/tests/flow.rs` |
| Optional team backend | `supabase/` |
| Canvas implementation | [Canvas guide](docs/CANVAS.md) |

Seed Studio is an independent community project. ByteDance, BytePlus, Seedream and Seedance names identify their respective services and models. The MIT license covers this application's code. Provider terms govern API access and generation.
