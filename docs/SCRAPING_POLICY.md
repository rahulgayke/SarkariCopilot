# SarkariCopilot Scraping & Public-Data Policy

## Purpose
SarkariCopilot indexes public government recruitment information so candidates can search official postings and evaluate eligibility. It is not an official government service.

## Non-negotiable rules
1. Only retrieve information intentionally published for public access.
2. Never bypass authentication, CAPTCHAs, access controls, anti-bot measures, or paywalls.
3. Review each source's robots.txt, terms/conditions, copyright/public-data notices, and technical behavior before enabling a connector.
4. A source YAML must remain `enabled: false` until `legal_review.status: approved` is recorded.
5. Use conservative defaults: one concurrent request and a multi-second delay unless a source explicitly supports more.
6. Cache/archive retrieved public notifications so repeated candidate queries do not create repeated load on source infrastructure.
7. Prefer official APIs/feeds/download endpoints when explicitly available over HTML scraping.
8. Preserve the official source URL and show it with every factual job/eligibility answer.
9. Do not modify an official notification. Parsed/extracted fields must always be traceable back to the source document.
10. Stop a connector if the source changes in a way that creates ambiguity, repeated errors, or access-control concerns.

## Candidate data
Candidate profile data is voluntarily supplied by registered users for eligibility matching. It must never be scraped from third-party sources. Store only fields needed for product functionality, keep credentials separate from the eligibility profile, hash passwords with a modern password hash, and do not expose profile information across users.

## Source approval checklist
Before changing a source to `approved` + `enabled`:
- record the date of review;
- inspect robots.txt;
- inspect terms/conditions and relevant public-data notices;
- identify the exact public listing/document endpoints;
- document request rate and concurrency;
- manually test a small number of requests;
- confirm no login/private candidate data is involved;
- record known restrictions in the YAML notes.

This policy is an engineering guardrail, not legal advice. If a source's permission is unclear, keep it disabled.
