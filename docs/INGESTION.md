# Ingestion Architecture

## Boundary
Milestone 2 is intentionally responsible only for **discovering and preserving official source material**. It does not interpret age limits, qualifications or eligibility. That separation allows extraction models to be changed or re-evaluated against immutable source artifacts.

## Flow
```text
Source YAML
   │
   ├─ manual legal-review gate
   │
   └─ connector factory
        │
        ├─ PoliteHttpClient
        │    ├─ allowed-host enforcement
        │    ├─ robots.txt check
        │    ├─ rate limit
        │    └─ retry/backoff
        │
        ├─ BaseScraper
        │    ├─ GenericHtmlScraper
        │    └─ UpscRecruitmentScraper
        │
        └─ DiscoveryBatch
             ├─ listing snapshots ──> content-addressed raw archive
             └─ discovered items
                    │
                    ├─ ingestion_items (deduplicated staging)
                    └─ document fetch ──> raw_artifacts + archive
```

## Database responsibilities

### `ingestion_runs`
One row per attempted source run. Stores counts/status/error summaries so later source-health dashboards do not have to infer success from application logs.

### `ingestion_items`
Stable discovery identity for a public notification before LLM/structured extraction. A source-specific external ID is preferred; otherwise the document/detail URL drives the discovery hash.

### `raw_artifacts`
Provenance record for each archived version of a listing/document. The database points to the immutable file under `data/raw`; the archive filename itself is the content SHA-256.

## Idempotency
- discovery: unique `(source_id, discovery_hash)`;
- artifacts: unique `(source_id, canonical_url, content_sha256)`;
- storage: identical bytes map to the same hash filename;
- when ETag or Last-Modified exists, later runs issue conditional requests.

A corrected document published at the same URL can therefore create a new artifact version without destroying the old one.

## Security / crawl hygiene
- source configs are disabled by default;
- manual source legal review is a hard run prerequisite;
- only configured hostnames may be requested;
- redirects are revalidated against the same allow-list;
- robots directives are checked at runtime;
- concurrency/delay/retries/size limit are source-configurable;
- raw responses never include candidate/private data because connectors target only documented public source pages.

## Adding a table-style source
Use `connector: generic_html` and selectors such as:

```yaml
scrape:
  connector: generic_html
  listing_url: https://example.gov.in/jobs
  item_selector: table.jobs tbody tr
  title_selector: td.subject
  document_link_selector: td.file a
  pagination_selector: a.next
  external_id_regex: '(?P<id>ADV-\\d+/\\d{4})'
```

If the public page requires an API call, JavaScript request signature or other source-specific behavior, implement a small custom scraper behind `BaseScraper` rather than embedding source hacks in the generic parser.
