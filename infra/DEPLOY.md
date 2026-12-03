# Hosting for www.julien.org (S3 + CloudFront)

Why: GitHub Pages cannot send response headers, so Aikido flagged a missing HSTS and CSP header
(2026-11-26). CloudFront adds them. AWS account 631572398268.

| Part | Id |
|---|---|
| Bucket (eu-west-1, private, read by CloudFront only) | `julien-org-site` |
| Distribution | `E33LGHPJE58WUF`, `d3tepxum7uc9z1.cloudfront.net` |
| Routing function (apex to www, `/dir` to `/dir/`, `/dir/` to index, page routes) | `julien-org-site`, source `site-fn.js` |
| Headers policy (HSTS, CSP, nosniff, frame DENY, referrer, permissions) | `julien-org-security`, `84a492de-1008-497f-a397-98ba3329f4a3`, source `headers-policy.json` |
| Certificate (us-east-1, julien.org and www) | `1cb5998c-88e4-484f-88f9-9cb58ef68676` |
| Route 53 zone | `Z049260635GEX3HDSX4EH`, copy of the Squarespace zone, checked record by record on 2026-11-26 |

## Publish

```sh
cd next-site && npm run build && cd ..
sh infra/deploy.sh --dry-run     # lists changes
sh infra/deploy.sh
```

The script refuses to run if the build holds Umami or a host the CSP blocks, runs the function
tests, uploads with the right cache and content types, refuses if a `CLAUDE.md` is in the bucket,
updates the function when `site-fn.js` changed, and clears the cache.

Edit the headers policy: change `headers-policy.json`, then
`aws cloudfront update-response-headers-policy --id <id> --if-match <etag> --response-headers-policy-config file://infra/headers-policy.json`.
After any CSP change, load these pages in a browser and read the console: `/`, `/speaking` (map),
a Gist post, a YouTube-embed post, `/podcast`. The static check `check_csp.py` cannot see what a
script fetches at run time (it missed the Umami and Hugging Face redirect hosts once).

## Checks

- `node --test infra/test_site_fn.mjs` (routing function)
- `uvx --with requests pytest infra/test_sync_youtube_feed.py -q` (feed guard in `sync_youtube.py`)
- `uvx --with requests --with pillow pytest infra/test_substack_image_handler.py -q` (host allowlist in `substack_image_handler.py`)
- `python3 scripts/sync_podcast.py --selftest`
- `python3 -I infra/check_csp.py next-site/out`
- `python3 -I infra/gen_pages.py next-site/out` (rewrites the page list in `site-fn.js`)

## Analytics

Cloudflare Web Analytics, site `www.julien.org` (created 2026-11-26). The token is public and sits
in `next-site/src/lib/constants.ts` and in every page. Umami was removed from the pages, the layout
and the generators. The one-time migration script and the Apache `.htaccess` were deleted on
2026-11-28; both are in git history.

## Choices

- HSTS is `max-age=31536000` with no `includeSubDomains`: `erebor` and `teleport` may not be HTTPS only.
- The CSP has no `'unsafe-inline'` anywhere (Aikido flagged scripts, then styles, 2026-11-26). `externalize_inline.py`, the last step of `npm run build`, moves inline scripts and `<style>` blocks into content-hashed files under `/_next/static/inline/` and turns every `style="..."` attribute into a class. `deploy.sh` refuses to run if any inline code is left or the policy allows `unsafe-inline`.
- An unknown path such as `/nope` is a 301 to `/nope/` and then a 404 (GitHub Pages gave a 404 at once).
- Extensionless URLs under `/youtube/` and `/blog/legacy-posts-and-images/` (558 pages, files named `x.html`) are served from `x.html`, as GitHub Pages did. Pages have `.html` in their canonical URL and sitemap, so only old inbound links use the short form. Missing at first, found by a status check on the live crawl 2026-11-26. `test_site_fn.mjs` covers it; a name counts as a real file only with a known extension, because video titles contain dots (`MQTT.fx`, `2.0`).
- `archive/` is not deployed and still mentions Umami.

## DNS (zone moved from Squarespace to Route 53)

julien.org had DNSSEC on (DS 38282 at .org). Moving to an unsigned zone with the DS left in place
breaks resolution for validating resolvers, so the order is fixed:

1. DNSSEC off at Squarespace (done 2026-11-26 11:46Z).
2. Wait until the DS has left `.org` (`dig DS julien.org @a0.org.afilias-nst.info`) and then 1 hour for resolver caches.
3. Set the nameservers at Squarespace to the four Route 53 servers of the zone.
4. The ACM validation CNAMEs are already in the Route 53 zone; wait for the certificate to be ISSUED.
5. Attach `julien.org` and `www.julien.org` plus the certificate to the distribution; in Route 53 replace the apex A records and the `www` CNAME with alias records to the distribution.
6. Check headers on both hosts, mail (`dig MX`, send a test mail) and the other subdomains.
7. Enable DNSSEC signing in Route 53 (KMS key in us-east-1, key-signing key) and publish the new DS at Squarespace, as for solfird.ai.

### Done 2026-11-26 (log)

