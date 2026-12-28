# EoSim Android App

## Status

This folder holds the build configuration of a planned Android app: the Gradle module file, the manifest and two XML resources. It has no Kotlin source, no Gradle wrapper or `settings.gradle.kts`, and none of the icons, strings and themes the manifest names. The app cannot be built from this repository, and there is no published release.

## Planned design

A native Kotlin + Jetpack Compose app that talks to the production API at `https://api.eosim.io` and uses a WebSocket at `wss://api.eosim.io` for simulation updates.

## Build Configuration

**Minimum SDK:** Android 8.0 (API 26)  
**Target SDK:** Android 15 (API 35)  
**Package ID:** `io.eosim.app`  
**Version:** 3.0.1 (Build 301)

## Files

| File | Purpose |
|------|---------|
| `app/build.gradle.kts` | Gradle build config |
| `app/src/main/AndroidManifest.xml` | App manifest |
| `app/src/main/res/xml/locales_config.xml` | The 10 supported languages |
| `app/src/main/res/xml/network_security_config.xml` | Blocks cleartext HTTP |

## Planned features

- Access to all 20 simulation domains
- WebSocket updates from `wss://api.eosim.io`
- GPS-based API region selection (US, EU, AP)
- 10-language support with RTL (Arabic)
- Material Design 3 dark theme
- Push notifications for simulation events
- Offline mode with sync on reconnect
- Biometric authentication
