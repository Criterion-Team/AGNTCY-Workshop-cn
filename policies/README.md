# Policies

TBAC policy files for Lab 5 (WP 11, Vasan). They are generated from `policy.allow` in `interfaces/contract.yaml`, so the policy the Identity service enforces and the one `netops_common.enforce()` checks cannot drift apart.

Rules that never change:

- Default deny.
- `inventory` may not call `change_staging.stage_change` (safety test).
- `approve_change` and `reject_change` are human-only; no agent is granted them.
- A denied call returns a clear message naming the caller and the target.