- 11:46Z DNSSEC off at Squarespace; DS gone from `.org` by 13:57Z; nameservers switched to Route 53 at 15:02Z.
- The first ACM certificate FAILED with `CAA_ERROR`: `www` was a CNAME to `juliensimon.github.io`, so the CA read GitHub's CAA list (no Amazon). Fix: `www` became A records to GitHub Pages for a few minutes, then a new certificate (`8ecea507-...`) was issued and attached.
- 15:33Z apex and `www` became alias A and AAAA records to the distribution. `teleport` was removed (Julien).
- Resolvers keep the old answers for their TTL (old zone: `www` CNAME 1 h, apex A 4 h). Until then those visitors still reach GitHub Pages, which keeps serving; do not shut Pages down yet.
- Check with `dig +short` or a real answer count, never `grep ' DS '` on a plain dig (it matches dig's own header line).

### Still open

- Enable DNSSEC in Route 53 and publish the new DS at Squarespace only after the old nameservers have left every cache (wait at least 24 h after 15:02Z), otherwise resolvers that still ask Google get an unsigned answer and fail validation.
- After that: remove the GitHub Pages deploy job, drop the Pages custom domain, and rescan in Aikido. Route 53 alias records have no TTL setting (fixed 60 s), so there is nothing to raise.

### Done 2026-11-27

- DS (key tag 9063, algorithm 13, digest type 2) published at Squarespace; at `.org` from 15:36Z; 1.1.1.1, 8.8.8.8 and 9.9.9.9 return `ad` with no SERVFAIL.
- The workflow now has one job (`deploy-s3`); the GitHub Pages jobs are gone. Pushes to master publish to S3 only.

### Done 2026-12-03

- CAA at the apex of the Route 53 zone: `0 issue "amazon.com"` (ACM for the site and `podcast`), `0 issue "letsencrypt.org"` (kept for `erebor` and any future subdomain on a Let's Encrypt host; `summit` and `blog` used it until they were removed the same day), `0 issuewild ";"`. `erebor` serves no certificate on port 443, so its issuer is unknown: if it ever needs a certificate from another CA, add that CA here first. DNSSEC still validated after the change.
- DMARC: `v=DMARC1; p=reject; rua=` the `security` mailbox at solfird.ai (`rua` was added first with `p=quarantine`; moved to `p=reject` the same day, once Resend was gone and the scripts that send as julien.org were confirmed to use the Gmail connector, so Google signs and aligns them). A report address in another domain needs an authorization record, `julien.org._report._dmarc.solfird.ai` TXT `v=DMARC1`, in the solfird.ai zone. SPF stays `~all`. Watch the first aggregate reports for a sender that fails; to roll back, set `p=quarantine` (TTL 1800).
- The first failed ACM certificate (`1cb5998c-...`, `CAA_ERROR`) was deleted.
- Removed 2026-12-03 (Julien): `blog.julien.org` (CNAME `juliensimon.github.io.`, TTL 3600; it served GitHub's generic `*.github.io` certificate, so browsers showed a name mismatch, and a stale copy of the site) and `summit.julien.org` (CNAME `dfc720e326fdd115.vercel-dns-017.com.`, TTL 1800; a live Vercel app with a login that redirected to `/schedule`). To restore either, create the CNAME with those values. Old inbound links to `blog.julien.org` (the legacy Blogger URLs that `next-site/scripts/generate-redirects.mjs` handles) now fail to resolve; if they matter, serve the name from the CloudFront distribution with a path-preserving 301 to `www.julien.org` (needs its own ACM certificate and a function change).
- Resend removed 2026-12-03 (Julien: "go"). Evidence it was dead: no email in the last 15 days, no mail from Resend in Gmail, both API keys last used 5 and 7 months earlier (one had full access), receiving never enabled. Done: both API keys and the `julien.org` domain deleted at Resend; DNS records `resend._domainkey` (TXT, a 1024-bit RSA key), `send` MX (`10 feedback-smtp.eu-west-1.amazonses.com.`) and `send` TXT (`v=spf1 include:amazonses.com ~all`) deleted from the zone, which went from 24 to 20 records. Restoring the DNS alone would not bring Resend back, because the signing key lived at Resend. The root SPF (`include:_spf.google.com ~all`), and the Google DKIM key (2048 bits) were not touched by this step.

### Verified 2026-11-26 16:41Z

Both hosts served by CloudFront with HSTS, CSP, nosniff and X-Frame-Options. Mail checked by a real send and receive test (SPF, DKIM, DMARC pass). The Cloudflare beacon posts to `cloudflareinsights.com/cdn-cgi/rum` and gets 204; no CSP violations in the browser console. The old zone gave `www` a 1 h cache lifetime and the apex 4 h, so a resolver may serve GitHub Pages until about 19:35Z.

### Inline code and the CSP (2026-11-26)

- The moved script is **synchronous**, not `defer`: Next.js closes its data stream when the page stops
  loading, and a deferred script arrives too late (every Next page then fails to hydrate, "Connection
  closed"). `test_externalize_inline.py` pins this.
- Tests: `python3 -I infra/test_externalize_inline.py`. Mutation-check any change to the module.
- Before changing the policy or the module, load the 35 Next pages in a browser and check that each one
  hydrates (React properties on the DOM) and that `securitypolicyviolation` events stay empty. A local
  server must decode `%5B` in paths (S3 does), or dynamic-route chunks 404 and hydration fails.
- Style classes weigh less than an inline style. The conversion was checked by comparing the computed
  value of every inline property, and the position of every element, before and after, on 154 pages.
- `img-src` is an explicit list of hosts; `check_csp.py` fails the deploy when a page uses another one.

### CI cannot publish the routing function (2026-11-27)

The CI role `julien-org-site-deploy` may only read the CloudFront function (`GetFunction`, `DescribeFunction`); `UpdateFunction` and `PublishFunction` were removed (Aikido: a compromised workflow could replace edge code for both hostnames). `deploy.sh` checks this in CI before it uploads anything: if `infra/site-fn.js` differs from the live function (a new page route), the job stops with a message. Then run `sh infra/deploy.sh` from a laptop with admin credentials and re-run the job. Local runs still update and publish the function. To undo, add the two actions back to the inline policy `deploy`.
