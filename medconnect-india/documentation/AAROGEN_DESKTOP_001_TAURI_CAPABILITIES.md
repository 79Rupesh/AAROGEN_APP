# Capabilities and IPC

src-tauri/build.rs registers an app manifest for dispatch and lock. src-tauri/capabilities/main.json grants only allow-dispatch and allow-lock to the local main window. No filesystem, URL opener, shell, generic HTTP, clipboard, process, dialog or plugin grants. No remote capability. tauri.conf.json has default-src none and only local assets and Tauri IPC. Remote top-level navigation, downloads and new windows are denied in lib.rs. Developer tools are disabled on the window. No external scripts.

commands.rs uses a tagged enum and rejects additional fields. Identity, membership and branch grants are fetched independently of caller-provided scope. Role-specific operations validate inputs and return selected fields. No user-controlled API origin, executable, file path, signing or arbitrary URL primitive is exposed. Session cleanup has a separate command so an outstanding request can be cancelled. See TEST_REPORT for checks and limitations.
