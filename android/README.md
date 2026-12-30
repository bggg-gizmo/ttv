# TTV Companion

> **December 30 documentation reconciliation (owner approval required).** Complete original scope remains binding; hardware floor Intel Core i5-1035G1 (4c/8t), 16 GB RAM, Intel UHD integrated graphics, Windows 10/11 x64, CPU-first, offline-first, complete FAT32 portable USB. No independent deletion, narrowing, acceptance or roadmap transfer. See AGENTS.md, docs/HARDWARE_MINIMUM_AND_PORTABILITY.md, docs/RELEASE_SCOPE_AND_OWNER_AUTHORITY.md, docs/OWNER_REQUIREMENTS_AND_RULES_2026-12-30.md, docs/AUTHORITY_AND_FULL_SCOPE_INDEX.md and docs/HANDS_ON_ACCEPTANCE_EVIDENCE.md. The following original text remains preserved; older “current” build/worker states are historical subject to latest matched receipts.
>
> Original documented client is a minimal private media/job interface. Broader companion agent control, authorized remote workflows and optional enrolled compute participation remain original approved scope, not implemented by this client description; actual Android device/private-HTTPS/off-network verification remains distinct. No new authority from device discovery.

## Retained original document (historical state where superseded)

Minimal Android 8+ client for the PC's TTV backend. AI models and the server continue running on the Windows PC/USB. No owner, server address, network configuration or access phrase is included in the APK.

The app requests **INTERNET only**. It loads only the HTTPS `.ts.net` host the owner enters, rejects invalid certificates and mixed content, has no native JavaScript bridge, no exported service/provider, no desktop control and no phone server. Third-party pages are blocked inside the WebView; explicit Perchance links open in the normal browser. Android's document picker grants individual upload/save URIs; the app asks for no broad storage, microphone, camera, location, accessibility or VPN permission. App backup and WebView debugging are disabled.

Install Tailscale on both devices and pair them with your own account. On the PC enable TTV's private phone link, then enter that HTTPS link in the companion and unlock the studio with your TTV phrase. Tailscale Serve is private; the app never enables Funnel, subnet routing, exit-node routing, SSH, RDP or file sharing. Keep TTV and the USB connected while working. Configure tailnet access rules to allow only the intended phone/device to the PC's HTTPS port; the TTV application itself has no general filesystem API.

Build with official JDK 17, Android platform 35 and build-tools 35.0.0:

```
python tools/build_android.py --tools path/to/extracted/tools --out build/android --private path/outside/distribution/signing
```

Preserve the private release key to sign updates, and never commit or ship that key. The APK and `apk-verification.json` belong in release artifacts. Signature/permission verification is automated; actual Android device operation and off-network pairing must be checked on the owner's phone. This is not a claim of an independent security audit or immunity from vulnerabilities. Keep Windows, Android System WebView and Tailscale updated.
