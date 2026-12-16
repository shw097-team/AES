# Discovery response-shape fixtures (2026-12-16)

These fixtures reproduce the *shape* of real keyless-index responses observed on
2026-12-16, with all hosts and result text replaced by synthetic
`*.example.test` values. No real search result, tracking token or session value
is stored here.

- `ddg-lite-public-doctype.html`: DuckDuckGo Lite result page shape. Starts with
  an HTML 4.01 `PUBLIC` doctype and contains `uddg=` redirect links. Captured
  live from `lite.duckduckgo.com/lite/?q=MCP%20latest%20specification` with the
  bridge User-Agent: HTTP 200, 10 result links.
- `ddg-html-bot-challenge.html`: `html.duckduckgo.com` anomaly/challenge shape
  with no result links. Captured live with the same User-Agent: HTTP 202,
  0 result links.
- `bing-rss-empty.xml`: Bing RSS response shape observed with an empty channel
  (HTTP 200, zero `<item>` elements), which is why Bing RSS was not selected as
  the discovery endpoint.

The bridge allows a `PUBLIC` HTML doctype only for discovery fetches; evidence
snapshots fetched by `fetch` still reject any `PUBLIC`/`SYSTEM` doctype or
`<!ENTITY>` declaration.
