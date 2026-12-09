# Get seat checks past AMC's Cloudflare block (hands-off)

Since Sep 4 every seat-map fetch from GitHub's runners gets
`http-403:cloudflare-challenge`; watches sit at "first check pending" forever.

- [x] Experiment on real runners (push-triggered workflow on this branch):
      stdlib urllib (today) vs curl_cffi Chrome TLS impersonation vs a real
      browser (Playwright: headless Chromium, headed Chrome under xvfb), on
      ubuntu / macos / windows runners
- [ ] Pick the cheapest strategy that reliably returns a parseable seat map
- [ ] Wire it into amc.fetch_page (fallback order), poll.yml deps
- [ ] Surface a total block in the app ("blocked by AMC") + one push alert
      instead of "first check pending" forever
- [ ] Tests pass; verify on a real poll run against the two live watches
- [x] Remove the experiment workflow

## Review

Experiment run 48202729135 (Dec 8, 2 live showtimes), every strategy blocked:

| Strategy | ubuntu | macos | windows |
|---|---|---|---|
| stdlib urllib (current) | 403 | 403 | 403 |
| curl_cffi Chrome TLS fingerprint | 403 | 403 | 403 |
| curl_cffi Chrome + homepage warm-up | 403 | 403 | 403 |
| curl_cffi Safari TLS fingerprint | 403 | 403 | 403 |
| Playwright headless Chromium (45s wait) | blocked | – | – |
| Real Chrome, headed under xvfb (45s wait) | blocked | – | – |

Even the homepage 403s. The real browser was issued `cf_clearance` and still
landed on Cloudflare's "Attention Required!" block page, i.e. a firewall rule
keyed on the runner's network, not on how the client looks. No client-side
change on GitHub-hosted runners can pass it, so the remaining unchecked items
are moot for this approach. Stopped here; reported to the user.
