# Grok Build Android port

This branch adds a native Kotlin + Jetpack Compose Android application and a GitHub Actions debug-APK workflow.

## Current Android features
- Native Android interface with AI Assistant and Code Editor tabs.
- Calls the xAI Chat Completions API using an API key entered by the user.
- API key is stored in app-private SharedPreferences.
- Code context from the editor is included in assistant prompts.

## Important porting boundary
The original repository is a desktop Rust terminal/TUI agent. Its full agent runtime, host process execution, filesystem tools, MCP/ACP integrations, sandboxing, OAuth/device login and long-running task orchestration are not automatically portable to Android. This initial Android client does not yet embed or reproduce those capabilities; the editor is session-only and there is no local shell or Git workspace yet. Do not describe this build as feature-equivalent to the desktop Grok Build agent.

## Build
GitHub Actions builds the debug APK on pushes to android-native or manual workflow dispatch. Download the artifact from the Actions run.

## API key
Create an xAI API key in your xAI account and enter it in the app Settings. The key is not committed to this repository. API access and model availability depend on the user's xAI account.
