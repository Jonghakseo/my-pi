# Sentry REST recipes (token reused from ~/.sentryclirc)

Base: `https://sentry.io/api/0` (SaaS). Header: `Authorization: Bearer <token>`.

```bash
TOKEN=$(grep -E '^token' ~/.sentryclirc | sed 's/.*= *//')
api() { curl -s -H "Authorization: Bearer $TOKEN" "https://sentry.io$1"; }
```

## Issue meta + daily timeseries

```bash
api "/api/0/organizations/<org>/issues/<ID>/" | python3 -c "
import sys,json,datetime
d=json.load(sys.stdin)
print({k:d.get(k) for k in['shortId','status','substatus','count','userCount','firstSeen','lastSeen','culprit']})
for ts,c in d.get('stats',{}).get('30d',[]):
    if c: print(datetime.datetime.fromtimestamp(ts,datetime.UTC).strftime('%Y-%m-%d'), int(c))
"
```

`stats` keys: `24h` (hourly) and `30d` (daily); each is `[[unix_ts, count], ...]`.

## Recent events with tags + extra

```bash
api "/api/0/organizations/<org>/issues/<ID>/events/?full=true&limit=100"
```

Useful per-event fields:
- `dateCreated`
- `tags` → list of `{key,value}`; look for `transaction`, `release`, `environment`, `level`, `errorType`
- `context.operationName` → GraphQL op name (frontend errorLink)
- `context.errorResponses` → JSON **string**; parse and read `[0].message` / `[0].extensions.code` / `[0].path`

Pipe to the bundled grouper:

```bash
api "/api/0/organizations/<org>/issues/<ID>/events/?full=true&limit=100" \
  | python3 ~/.pi/agent/skills/sentry-cli/scripts/event_signatures.py --match "Queue limit reached." --since 2026-06-28T05:00:00Z
```

## Project issue search (triage / find related signatures)

```bash
# statsPeriod valid values: '', '24h', '14d'
api "/api/0/projects/<org>/<project>/issues/?query=is%3Aunresolved&statsPeriod=14d&sort=freq&limit=15"
api "/api/0/projects/<org>/<project>/issues/?query=Queue+limit&statsPeriod=14d"
```

`sort`: `date` (last seen), `freq` (events), `new` (first seen), `priority`.
`query` uses Sentry search syntax (URL-encode spaces as `+` or `%20`).

## Deploy-verification pattern

1. Last occurrence of target signature:
   `events/?full=true&limit=100` → `event_signatures.py --match "<msg>"` → note last ts (UTC).
2. Deploy/merge time:
   `git show -s --format=%cI <merge-sha>` (convert KST→UTC if needed).
3. Compare: target last-occurrence should predate the deploy and stay at 0 after.
4. Confounder check: search the **backend** project for timeout/connection signatures
   (`connect ETIMEDOUT`, `UNAVAILABLE`, acquire timeout) appearing AFTER deploy — to ensure
   the load didn't just change form.
5. Generic bucket caveat: one Sentry issue can group multiple root causes
   (different `operationName` / message). Judge per-signature, recommend fingerprint split.

## Common pitfalls

- `{"detail":"Invalid stats_period..."}` → use only `''`, `24h`, `14d` on the issues endpoint.
- Empty `tags`/`context` → you forgot `full=true`.
- Frontend `release` tag won't change after a backend-only deploy; don't use it to infer backend rollout.
