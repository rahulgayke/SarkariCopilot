# MVP Source Register

Milestone 1 narrows the initial geography to Maharashtra + Central Government sources, while preserving the config-driven design from the implementation plan.

| Key | Scope | Official base | Initial role | Status |
|---|---|---|---|---|
| `mpsc` | Maharashtra | https://mpsc.gov.in/ | Maharashtra PSC notifications | Legal review pending; connector disabled |
| `upsc` | Central | https://www.upsc.gov.in/ | Central examinations/recruitment advertisements | Legal review pending; connector disabled |
| `ssc` | Central | https://ssc.gov.in/ | High-volume central recruitment notices | Legal review pending; connector disabled |
| `ncs` | Central | https://ncs.gov.in/ | Government-job discovery source | Legal review pending; connector disabled |
| `employment_news` | Central | https://employmentnews.gov.in/ | Official employment-news/job highlights | Legal review pending; connector disabled |

## Why these five
They cover the requested Maharashtra-first state scope plus a representative set of Central sources from the original plan. The implementation begins with one connector at a time in Milestone 2 rather than attempting all five simultaneously.

## First connector recommendation
Start with UPSC for the first end-to-end connector because its official site exposes clear Recruitment/Advertisements navigation and notification documents. MPSC should follow once its JavaScript-backed listing behavior is mapped reliably.
