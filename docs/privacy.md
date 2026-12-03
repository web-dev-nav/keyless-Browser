# Privacy controls and limitations

The SDK runs on ordinary Chromium or an explicitly selected compatible binary.
Privacy controls are optional and do not modify or fabricate hardware identities,
navigator values, canvas hashes, audio samples, or automation indicators.

| Mode | WebGL | Page JavaScript | New service worker registration | Save downloads |
| --- | --- | --- | --- | --- |
| standard | Browser default | Browser default | Browser default | Browser default |
| no-webgl | Disabled | Browser default | Browser default | Browser default |
| restricted | Disabled | Disabled | Blocked | Declined |

Python: `session(privacy_mode="no-webgl")` or `async_session(...)`.
JavaScript: `openSession({ privacyMode: "restricted" })` or `withSession(...)`.
CLI: `keyless-browser capture https://example.com --privacy-mode restricted`.

Restricted mode limits access by ordinary page scripts to Canvas and Audio APIs
by turning off page JavaScript. It is not a universal Canvas/Audio policy and
does not hide network identifiers, cookies, browser characteristics, or all
tracking channels. Automation evaluation is a privileged debugging interface and
is not equivalent to page JavaScript. Blocking new service worker registration
does not erase existing site data; use an empty profile. Declining downloads is
not a network filter. Keep the Chromium sandbox enabled.

The native engine source additionally defaults speculative preloading and address
bar search suggestions to off. The optional strict-referrer build also defaults
HTTP referrer sending to off. Search suggestions may be re-enabled by users or
policy; disabling them does not prevent all search provider communication.
The SDK modes are independent of those native patches.

The custom binary is not built yet. Source compatibility, SDK tests and native
acceptance are separate checks. Nothing here guarantees anonymity or anti-bot
compatibility. Use the browser on systems you are authorized to access.
