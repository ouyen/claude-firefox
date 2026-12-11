# Claude Firefox

A source-built ARM64 Firefox for Android with package ID `org.mozilla.firefox.claude` and application name **Claude Firefox**. No LSPatch, Xposed, APK decompilation, or root requirement.

The GitHub Actions workflow downloads a pinned Mozilla Firefox **162.0** source revision, applies the reviewed source patch in `patches/`, reuses Mozilla's compiled native Gecko artifact, and builds the modified Java/Kotlin/JS/resources. Native C++ and Rust are not rebuilt.

## Built-in policy

- Each Fenix process initializes `TZ=America/New_York`, Java TimeZone, Locale.US and LocaleList.
- GeckoThread sets the same environment again **before loading libxul** in each Gecko process.
- Android Components locale selection and Gecko accept-language generation are fixed to US English, without adding the phone's system languages.
- GeckoRuntime seeds the six requested preferences before the engine starts, including on first launch.
- GeckoViewStartup sets and locks their default values during `app-startup`, before profile consumers initialize. The modified JS is verified inside the finished APK.

```javascript
"intl.accept_languages": "en-US, en"
"intl.locale.requested": "en-US"
"media.peerconnection.enabled": false
"media.peerconnection.ice.default_address_only": true
"network.http.http3.enable": false
"network.dns.disablePrefetch": true
```

The operating system's settings are not modified. This is not a VPN and does not change your public IP. Disabling DNS prefetch does not route DNS through a proxy. Changing these browser policies can break calling/video conferencing and reduce fingerprint consistency with other browser properties.

## Build and download

Open **Actions → Build Claude Firefox ARM64 → Run workflow**. On success download the `Claude-Firefox-arm64-*` artifact. It contains the APK, SHA256 and pinned build information. Logs from stdout and stderr are saved as a separate artifact. Failure summaries print only relevant errors.

The first build is a signed, unminified **debug** build to aid startup diagnosis. It uses a persistent private key supplied through `ANDROID_KEYSTORE_B64` and `ANDROID_KEYSTORE_PASSWORD` repository secrets (PKCS12 alias `claude`). The key is never committed or uploaded as an artifact. Debuggable builds are for this initial validation stage; they are not claimed to be hardened release builds.

The default workflow uses one standard Ubuntu runner, only ARM64, limited workers and dependency caching. Bootstrap installs the tools required by the pinned Firefox revision. Runner cleanup only executes when `GITHUB_ACTIONS=true`. No local personal files are cleaned.

## Verification status

CI checks source startup ordering; APK signature, package, label and ABI; presence of the compiled Java/JS policy; and absence of LSPatch assets. **CI success does not establish device compatibility or absence of leaks.** After installing, check:

- `browserleaks.com/javascript`: timezone `America/New_York`, locale/language `en-US`, languages `en-US, en`; winter UTC−5 and summer UTC−4.
- `browserleaks.com/webrtc` and `ipleak.net`: RTCPeerConnection unavailable and no ICE/STUN candidates.
- `about:config` / remote network inspection: HTTP/3 preference false, requests h2 or HTTP/1.1 against an HTTP/3-capable control server. The two leak sites alone cannot prove QUIC is globally disabled.
- Cold launch and relaunch; no need to wait for user.js or restart to prepare a profile.

Previous binary-patched builds used the same application ID. For an unbiased startup comparison use clean test data, after preserving any data you need. Source changes and upstream compatibility still require real-device testing.

## Source and licensing

Pinned upstream: https://github.com/mozilla-firefox/firefox/tree/e1faf9f52600559fe0ac1366c4f05c58cf746cd7

Mozilla source and modifications retain their MPL-2.0 notices and applicable third-party licenses. The scripts in this repository are provided under MPL-2.0. This is a user-requested, unofficial build and is not affiliated with or endorsed by Mozilla or Anthropic. Build inputs are public; signing material is private.
