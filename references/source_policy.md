# Source Policy

Use public, low-friction sources first:

- Hacker News public APIs.
- V2EX public topic APIs.
- GitHub public search APIs.

Optional sources can be added later only when access is compliant and stable:

- Reddit official API or exported public data.
- Product Hunt public pages or API if available.
- App store reviews through permitted APIs or exports.
- Niche forums with clear robots and terms compatibility.

Avoid:

- Login-gated scraping without explicit authorization.
- Circumventing rate limits, captchas, or anti-bot systems.
- Collecting private user data.
- Copying large verbatim source passages.
- Treating one platform's audience as universal market demand.

When adding a source, document:

- Source name and URL.
- Access method.
- Rate limit assumptions.
- Fields collected.
- Known audience bias.
- Failure mode.
