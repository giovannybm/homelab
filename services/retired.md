# Retired services

Activepieces and Beszel are no longer deployed from `main`. Their namespaces and the following resources were kept for recovery:

| Namespace | PVC | Application Secret |
|---|---|---|
| `activepieces` | `activepieces-data` | `activepieces-credentials` |
| `beszel` | `beszel-data` | `beszel-credentials` |

Don't delete the namespaces or PVCs if you need to recover the data. The previous manifests, including SOPS-encrypted secrets, are in commit `3934c2b`. If you restore Beszel, reactivate or reconfigure its client in ZITADEL, restore its ACME target, and reinstall the ARM64 agent only if you need node metrics. To restore Activepieces, keep its original encryption keys and PostgreSQL credentials.
