# EoSim iOS App

## Status

This folder holds two files of a planned iPhone and iPad app: `EoSim/Info.plist` and the API client, `EoSim/Sources/API/EoSimAPIClient.swift`. It has no Xcode project, no app entry point and no SwiftUI views. The app cannot be built from this repository, and there is no published release.

## Requirements

- Xcode 15.2+
- iOS 16.0+ / iPadOS 16.0+
- Swift 5.9+

## Build Configuration

**Bundle ID:** `io.eosim.app`  
**Version:** 3.0.1 (Build 301)  
**Deployment Target:** iOS 16.0

## Production Endpoints

The API client sends all calls to `https://api.eosim.io`. `Info.plist` uses App Transport Security (ATS) to enforce HTTPS only.

## Planned features

- All 20 simulation domains
- WebSocket updates from `wss://api.eosim.io`
- GPS-based API region selection (in the API client: `selectRegion`)
- 10-language support with RTL (Arabic)
- SwiftUI dark theme
- Face ID / Touch ID authentication
- Push notifications via APNs
- Widget extension for quick simulation status
- Siri Shortcuts integration
