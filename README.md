# pangolin-client

> **⚠️ ALPHA RELEASE**: This project is currently in the **Alpha** stage. The API, operation arguments, and features are subject to change at any time without backward compatibility. Do not use in production environments.

> **Packaging status**: this repository is the source of truth and is public. Install the latest
> release from PyPI; while the project is alpha, pin the version you use.

Python client library and CLI for the [Pangolin Integration API](https://docs.pangolin.net/manage/integration-api) v1.

[![CI](https://github.com/maisim/pangolin-client/actions/workflows/python-publish.yml/badge.svg)](https://github.com/maisim/pangolin-client/actions/workflows/python-publish.yml)
[![PyPI](https://img.shields.io/pypi/v/pangolin-client)](https://pypi.org/project/pangolin-client/)
[![Python versions](https://img.shields.io/pypi/pyversions/pangolin-client)](https://pypi.org/project/pangolin-client/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Features

- Full synchronous HTTP client (`PangolinClient`) backed by [httpx](https://www.python-httpx.org/)
- Pydantic v2 models for all request/response payloads
- Idempotent helpers (`ensure_site`, `ensure_resource`) safe to call in CI/CD pipelines
- Typer CLI (`pangolin`) for shell scripts and automation
- Zero dependency on pyinfra — usable standalone in any Python project

## Installation

```bash
pip install pangolin-client
# or with uv
uv add pangolin-client
```

Requires Python 3.11 or newer, below 4.0.

## Configuration

All commands and the client accept configuration via environment variables or explicit arguments:

| Variable           | Description                                          |
| ------------------ | ---------------------------------------------------- |
| `PANGOLIN_API_URL` | Base URL, e.g. `https://api.pangolin.example.com/v1` |
| `PANGOLIN_API_KEY` | Bearer token / API key                               |
| `PANGOLIN_ORG_ID`  | Default organisation ID                              |

## Python API

```python
from pangolin_client import (
    PangolinClient,
    CreateResourceRequest,
    CreateSiteRequest,
    CreateTargetRequest,
    UpdateResourceRequest,
)

with PangolinClient(base_url="https://api.pangolin.example.com/v1", api_key="<your-api-key>") as client:
    # Create a Newt site — credentials are auto-generated
    site, created = client.ensure_site("my-org", name="acme-dev", nice_id="acme-dev")
    print(f"Site {site.site_id}, newt_id={site.newt_id}, created={created}")

    # Create a public HTTP resource
    resource, created = client.ensure_resource(
        "my-org",
        CreateResourceRequest(name="Acme Odoo", domain_id="dom-123", subdomain="acme-dev"),
        nice_id="acme-odoo",
    )

    # Require Pangolin SSO (the create endpoint has no auth field)
    client.update_resource(resource.resource_id, UpdateResourceRequest(sso=True))

    # Or set a resource password (the value is hashed by Pangolin)
    client.set_resource_password(resource.resource_id, "<resource-password>")

    # Or restrict access to an email whitelist (enable the policy first)
    client.update_resource(resource.resource_id, UpdateResourceRequest(email_whitelist_enabled=True))
    client.set_resource_whitelist(resource.resource_id, ["alice@example.com"])

    # Or grant an organization role on the resource
    client.add_role_to_resource(resource.resource_id, role_id=5)

    # Add a backend target pointing to the Odoo container inside the Newt tunnel
    target = client.create_target(
        resource.resource_id,
        CreateTargetRequest(site_id=site.site_id, ip="odoo", port=8069),
    )

    # Or apply a full blueprint at once
    with open("build/pangolin/blueprint.yaml") as f:
        client.apply_blueprint_yaml("my-org", f.read())
```

### Error handling

```python
from pangolin_client import PangolinAPIError, PangolinNotFoundError, PangolinAuthError

try:
    site = client.get_site_by_nice_id("my-org", "acme-dev")
except PangolinAuthError:
    print("Invalid API key")
except PangolinNotFoundError:
    print("Site does not exist")
except PangolinAPIError as e:
    print(f"API error {e.status_code}: {e.message}")
```

## CLI

This CLI automates the **Pangolin Integration API**. It installs the command `pangolin-api`,
not `pangolin`: the official [Pangolin CLI](https://docs.pangolin.net/manage/clients/platforms/cli)
([source](https://github.com/fosrl/cli)) is the network client
that connects machines to Pangolin (`pangolin login`, `pangolin up`, services, companion mode).
Both can be used together: create the machine-client credentials with
`pangolin-api client ensure`, then connect with the official client.

```
Usage: pangolin-api [OPTIONS] COMMAND [ARGS]...

Commands:
  site           Manage sites (Newt tunnels)
  resource       Manage public resources
  target         Manage resource targets
  blueprint      Manage blueprints
  domain         Manage domains
  site-resource  Manage ZTNA site resources
  role           Manage access roles
  client         Manage machine clients (OLM)
```

### Sites

```bash
# List all sites
pangolin-api site list

# Create a site (auto-generates Newt credentials)
pangolin-api site create --name acme-dev

# Get or create by niceId (idempotent — safe to call repeatedly)
pangolin-api site ensure --name acme-dev --nice-id acme-dev

# Get a site by niceId
pangolin-api site get --nice-id acme-dev

# Delete a site
pangolin-api site delete 42 --yes
```

### Resources

```bash
pangolin-api resource list
pangolin-api resource create --name "Acme Odoo" --domain dom-123 --subdomain acme-dev
pangolin-api resource get --nice-id acme-odoo
pangolin-api resource delete 7 --yes
```

### Targets

```bash
# Add a backend target to a resource
pangolin-api target create --resource 7 --site 42 --ip odoo --port 8069

# List targets for a resource
pangolin-api target list 7
```

### Blueprints

```bash
# Apply a YAML or JSON blueprint
pangolin-api blueprint apply --file build/pangolin/blueprint.yaml
pangolin-api blueprint list
```

### Domains

```bash
pangolin-api domain list
```

### Site resources

```bash
pangolin-api site-resource list

# Expose an SSH endpoint through the site
pangolin-api site-resource ensure --name "Odoo SSH" --nice-id acme-odoo-ssh --site 42 \
    --destination odoo --destination-port 22 --alias ssh.acme.foundry.internal

pangolin-api site-resource get --alias ssh.acme.foundry.internal
```

### Roles

```bash
pangolin-api role ensure --name acme-dev --allow-ssh --ssh-sudo-mode commands \
    --ssh-sudo-command "systemctl restart odoo"
```

### Machine clients

```bash
pangolin-api client ensure --name gitlab-acme-dev
```

## GitLab CI/CD

```yaml
variables:
  PANGOLIN_API_URL: https://api.pangolin.example.com/v1
  PANGOLIN_ORG_ID: my-org

configure-pangolin:
  stage: deploy
  image: python:3.12-slim
  script:
    - pip install pangolin-client
    - pangolin-api site ensure --name "$CI_ENVIRONMENT_SLUG" --nice-id "$INSTANCE_NAME"
    - pangolin-api blueprint apply -f build/pangolin/blueprint.yaml
  variables:
    PANGOLIN_API_KEY: $PANGOLIN_API_KEY # secret CI variable

teardown-pangolin:
  stage: cleanup
  when: manual
  script:
    - pip install pangolin-client
    - SITE_ID=$(pangolin-api site get --nice-id "$INSTANCE_NAME" | python3 -c "import sys,json; print(json.load(sys.stdin)['site_id'])")
    - pangolin-api site delete "$SITE_ID" --yes
  variables:
    PANGOLIN_API_KEY: $PANGOLIN_API_KEY
```

## Development

```bash
uv sync --group dev
uv run pytest tests/ -v
uv run prek run --all-files
```

## Note on response schemas

The Pangolin OpenAPI spec (`/v1/openapi.json`) documents request body schemas thoroughly but declares
all response bodies as `"properties": {}`. Response models in this library are therefore inferred from
the API's domain logic and may need minor field-name adjustments if the API returns unexpected keys.

## License

MIT — see [LICENSE](LICENSE).
