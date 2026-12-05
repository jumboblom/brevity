# Brevity

<img src="docs/brevity-banner.jpg" alt="A small diagonal dumbbell beside three blue study cards" width="720">

Brevity is basically a lazy version of Anki. It turns your notes and syllabus into fresh multiple-choice questions and brings back the topics you miss with new questions.

## Why I made it

The idea was to create a program that asks unlimited questions until the user comprehends the selected material. I wanted to put in what I was studying, answer one question at a time, and keep going until I felt ready to stop. I also wanted to see which topics I kept missing and whether I was getting better over time.

## Who it's for

Brevity is for students who have class materials and want extra practice before an exam. You can start with a whole course or just one topic. It’s especially useful when you want to practice the kinds of questions your professor asks or spend more time on topics you keep missing.

## What it looks like

![Brevity's sets sidebar and activity graph, showing topic mastery and daily accuracy with sample data](docs/brevity-screenshot.jpg)

The macOS and Windows downloads run a local server and open the browser for you. Open **? → suggested workflow** to see how to connect an AI, create a set, and start practicing.

## Download and open on a Mac

1. Download and unzip the Apple silicon build from your release.
2. Open **Brevity.app**. The app opens its local page in your default browser.
3. Create or edit a set and choose a **question source**.

The included build is ad hoc signed and has not been notarized by Apple. macOS may block a downloaded copy. The source version is available if the app cannot be opened.

## Download and open on Windows

1. Download the portable ZIP for **x64** (most Intel and AMD PCs) or **ARM64** (Windows on ARM).
2. Extract the entire ZIP, open the Brevity folder, and double-click **Start Brevity.cmd**. The included Python runtime starts Brevity and opens your browser. Keep the Brevity console open while you use it.
3. Create or edit a set and choose a **question source**. Brevity itself does not require a sign-in. Claude Code uses its own sign-in, local Ollama needs no account, and ChatGPT questions can be imported manually.

This is a portable release. It does not install Claude Code, Ollama, or Poppler.

## Updates

New desktop builds check GitHub Releases automatically and download verified app updates in the background. Close and reopen Brevity to use a downloaded update. Practice data stays in your browser and local data folder. Copies released before the updater need one fresh download. If you run the source directly, use Git to update your checkout.

## Connect a question source

- Open **options → sign in** to connect your local AI. Existing sets choose their source in **edit set**.
- **ChatGPT via Codex:** Install the official Codex CLI or ChatGPT app with Codex CLI available. In Brevity, choose **sign in with ChatGPT** to launch the official Codex sign-in. Once connected, select **Codex (ChatGPT)** as the question source.
- **Claude Code:** Install the official Claude Code CLI and sign in using its own flow. Brevity uses that local CLI and does not collect your password or token. Your study prompt and extracted material excerpts are sent to Claude for generation. Check Anthropic's current terms before distributing any Claude Code integration.
- **Local Ollama:** Install and open Ollama, then download a text generation model. Select **local Ollama** in **edit set**, click **refresh models**, and pick a downloaded model. Brevity connects to Ollama only at 127.0.0.1:11434 and excludes cloud models. Speed and quality depend on the model and hardware.
- **Existing imported sets:** Select **import questions**, open the set, and copy the quiz prompt into ChatGPT or another chat app. Attach the materials to that chat if desired. Paste its JSON response back into Brevity and import it. Imported questions are saved in the browser. This mode does not make an AI request from Brevity.

## Run from source

Requires Python 3.10 or newer. No Python packages are needed to run the server.

    python3 server.py

Open http://127.0.0.1:8780/. Use the address printed in the terminal if that port was already occupied. For PDF text extraction install Poppler (pdftotext). Brevity reads Word (.docx) text on Windows. Convert RTF to TXT on Windows before uploading.

In **options**, choose **check for updates** to download and apply an update immediately, or **go to folder** to open Brevity’s local files in Finder or File Explorer.

Brevity saves sets, folders, question banks, and progress to `~/.practice/progress.json`. Open Brevity in your existing browser after upgrading to import its saved progress. Once imported, clearing browser data or opening another browser on the same computer leaves your progress intact. Uploads and extracted text live in `~/.practice/materials`. The optional reference figure feature searches Wikimedia Commons when opened.

## Build an Apple silicon release

From this folder on an Apple silicon Mac with Python 3.12 installed:

    python3.12 -m venv .venv
    .venv/bin/pip install pyinstaller==6.16.0
    .venv/bin/pyinstaller --noconfirm --windowed --name Brevity --target-architecture arm64 --osx-bundle-identifier app.brevity.local --icon assets/brevity-icon.icns --add-data "index.html:." --add-data "assets:assets" --add-data "release-version.txt:." desktop.py
    ditto -c -k --sequesterRsrc --keepParent dist/Brevity.app Brevity-macOS-arm64.zip

Third-party renderer licenses are included under assets/.

## Build Windows releases

From the source folder with Python installed, run **python build_windows.py amd64** or **python build_windows.py arm64**. The script downloads and checks the official Windows runtime from Python.org and writes the ZIP to dist/.

## Publish and update on GitHub

Extract the source ZIP and keep the Brevity folder as your editable project. In GitHub Desktop, create a repository in that folder, commit the source, and choose Publish repository. For later changes, edit the same folder, run Brevity locally to preview, then commit and push. A workflow builds and publishes updated Mac and Windows downloads when app files change on main.
