# Platform

Everything the agents run on. Owner: Engineer A.

| Service | WP | Notes |
| :-- | :-- | :-- |
| coffeeAGNTCY | 1 | Pinned commit; used in Lab 1 only |
| SLIM node | 2 | v3.0.x; one node shared by all pairs, per-pair namespaces |
| Directory peers | 4 | v1.9.2 on two peers; Lab 3 publishes on peer 1, searches from peer 2 |
| OASF schema server | 3, 4 | Schema 1.1.0 for record validation |
| Identity service | 10 | Owned by Vasan; badges for agents and both MCP servers |
| OTel collector | 15 | Exports to Splunk indexes `agentops` and `sdwan`; redacts secrets |

`compose.yaml` is a placeholder until WP 2 and WP 4 pin images in `versions.yaml`. Fill the image variables in `.env`, then `make up`.

Acceptance for WP 1: a clean workstation goes from clone to Corto and Lungo answering the sample prompts in under 10 minutes.
