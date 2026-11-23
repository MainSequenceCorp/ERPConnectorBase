"""Provider-specific fields extend the common v1 manifest."""


def connector_manifest(connector_key: str, capabilities: dict, **extensions) -> dict:
    return {
        **extensions,
        "connector_key": connector_key,
        "contract_version": "erp.connector@v1",
        "capabilities": capabilities,
    }
