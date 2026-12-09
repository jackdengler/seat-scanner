# Get seat checks past AMC's Cloudflare block (hands-off)

Since Sep 4 every seat-map fetch from GitHub's runners gets
`http-403:cloudflare-challenge`; watches sit at "first check pending" forever.

- [ ] Experiment on real runners (push-triggered workflow on this branch):
      stdlib urllib (today) vs curl_cffi Chrome TLS impersonation vs a real
      browser (Playwright: headless Chromium, headed Chrome under xvfb), on
      ubuntu / macos / windows runners
- [ ] Pick the cheapest strategy that reliably returns a parseable seat map
- [ ] Wire it into amc.fetch_page (fallback order), poll.yml deps
- [ ] Surface a total block in the app ("blocked by AMC") + one push alert
      instead of "first check pending" forever
- [ ] Tests pass; verify on a real poll run against the two live watches
- [ ] Remove the experiment workflow

## Review
