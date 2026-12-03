# Third-party software

The original project source is offered under MIT. It depends on Playwright
(Apache-2.0), which installs an upstream Chromium build (BSD-3-Clause and other
component licenses). No browser binary or full upstream source is bundled. The original patch deltas
modify upstream Chromium files, which retain their upstream licenses. Upstream projects and their dependencies retain their
own licenses and notices.

- Playwright Python: https://github.com/microsoft/playwright-python
- Playwright Core (JavaScript, Apache-2.0): https://github.com/microsoft/playwright
- Chromium: https://chromium.googlesource.com/chromium/src/+/main/LICENSE

The project does not include CloakBrowser source or binaries, and is not
associated with CloakHQ. If distributing browser binaries in future releases,
review and include all applicable upstream component notices.
