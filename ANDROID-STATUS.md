# Grok Build Android port

This branch contains a native Kotlin + Jetpack Compose Android coding workspace inspired by Grok Build. It is not yet a complete port of the original Rust agent.

## Implemented
- Native Android AI assistant connected to the xAI Chat Completions API.
- User-entered xAI API key stored in app-private SharedPreferences.
- Code editor with open/save support in an app-private workspace directory.
- Embedded Android shell using `/system/bin/sh`, running in that workspace.
- GitHub Contents API pull/push for the currently open file, using a fine-grained personal access token.
- GitHub sync and file writes are initiated by explicit user actions.
- GitHub Actions debug APK build workflow.

## Important differences from desktop Grok Build
The original Grok Build repository is a large Rust CLI/TUI and agent runtime with many crates for terminal UI, host process execution, workspace/VCS, MCP/ACP, sandboxing, authentication, and long-running agent orchestration. This Android project currently reimplements selected features in Kotlin; it does not embed the original Rust engine or preserve full feature parity.

The Android shell only has the commands and binaries available on the device. It is not a full Linux distribution and does not automatically include compilers, package managers, or desktop utilities. The current assistant is chat-based: it does not yet run an autonomous tool-call loop, make multi-file changes itself, or manage long-running agent tasks.

## Not yet implemented
- Original Rust runtime/JNI port and Android-specific replacements for desktop dependencies.
- Autonomous coding agent with reviewed tool-call batches.
- Full repository clone, tree browser, branch management, commit history and Git operations.
- MCP/ACP integration, desktop-equivalent sandboxing and background agent sessions.
- Managed compiler/build toolchains and project-specific test runners.

## Build
GitHub Actions builds a debug APK on pushes to `android-native` or manual workflow dispatch. Download the artifact from a successful Actions run.

## Credentials
Create an xAI API key in your xAI account and enter it in Settings. For GitHub sync, use a fine-grained token scoped to the intended repository with Contents read/write permission. Never commit API keys or tokens.
