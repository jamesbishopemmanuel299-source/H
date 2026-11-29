# Grok Build Android port

This branch contains a native Kotlin + Jetpack Compose Android workspace inspired by the Grok Build agent. It does not yet embed the original Rust agent runtime.

## Implemented in this Android client
- Native Android UI with AI Assistant, Code Editor, Terminal and GitHub tabs.
- xAI Chat Completions API connection with a user-provided API key stored in app-private preferences.
- Persistent app-private project workspace under the app files directory.
- Open and save UTF-8 source files in the workspace with path traversal protection.
- Embedded Android shell using /system/bin/sh, with the workspace as its working directory.
- GitHub Contents API pull/push for the current editor file using a fine-grained personal access token.
- GitHub file pushes require explicit user interaction from the GitHub tab.

## Important differences from desktop Grok Build
The original Grok Build is a large Rust CLI/TUI and agent runtime with numerous workspace crates, process/PTY integrations, MCP/ACP, sandboxing, host filesystem/VCS support and long-running agent orchestration. This Android project is a native reimplementation of selected workspace features, not a binary-compatible port of that full Rust engine.

The Android shell only has the commands and binaries available on the device. It does not provide a general Linux distribution, compiler toolchain, package manager or desktop environment. Running arbitrary commands can affect the app workspace; use only commands you understand. The current Grok chat client does not yet execute autonomous tool calls or multi-step agent plans.

Not yet implemented: original Rust runtime/JNI integration, autonomous approved tool-call loop, repository clone/browser, branch/commit history UI, MCP/ACP, desktop-equivalent sandboxing, background agent sessions, and native project build toolchains.

## Build and test
GitHub Actions builds the debug APK on pushes to `android-native` and manual workflow dispatch. The APK artifact is only available when the workflow succeeds.

## Credentials
Create an xAI API key in your xAI account and enter it in app Settings. For GitHub sync, create a fine-grained personal access token scoped only to the repository and grant Contents read/write. Never commit API keys or tokens.
