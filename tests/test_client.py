"""
Unit tests for PangolinClient using respx to mock HTTP calls.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from pangolin_client import PangolinAuthError, PangolinClient
from pangolin_client.models import (
    CreateClientRequest,
    CreateResourceRequest,
    CreateRoleRequest,
    CreateSiteRequest,
    CreateSiteResourceRequest,
    CreateTargetRequest,
    UpdateResourceRequest,
)

BASE_URL = "https://api.pangolin.example.com/v1"
API_KEY = "pk_test"

SITE_DEFAULTS = {
    "data": {
        "newtId": "newt-abc123",
        "newtSecret": "secret-xyz",
        "subnet": "100.89.0.0/24",
        "exitNodeId": 1,
    }
}

SITE_RESPONSE = {
    "data": {
        "siteId": 42,
        "orgId": "my-org",
        "name": "acme-dev",
        "type": "newt",
        "niceId": "acme-dev",
        "newtId": "newt-abc123",
        "secret": "secret-xyz",
        "subnet": "100.89.0.0/24",
    }
}

RESOURCE_RESPONSE = {
    "data": {
        "resourceId": 7,
        "orgId": "my-org",
        "name": "Acme Odoo",
        "niceId": "acme-odoo",
        "subdomain": "acme-dev",
        "fullDomain": "acme-dev.odoo.example.com",
        "enabled": True,
        "sso": False,
        "passwordId": None,
        "emailWhitelistEnabled": False,
    }
}

TARGET_RESPONSE = {
    "data": {
        "targetId": 99,
        "resourceId": 7,
        "siteId": 42,
        "ip": "odoo",
        "port": 8069,
        "method": "http",
        "enabled": True,
    }
}


@pytest.fixture
def client():
    return PangolinClient(base_url=BASE_URL, api_key=API_KEY)


# ---------------------------------------------------------------------------
# Sites
# ---------------------------------------------------------------------------


@respx.mock
def test_pick_site_defaults(client):
    respx.get(f"{BASE_URL}/org/my-org/pick-site-defaults").mock(return_value=httpx.Response(200, json=SITE_DEFAULTS))
    defaults = client.pick_site_defaults("my-org")
    assert defaults.newt_id == "newt-abc123"
    assert defaults.secret == "secret-xyz"
    assert defaults.subnet == "100.89.0.0/24"
    assert defaults.exit_node_id == 1


@respx.mock
def test_create_site(client):
    respx.put(f"{BASE_URL}/org/my-org/site").mock(return_value=httpx.Response(200, json=SITE_RESPONSE))
    site = client.create_site(
        "my-org",
        CreateSiteRequest(
            name="acme-dev",
            newt_id="newt-abc123",
            secret="secret-xyz",
            subnet="100.89.0.0/24",
            exit_node_id=1,
        ),
    )
    assert site.site_id == 42
    assert site.name == "acme-dev"
    assert site.newt_id == "newt-abc123"


@respx.mock
def test_get_site_by_nice_id(client):
    respx.get(f"{BASE_URL}/org/my-org/site/acme-dev").mock(return_value=httpx.Response(200, json=SITE_RESPONSE))
    site = client.get_site_by_nice_id("my-org", "acme-dev")
    assert site is not None
    assert site.site_id == 42


@respx.mock
def test_get_site_by_nice_id_not_found(client):
    respx.get(f"{BASE_URL}/org/my-org/site/missing").mock(
        return_value=httpx.Response(404, json={"message": "Not found"})
    )
    site = client.get_site_by_nice_id("my-org", "missing")
    assert site is None


@respx.mock
def test_list_sites(client):
    respx.get(f"{BASE_URL}/org/my-org/sites").mock(
        return_value=httpx.Response(200, json={"data": {"sites": [SITE_RESPONSE["data"]]}})
    )
    sites = client.list_sites("my-org")
    assert len(sites) == 1
    assert sites[0].site_id == 42


@respx.mock
def test_delete_site(client):
    respx.delete(f"{BASE_URL}/site/42").mock(return_value=httpx.Response(200, json={}))
    client.delete_site(42)  # should not raise


@respx.mock
def test_ensure_site_creates_when_missing(client):
    respx.get(f"{BASE_URL}/org/my-org/sites").mock(return_value=httpx.Response(200, json={"data": {"sites": []}}))
    respx.get(f"{BASE_URL}/org/my-org/pick-site-defaults").mock(return_value=httpx.Response(200, json=SITE_DEFAULTS))
    respx.put(f"{BASE_URL}/org/my-org/site").mock(return_value=httpx.Response(200, json=SITE_RESPONSE))
    site, created = client.ensure_site("my-org", "acme-dev", "acme-dev")
    assert created is True
    assert site.site_id == 42


@respx.mock
def test_ensure_site_returns_existing(client):
    respx.get(f"{BASE_URL}/org/my-org/sites").mock(
        return_value=httpx.Response(200, json={"data": {"sites": [SITE_RESPONSE["data"]]}})
    )
    site, created = client.ensure_site("my-org", "acme-dev", "acme-dev")
    assert created is False
    assert site.site_id == 42


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------


@respx.mock
def test_create_resource(client):
    respx.put(f"{BASE_URL}/org/my-org/resource").mock(return_value=httpx.Response(200, json=RESOURCE_RESPONSE))
    resource = client.create_resource(
        "my-org",
        CreateResourceRequest(name="Acme Odoo", domain_id="dom-123", subdomain="acme-dev"),
    )
    assert resource.resource_id == 7
    assert resource.full_domain == "acme-dev.odoo.example.com"


@respx.mock
def test_get_resource_by_nice_id(client):
    respx.get(f"{BASE_URL}/org/my-org/resource/acme-odoo").mock(
        return_value=httpx.Response(200, json=RESOURCE_RESPONSE)
    )
    resource = client.get_resource_by_nice_id("my-org", "acme-odoo")
    assert resource is not None
    assert resource.resource_id == 7


@respx.mock
def test_get_resource_by_nice_id_not_found(client):
    respx.get(f"{BASE_URL}/org/my-org/resource/missing").mock(
        return_value=httpx.Response(404, json={"message": "Not found"})
    )
    resource = client.get_resource_by_nice_id("my-org", "missing")
    assert resource is None


@respx.mock
def test_list_resources(client):
    respx.get(f"{BASE_URL}/org/my-org/resources").mock(
        return_value=httpx.Response(200, json={"data": {"resources": [RESOURCE_RESPONSE["data"]]}})
    )
    resources = client.list_resources("my-org")
    assert len(resources) == 1
    assert resources[0].resource_id == 7
    assert resources[0].sso is False
    assert resources[0].password_id is None
    assert resources[0].email_whitelist_enabled is False


@respx.mock
def test_list_resources_parses_password_id(client):
    data = {**RESOURCE_RESPONSE["data"], "passwordId": 3}
    respx.get(f"{BASE_URL}/org/my-org/resources").mock(
        return_value=httpx.Response(200, json={"data": {"resources": [data]}})
    )
    resources = client.list_resources("my-org")
    assert resources[0].password_id == 3


@respx.mock
def test_list_resources_parses_email_whitelist_enabled(client):
    data = {**RESOURCE_RESPONSE["data"], "emailWhitelistEnabled": True}
    respx.get(f"{BASE_URL}/org/my-org/resources").mock(
        return_value=httpx.Response(200, json={"data": {"resources": [data]}})
    )
    resources = client.list_resources("my-org")
    assert resources[0].email_whitelist_enabled is True


@respx.mock
def test_list_resources_treats_null_sso_as_false(client):
    data = {**RESOURCE_RESPONSE["data"], "sso": None}
    respx.get(f"{BASE_URL}/org/my-org/resources").mock(
        return_value=httpx.Response(200, json={"data": {"resources": [data]}})
    )
    resources = client.list_resources("my-org")
    assert resources[0].sso is False


@respx.mock
def test_update_resource(client):
    updated = {**RESOURCE_RESPONSE["data"], "sso": True}
    respx.post(f"{BASE_URL}/resource/7").mock(return_value=httpx.Response(200, json={"data": updated}))
    resource = client.update_resource(7, UpdateResourceRequest(sso=True))
    assert resource.resource_id == 7
    assert resource.sso is True


@respx.mock
def test_set_resource_password(client):
    route = respx.post(f"{BASE_URL}/resource/7/password").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    client.set_resource_password(7, "s3cret")
    assert json.loads(route.calls.last.request.content) == {"password": "s3cret"}  # pragma: allowlist secret


@respx.mock
def test_remove_resource_password(client):
    route = respx.post(f"{BASE_URL}/resource/7/password").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    client.set_resource_password(7, None)
    assert json.loads(route.calls.last.request.content) == {"password": None}


@respx.mock
def test_list_resource_whitelist(client):
    respx.get(f"{BASE_URL}/resource/7/whitelist").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "whitelist": [
                        {"email": "alice@example.com"},
                        {"email": "*@acme.example"},
                    ]
                }
            },
        )
    )
    emails = client.list_resource_whitelist(7)
    assert emails == ("alice@example.com", "*@acme.example")


@respx.mock
def test_set_resource_whitelist(client):
    route = respx.post(f"{BASE_URL}/resource/7/whitelist").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    client.set_resource_whitelist(7, ["alice@example.com", "*@acme.example"])
    assert json.loads(route.calls.last.request.content) == {"emails": ["alice@example.com", "*@acme.example"]}


@respx.mock
def test_list_resource_roles(client):
    respx.get(f"{BASE_URL}/resource/7/roles").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "roles": [
                        {"roleId": 5, "name": "acme-dev", "isAdmin": False},
                        {"roleId": 6, "name": "acme-admin", "isAdmin": True},
                    ]
                }
            },
        )
    )
    roles = client.list_resource_roles(7)
    assert [role.name for role in roles] == ["acme-dev", "acme-admin"]
    assert roles[0].role_id == 5


@respx.mock
def test_add_and_remove_resource_role(client):
    add_route = respx.post(f"{BASE_URL}/resource/7/roles/add").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    remove_route = respx.post(f"{BASE_URL}/resource/7/roles/remove").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    client.add_role_to_resource(7, 5)
    client.remove_role_from_resource(7, 5)
    assert json.loads(add_route.calls.last.request.content) == {"roleId": 5}
    assert json.loads(remove_route.calls.last.request.content) == {"roleId": 5}


@respx.mock
def test_list_resource_users(client):
    respx.get(f"{BASE_URL}/resource/7/users").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "users": [
                        {
                            "userId": "u1",
                            "username": "alice",
                            "email": "alice@example.com",
                            "type": "internal",
                        }
                    ]
                }
            },
        )
    )
    users = client.list_resource_users(7)
    assert users[0].user_id == "u1"
    assert users[0].username == "alice"


@respx.mock
def test_add_and_remove_resource_user(client):
    add_route = respx.post(f"{BASE_URL}/resource/7/users/add").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    remove_route = respx.post(f"{BASE_URL}/resource/7/users/remove").mock(
        return_value=httpx.Response(200, json={"data": {}, "success": True})
    )
    client.add_user_to_resource(7, "u1")
    client.remove_user_from_resource(7, "u1")
    assert json.loads(add_route.calls.last.request.content) == {"userId": "u1"}
    assert json.loads(remove_route.calls.last.request.content) == {"userId": "u1"}


@respx.mock
def test_get_org_user_by_username(client):
    respx.get(f"{BASE_URL}/org/my-org/user-by-username").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "userId": "u1",
                    "username": "alice",
                    "email": "alice@example.com",
                    "type": "internal",
                }
            },
        )
    )
    user = client.get_org_user_by_username("my-org", "alice")
    assert user is not None
    assert user.user_id == "u1"


@respx.mock
def test_get_org_user_by_username_not_found(client):
    respx.get(f"{BASE_URL}/org/my-org/user-by-username").mock(
        return_value=httpx.Response(404, json={"message": "Not found"})
    )
    assert client.get_org_user_by_username("my-org", "missing") is None


# ---------------------------------------------------------------------------
# Targets
# ---------------------------------------------------------------------------


@respx.mock
def test_create_target(client):
    respx.put(f"{BASE_URL}/resource/7/target").mock(return_value=httpx.Response(200, json=TARGET_RESPONSE))
    target = client.create_target(7, CreateTargetRequest(site_id=42, ip="odoo", port=8069))
    assert target.target_id == 99
    assert target.ip == "odoo"
    assert target.port == 8069


@respx.mock
def test_list_targets(client):
    respx.get(f"{BASE_URL}/resource/7/targets").mock(
        return_value=httpx.Response(200, json={"data": {"targets": [TARGET_RESPONSE["data"]]}})
    )
    targets = client.list_targets(7)
    assert len(targets) == 1
    assert targets[0].target_id == 99


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


@respx.mock
def test_auth_error(client):
    respx.get(f"{BASE_URL}/org/my-org/sites").mock(return_value=httpx.Response(401, json={"message": "Unauthorized"}))
    with pytest.raises(PangolinAuthError) as excinfo:
        client.list_sites("my-org")
    assert excinfo.value.status_code == 401


@respx.mock
def test_api_error_message(client):
    from pangolin_client.exceptions import PangolinAPIError

    respx.put(f"{BASE_URL}/org/my-org/site").mock(
        return_value=httpx.Response(422, json={"message": "Validation failed"})
    )
    with pytest.raises(PangolinAPIError) as excinfo:
        client.create_site("my-org", CreateSiteRequest(name="bad"))
    assert "422" in str(excinfo.value)


# ---------------------------------------------------------------------------
# Request body serialisation
# ---------------------------------------------------------------------------


def test_create_site_request_to_api():
    req = CreateSiteRequest(
        name="test",
        newt_id="n123",
        secret="s456",
        subnet="10.0.0.0/24",
        exit_node_id=1,
    )
    d = req.to_api()
    assert d["newtId"] == "n123"
    assert d["secret"] == "s456"
    assert d["exitNodeId"] == 1
    assert d["type"] == "newt"


def test_create_resource_request_to_api():
    req = CreateResourceRequest(name="Odoo", domain_id="dom-1", subdomain="odoo")
    d = req.to_api()
    assert d["domainId"] == "dom-1"
    assert d["subdomain"] == "odoo"
    assert d["http"] is True


def test_update_resource_request_to_api():
    assert UpdateResourceRequest(sso=True).to_api() == {"sso": True}
    assert UpdateResourceRequest(sso=False).to_api() == {"sso": False}
    assert UpdateResourceRequest(email_whitelist_enabled=True).to_api() == {"emailWhitelistEnabled": True}
    assert UpdateResourceRequest().to_api() == {}


def test_create_target_request_to_api():
    req = CreateTargetRequest(site_id=1, ip="odoo", port=8069)
    d = req.to_api()
    assert d["siteId"] == 1
    assert d["ip"] == "odoo"
    assert d["port"] == 8069
    assert d["method"] == "http"


# ---------------------------------------------------------------------------
# Blueprint
# ---------------------------------------------------------------------------


@respx.mock
def test_apply_blueprint(client):
    respx.put(f"{BASE_URL}/org/my-org/blueprint").mock(
        return_value=httpx.Response(200, json={"data": {"blueprintId": "bp-1"}})
    )
    result = client.apply_blueprint("my-org", {"public-resources": {}})
    # Just verify no exception raised and request was made
    assert result is not None


# ---------------------------------------------------------------------------
# Site Resources / Roles / Machine Clients
# ---------------------------------------------------------------------------


SITE_RESOURCE_RESPONSE = {
    "data": {
        "siteResourceId": 5,
        "orgId": "my-org",
        "siteId": 42,
        "name": "acme-dev-test123-ssh",
        "niceId": "acme-dev-test123-ssh",
        "mode": "host",
        "destination": "10.0.0.5",
        "destinationPort": 22,
        "alias": "ssh.test123.dev.acme.foundry.internal",
        "enabled": True,
    }
}

ROLE_RESPONSE = {
    "data": {
        "roleId": 99,
        "orgId": "my-org",
        "name": "acme-dev",
        "description": "Dev role",
        "isAdmin": False,
        "allowSsh": True,
    }
}

CLIENT_DEFAULTS = {
    "data": {
        "olmId": "olm-abc",
        "olmSecret": "shh",  # pragma: allowlist secret
        "subnet": "100.90.0.1",
    }
}

CLIENT_RESPONSE = {
    "data": {
        "clientId": 7,
        "orgId": "my-org",
        "name": "gitlab-acme-dev",
        "niceId": "gitlab-acme-dev",
        "olmId": "olm-abc",
        "secret": "shh",  # pragma: allowlist secret
        "subnet": "100.90.0.1",
        "type": "olm",
    }
}


@respx.mock
def test_create_site_resource(client):
    respx.put(f"{BASE_URL}/org/my-org/site-resource").mock(
        return_value=httpx.Response(200, json=SITE_RESOURCE_RESPONSE)
    )
    sr = client.create_site_resource(
        "my-org",
        CreateSiteResourceRequest(
            name="acme-dev-test123-ssh",
            nice_id="acme-dev-test123-ssh",
            mode="host",
            site_id=42,
            destination="10.0.0.5",
            destination_port=22,
            alias="ssh.test123.dev.acme.foundry.internal",
        ),
    )
    assert sr.site_resource_id == 5
    assert sr.alias == "ssh.test123.dev.acme.foundry.internal"


@respx.mock
def test_get_site_resource_by_nice_id(client):
    respx.get(f"{BASE_URL}/org/my-org/site-resources").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "siteResources": [
                        {**SITE_RESOURCE_RESPONSE["data"], "siteIds": [42]},
                    ]
                }
            },
        )
    )
    sr = client.get_site_resource_by_nice_id("my-org", 42, "acme-dev-test123-ssh")
    assert sr is not None
    assert sr.site_resource_id == 5


@respx.mock
def test_get_site_resource_by_nice_id_not_found(client):
    respx.get(f"{BASE_URL}/org/my-org/site-resources").mock(
        return_value=httpx.Response(200, json={"data": {"siteResources": []}})
    )
    assert client.get_site_resource_by_nice_id("my-org", 42, "missing") is None


@respx.mock
def test_list_site_resources(client):
    respx.get(f"{BASE_URL}/org/my-org/site-resources").mock(
        return_value=httpx.Response(200, json={"data": {"siteResources": [SITE_RESOURCE_RESPONSE["data"]]}})
    )
    items = client.list_site_resources("my-org")
    assert len(items) == 1


@respx.mock
def test_delete_site_resource(client):
    respx.delete(f"{BASE_URL}/site-resource/5").mock(return_value=httpx.Response(200, json={}))
    client.delete_site_resource(5)


@respx.mock
def test_ensure_site_resource_creates(client):
    respx.get(f"{BASE_URL}/org/my-org/site-resources").mock(
        return_value=httpx.Response(200, json={"data": {"siteResources": []}})
    )
    respx.put(f"{BASE_URL}/org/my-org/site-resource").mock(
        return_value=httpx.Response(200, json=SITE_RESOURCE_RESPONSE)
    )
    sr, created = client.ensure_site_resource(
        "my-org",
        42,
        CreateSiteResourceRequest(
            name="acme-dev-test123-ssh",
            nice_id="acme-dev-test123-ssh",
            mode="host",
            site_id=42,
            destination="10.0.0.5",
            destination_port=22,
        ),
    )
    assert created is True
    assert sr.site_resource_id == 5


@respx.mock
def test_ensure_site_resource_returns_existing(client):
    respx.get(f"{BASE_URL}/org/my-org/site-resources").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "siteResources": [
                        {**SITE_RESOURCE_RESPONSE["data"], "siteIds": [42]},
                    ]
                }
            },
        )
    )
    sr, created = client.ensure_site_resource(
        "my-org",
        42,
        CreateSiteResourceRequest(
            name="acme-dev-test123-ssh",
            nice_id="acme-dev-test123-ssh",
            mode="host",
            site_id=42,
        ),
    )
    assert created is False
    assert sr.site_resource_id == 5


@respx.mock
def test_add_role_to_site_resource(client):
    route = respx.post(f"{BASE_URL}/site-resource/5/roles/add").mock(return_value=httpx.Response(200, json={}))
    client.add_role_to_site_resource(5, 99)
    assert route.called
    import json as _json

    assert _json.loads(route.calls.last.request.content) == {"roleId": 99}


@respx.mock
def test_add_client_to_site_resource(client):
    route = respx.post(f"{BASE_URL}/site-resource/5/clients/add").mock(return_value=httpx.Response(200, json={}))
    client.add_client_to_site_resource(5, 7)
    assert route.called


@respx.mock
def test_create_role(client):
    respx.put(f"{BASE_URL}/org/my-org/role").mock(return_value=httpx.Response(200, json=ROLE_RESPONSE))
    role = client.create_role(
        "my-org",
        CreateRoleRequest(name="acme-dev", description="Dev role", allow_ssh=True),
    )
    assert role.role_id == 99


@respx.mock
def test_ensure_role_creates(client):
    respx.get(f"{BASE_URL}/org/my-org/roles").mock(return_value=httpx.Response(200, json={"data": {"roles": []}}))
    respx.put(f"{BASE_URL}/org/my-org/role").mock(return_value=httpx.Response(200, json=ROLE_RESPONSE))
    role, created = client.ensure_role("my-org", CreateRoleRequest(name="acme-dev", allow_ssh=True))
    assert created is True


@respx.mock
def test_ensure_role_returns_existing(client):
    respx.get(f"{BASE_URL}/org/my-org/roles").mock(
        return_value=httpx.Response(200, json={"data": {"roles": [ROLE_RESPONSE["data"]]}})
    )
    role, created = client.ensure_role("my-org", CreateRoleRequest(name="acme-dev", allow_ssh=True))
    assert created is False
    assert role.role_id == 99


@respx.mock
def test_pick_client_defaults(client):
    respx.get(f"{BASE_URL}/org/my-org/pick-client-defaults").mock(
        return_value=httpx.Response(200, json=CLIENT_DEFAULTS)
    )
    defaults = client.pick_client_defaults("my-org")
    assert defaults.olm_id == "olm-abc"
    assert defaults.olm_secret == "shh"  # pragma: allowlist secret


@respx.mock
def test_create_client(client):
    respx.put(f"{BASE_URL}/org/my-org/client").mock(return_value=httpx.Response(200, json=CLIENT_RESPONSE))
    c = client.create_client(
        "my-org",
        CreateClientRequest(
            name="gitlab-acme-dev",
            olm_id="olm-abc",
            secret="shh",  # pragma: allowlist secret
            subnet="100.90.0.1",
        ),
    )
    assert c.client_id == 7


@respx.mock
def test_ensure_client_creates(client):
    respx.get(f"{BASE_URL}/org/my-org/clients").mock(return_value=httpx.Response(200, json={"data": {"clients": []}}))
    respx.get(f"{BASE_URL}/org/my-org/pick-client-defaults").mock(
        return_value=httpx.Response(200, json=CLIENT_DEFAULTS)
    )
    respx.put(f"{BASE_URL}/org/my-org/client").mock(return_value=httpx.Response(200, json=CLIENT_RESPONSE))
    c, created = client.ensure_client("my-org", "gitlab-acme-dev")
    assert created is True


@respx.mock
def test_ensure_client_returns_existing(client):
    respx.get(f"{BASE_URL}/org/my-org/clients").mock(
        return_value=httpx.Response(200, json={"data": {"clients": [CLIENT_RESPONSE["data"]]}})
    )
    c, created = client.ensure_client("my-org", "gitlab-acme-dev")
    assert created is False
    assert c.client_id == 7


@respx.mock
def test_ensure_site_resource_deletes_alias_orphan(client):
    """
    Orphaned site-resource (parent site deleted, alias still bound) is deleted before re-
    creating with the same alias on a new site.
    """
    orphan = {
        **SITE_RESOURCE_RESPONSE["data"],
        "siteResourceId": 999,
        "siteId": 7,
        "siteIds": [7],
        "niceId": "different-nice-id",
        "alias": "ssh.test123.dev.acme.foundry.internal",
    }
    respx.get(f"{BASE_URL}/org/my-org/site-resources").mock(
        return_value=httpx.Response(200, json={"data": {"siteResources": [orphan]}})
    )
    delete_route = respx.delete(f"{BASE_URL}/site-resource/999").mock(return_value=httpx.Response(200, json={}))
    respx.put(f"{BASE_URL}/org/my-org/site-resource").mock(
        return_value=httpx.Response(200, json=SITE_RESOURCE_RESPONSE)
    )
    sr, created = client.ensure_site_resource(
        "my-org",
        42,
        CreateSiteResourceRequest(
            name="acme-dev-test123-ssh",
            nice_id="acme-dev-test123-ssh",
            mode="host",
            site_id=42,
            destination="10.0.0.5",
            destination_port=22,
            alias="ssh.test123.dev.acme.foundry.internal",
        ),
    )
    assert created is True
    assert sr.site_resource_id == 5
    assert delete_route.called
