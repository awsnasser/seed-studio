# Local images in Seed Studio 0.3.0

## First run

Use the Apple Silicon desktop build on macOS 15 or later with 16 GB or more unified memory recommended. Install native Python 3.12 from [python.org](https://www.python.org/downloads/macos/) or Homebrew. The app recognises Python 3.11 to 3.13 in the standard framework and Homebrew locations. The browser development bridge cannot start the installer.

1. Open **Settings → Local images**. Read the model agreement and usage policy. Only accept if you agree and are authorised to do so.
2. Click **Install or resume**. The app creates a dedicated Python environment, installs binary wheels from PyPI, checks MLX and Metal, then fetches the model directly from Hugging Face. The 20 pinned files total 9,657,422,081 bytes. Allow 11 GB free. Each file is checked for length and SHA-256 before use.
3. Choose **Use as default**, or choose **Ideogram 4.6 Dev · Local** from an image model menu. The default applies to new images. Existing project nodes retain their individual choices.
4. In **Image** mode, enter a description or attach an image to edit. On **Canvas**, connect up to four reference images in order. Name them “image 1”, “image 2” and so on in your instructions. References supplied by **Elements** count towards the same limit.
5. **Auto** follows the first reference aspect ratio, or chooses a square for text only. The output uses the selected pixel budget on a 16-pixel grid. Choose **1 MP** or **2 MP**, and **Draft** (8 steps) or **Standard** (12). Results are PNGs. Select **New version** to render a different seed.

The optional Magic Prompt model is excluded. The worker accepts your prompt directly. No other image app, local server, Hugging Face token or BytePlus key is required for the local render. The worker loads for one image and exits afterwards to release GPU memory. Only one local task runs at a time. A storyboard processes images sequentially.

## Storage and privacy

The installer uses `~/Library/Application Support/com.seedstudio.desktop/local/ideogram46/`. It stores the private Python environment, verified manifest and model there. The worker reads a temporary request and the selected reference bytes from a private job folder. Normal completion, errors and cancellation remove this temporary folder. An abrupt application or system shutdown may leave a job folder behind. Project history and the generated PNGs remain in the normal Seed Studio project store.

Ideogram inference runs on the Mac. Cloud tools, including the assistant, prompt rewriting, Describe, Seedream and Seedance, can send content to BytePlus when invoked. A mixed Canvas image plan shows a review before running cloud steps. Choosing a local image as input to a later cloud action can send that image to the provider. BytePlus simulation affects only the BytePlus models.

## Troubleshooting

- **Missing Python**. Check that a native Python installation provides `python3.12` in `/opt/homebrew/bin`, `/usr/local/bin` or the Python.org framework. Reopen Settings.
- **Interrupted download**. Choose **Install or resume**. Completed files are checked and partial files resume when the server supports byte ranges. Use **Verify & repair** if a model file becomes damaged.
- **Metal or memory error**. Close GPU-intensive applications and retry a 1 MP Draft with fewer references. A failed local job will not be submitted to BytePlus.
- **Before upgrading**. Quit any running Seed Studio instance and keep a backup of the project store. No schema change is needed from 0.2.0.

## Third-party components

- The unmodified files under [ideogram46](../src-tauri/local/ideogram46/) come from [Phosphene at 057ca62](https://github.com/mrbizarro/Phosphene/tree/057ca622262cac227318edd28db62a9bc4208096/scripts/ideogram46). Copyright (c) 2026 Mr. Bizarro. The [MIT licence](../src-tauri/local/ideogram46/LICENSE) is included with the source and app. Seed Studio supplies its own worker, installer, application interface and orchestration.
- [Ouinche MLX 4-bit conversion](https://huggingface.co/Ouinche/Ideogram-4.6-dev-MLX-4bit/tree/11dc4468b60da7dc339d8696c8ddfe59da70c441). Weights, model licence and NOTICE are fetched separately. No weights are shipped in the application or repository.
- Ideogram 4.6 is provided under and subject to the Ideogram Non-Commercial Model Agreement available at https://github.com/ideogram-oss/ideogram4.6/blob/main/model_licenses/LICENSE-IDEOGRAM-4-6-NON-COMMERCIAL. All rights reserved. Copyright © Ideogram, Inc.
- Review the [usage policy](https://ideogram.ai/legal/usage-policy) and the agreement for your use case, especially for commercial or organisational use. The application's MIT licence does not grant rights to the model.

## Verification

Run `python3 -B scripts/test-local.py` and `cargo test --manifest-path src-tauri/Cargo.toml --locked --features devserver`. These tests use local fixtures and do not measure inference quality or speed. On a Mac with the model installed, test one 1 MP text-only draft, a 2 MP reference edit, a new version, and a two-frame storyboard. Confirm each PNG in the gallery, check that the prior version remains accessible, and repeat a render offline.
