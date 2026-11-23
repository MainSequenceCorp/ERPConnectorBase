# Local verification of Base 0.1.0

On 2026-11-23, GoogleConnector and BankingConnectors consumed the same Python wheel and npm tarball in separate checkouts. The Python wheel rebuilt byte-for-byte from Base with the command in the README. The packaged Python and web sources matched their Base sources. Each consumer's lockfiles matched the SHA-256 or npm integrity digest of its artifacts.

| Artifact | SHA-256 |
| --- | --- |
| `erp_connector_base-0.1.0-py3-none-any.whl` | `74d290bb37e7b4e85d1d09caeae49f9cb03daad322847fc37d2085df251d73e6` |
| `dev-mainsequence-erp-connector-base-0.1.0.tgz` | `6a0a2acb016570403383f6bfb7980fd0b1571af95a50fe11044531d42f3de25f` |

## Results

| Scope | Observed locally |
| --- | --- |
| Base | 16 Python and 2 Node tests passed. |
| Providers | 19 Google tests, 6 Banking tests, and 3 Distyra adapter tests passed. Both connector sites built after separate locked installs. |
| ERP | 22 connector catalog tests passed. The ERP build, user-guide checks, and strict API documentation build passed. |
| Cross-repository workflows | Both Google and Banking HTTP integration tests passed with real local ERP and connector services. Google used protocol fixtures. Banking used synthetic statements. |
| Embedded configuration | The same built ERP host launched each built connector. The browser checks covered origin validation, denied launches, reads from the connector's paired API, and cleanup when the installation was switched off. |

Before mutation testing, the workbench runtime reported local mode, ready SQLite, and the configured DataSource `b51f7302-3572-519b-afef-d4ff6beb0726`. The two HTTP suites create private SQLite catalogs under their temporary directories and verify their own DataSource before writes. Hosted publication and real provider accounts are outside this verification.

## Reproduce the checks

Use the root README for the Base suites. In each connector checkout, run `.venv/bin/python -m unittest discover -s tests`. In Banking also run `.venv/bin/python -m unittest discover -s providers/distyra/tests`.

For the HTTP suites, prepare the local ERP API and both concrete checkouts. Set `CRM_LIVE_CONTACTS_CONNECTOR_PROJECT` and `ERP_BANKING_CONNECTOR_PROJECT` to their respective checkout roots. Run this command in the ERP API checkout using its verified local environment.

```sh
python -m pytest -q \
  tests/erp/crm/integration/test_google_contacts_connector_live_local.py \
  tests/erp/finance/test_banking_pilot_live.py
```

The embedded host check lives in the ERP frontend at `tests/application/connector-modal-host.browser.mjs`. Run it once per connector with the same ERP build, the matching connector build, release UID, local backend, and scenario fixture.
