"""
Pangolin Integration API v1 client.

Usage::

    from pangolin_client import PangolinClient

    client = PangolinClient(
        base_url="https://api.pangolin.example.com/v1",
        api_key="pk_...",
    )

    defaults = client.pick_site_defaults("my-org")
    site = client.create_site("my-org", CreateSiteRequest(
        name="acme-dev",
        newt_id=defaults.newt_id,
        secret=defaults.secret,
        subnet=defaults.subnet,
        exit_node_id=defaults.exit_node_id,
    ))
"""

from __future__ import annotations

import base64
import json
from collections.abc import Iterable
from typing import Any

import httpx

from pangolin_client.exceptions import PangolinAPIError, PangolinAuthError, PangolinNotFoundError
from pangolin_client.models import (
    Blueprint,
    Client,
    ClientDefaults,
    CreateClientRequest,
    CreateDomainRequest,
    CreateResourceRequest,
    CreateRoleRequest,
    CreateSiteRequest,
    CreateSiteResourceRequest,
    CreateTargetRequest,
    Domain,
    OrgUser,
    Resource,
    Role,
    Site,
    SiteDefaults,
    SiteResource,
    Target,
    UpdateResourceRequest,
    UpdateSiteResourceRequest,
)


class PangolinClient:
    """
    Synchronous HTTP client for the Pangolin Integration API v1.
    """

    def __init__(self, base_url: str, api_key: str, timeout: float = 30.0) -> None:
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> PangolinClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = self._http.request(method, path, json=json_body, params=params)
        self._raise_for_status(response)
        if response.content:
            return response.json()
        return None

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.is_success:
            return
        try:
            body = response.json()
            message = body.get("message", response.text)
        except Exception:
            body = None
            message = response.text

        if response.status_code == 401 or response.status_code == 403:
            raise PangolinAuthError(response.status_code, message, body)
        if response.status_code == 404:
            raise PangolinNotFoundError(response.status_code, message, body)
        raise PangolinAPIError(response.status_code, message, body)

    # ------------------------------------------------------------------
    # Sites
    # ------------------------------------------------------------------

    def pick_site_defaults(self, org_id: str) -> SiteDefaults:
        """
        Return pre-generated credentials for a new site (newtId, secret, subnet,
        exitNodeId).
        """
        data = self._request("GET", f"/org/{org_id}/pick-site-defaults")
        return SiteDefaults.from_api(data["data"])

    def create_site(self, org_id: str, req: CreateSiteRequest) -> Site:
        """
        Create a new site in the organisation.
        """
        data = self._request("PUT", f"/org/{org_id}/site", json_body=req.to_api())
        return Site.from_api(data["data"])

    def get_site(self, site_id: int) -> Site:
        """
        Get a site by numeric siteId.
        """
        data = self._request("GET", f"/site/{site_id}")
        return Site.from_api(data["data"])

    def get_site_by_nice_id(self, org_id: str, nice_id: str) -> Site | None:
        """
        Get a site by its niceId, or None if not found.
        """
        try:
            data = self._request("GET", f"/org/{org_id}/site/{nice_id}")
            return Site.from_api(data["data"])
        except PangolinNotFoundError:
            return None

    def get_site_by_name(self, org_id: str, name: str) -> Site | None:
        """
        Find a site by its display name (linear scan of all sites), or None.
        """
        sites = self.list_sites(org_id)
        for site in sites:
            if site.name == name:
                return site
        return None

    def list_sites(self, org_id: str, page_size: int = 100, page: int = 1) -> list[Site]:
        """
        List all sites in the organisation.
        """
        data = self._request(
            "GET",
            f"/org/{org_id}/sites",
            params={"pageSize": page_size, "page": page},
        )
        return [Site.from_api(s) for s in data["data"]["sites"]]

    def delete_site(self, site_id: int) -> None:
        """
        Delete a site and all its associated data.
        """
        self._request("DELETE", f"/site/{site_id}")

    def ensure_site(self, org_id: str, name: str, nice_id: str) -> tuple[Site, bool]:
        """
        Get existing site by name, or create it.

        Returns (site, created).
        """
        existing = self.get_site_by_name(org_id, name)
        if existing is not None:
            return existing, False
        defaults = self.pick_site_defaults(org_id)
        site = self.create_site(
            org_id,
            CreateSiteRequest(
                name=name,
                newt_id=defaults.newt_id,
                secret=defaults.secret,
                subnet=defaults.subnet,
                exit_node_id=defaults.exit_node_id,
            ),
        )
        # The create response may not echo the secret/newtId; inject from defaults
        updates = {}
        if site.secret is None:
            updates["secret"] = defaults.secret
        if site.newt_id is None:
            updates["newt_id"] = defaults.newt_id
        if updates:
            site = site.model_copy(update=updates)
        return site, True

    # ------------------------------------------------------------------
    # Public Resources
    # ------------------------------------------------------------------

    def create_resource(self, org_id: str, req: CreateResourceRequest) -> Resource:
        """
        Create a public resource (HTTP/TCP/UDP proxy).
        """
        data = self._request("PUT", f"/org/{org_id}/resource", json_body=req.to_api())
        return Resource.from_api(data["data"])

    def get_resource(self, resource_id: int) -> Resource:
        """
        Get a resource by numeric resourceId.
        """
        data = self._request("GET", f"/resource/{resource_id}")
        return Resource.from_api(data["data"])

    def get_resource_by_nice_id(self, org_id: str, nice_id: str) -> Resource | None:
        """
        Get a resource by its niceId, or None if not found.
        """
        try:
            data = self._request("GET", f"/org/{org_id}/resource/{nice_id}")
            return Resource.from_api(data["data"])
        except PangolinNotFoundError:
            return None

    def list_resources(
        self,
        org_id: str,
        page_size: int = 100,
        page: int = 1,
    ) -> list[Resource]:
        """
        List all resources in the organisation.
        """
        data = self._request(
            "GET",
            f"/org/{org_id}/resources",
            params={"pageSize": page_size, "page": page},
        )
        return [Resource.from_api(r) for r in data["data"]["resources"]]

    def update_resource(self, resource_id: int, req: UpdateResourceRequest) -> Resource:
        """
        Partially update a resource (SSO, enabled).

        The Integration API has no auth field on ``PUT /org/{orgId}/resource``, so access
        controls are reconciled with this call after creation.
        """
        data = self._request("POST", f"/resource/{resource_id}", json_body=req.to_api())
        return Resource.from_api(data["data"])

    def set_resource_password(self, resource_id: int, password: str | None) -> None:
        """
        Set or remove the resource password.

        + password: plain password to hash on the server; ``None`` removes it.
        """
        self._request(
            "POST",
            f"/resource/{resource_id}/password",
            json_body={"password": password},
        )

    def list_resource_whitelist(self, resource_id: int) -> tuple[str, ...]:
        """
        Return the email whitelist of a resource, preserving the server's order.
        """
        data = self._request("GET", f"/resource/{resource_id}/whitelist")
        return tuple(item["email"] for item in data["data"]["whitelist"])

    def set_resource_whitelist(self, resource_id: int, emails: Iterable[str]) -> None:
        """
        Replace the resource email whitelist.

        Pangolin lowercases the addresses and validates exact or ``*@domain`` wildcard
        emails. An empty iterable clears the whitelist.
        """
        self._request(
            "POST",
            f"/resource/{resource_id}/whitelist",
            json_body={"emails": list(emails)},
        )

    def list_resource_roles(self, resource_id: int) -> tuple[Role, ...]:
        """
        Return the roles granted on a resource.
        """
        data = self._request("GET", f"/resource/{resource_id}/roles")
        return tuple(Role.from_api(role) for role in data["data"]["roles"])

    def add_role_to_resource(self, resource_id: int, role_id: int) -> None:
        """
        Add a role to a resource.
        """
        self._request(
            "POST",
            f"/resource/{resource_id}/roles/add",
            json_body={"roleId": role_id},
        )

    def remove_role_from_resource(self, resource_id: int, role_id: int) -> None:
        """
        Remove a role from a resource.
        """
        self._request(
            "POST",
            f"/resource/{resource_id}/roles/remove",
            json_body={"roleId": role_id},
        )

    def list_resource_users(self, resource_id: int) -> tuple[OrgUser, ...]:
        """
        Return the users granted on a resource.
        """
        data = self._request("GET", f"/resource/{resource_id}/users")
        return tuple(OrgUser.from_api(user) for user in data["data"]["users"])

    def add_user_to_resource(self, resource_id: int, user_id: str) -> None:
        """
        Add a user to a resource.
        """
        self._request(
            "POST",
            f"/resource/{resource_id}/users/add",
            json_body={"userId": user_id},
        )

    def remove_user_from_resource(self, resource_id: int, user_id: str) -> None:
        """
        Remove a user from a resource.
        """
        self._request(
            "POST",
            f"/resource/{resource_id}/users/remove",
            json_body={"userId": user_id},
        )

    def get_org_user_by_username(self, org_id: str, username: str) -> OrgUser | None:
        """
        Find an internal user in an organization by username.

        Returns ``None`` when the user is not a member of the organization.
        """
        try:
            data = self._request(
                "GET",
                f"/org/{org_id}/user-by-username",
                params={"username": username},
            )
        except PangolinNotFoundError:
            return None
        return OrgUser.from_api(data["data"])

    def delete_resource(self, resource_id: int) -> None:
        """
        Delete a resource.
        """
        self._request("DELETE", f"/resource/{resource_id}")

    def ensure_resource(
        self,
        org_id: str,
        req: CreateResourceRequest,
        nice_id: str,
    ) -> tuple[Resource, bool]:
        """
        Get existing resource by niceId, or create it.

        Returns (resource, created).
        """
        existing = self.get_resource_by_nice_id(org_id, nice_id)
        if existing is not None:
            return existing, False
        resource = self.create_resource(org_id, req)
        return resource, True

    # ------------------------------------------------------------------
    # Resource Targets
    # ------------------------------------------------------------------

    def create_target(self, resource_id: int, req: CreateTargetRequest) -> Target:
        """
        Add a backend target to a resource.
        """
        data = self._request("PUT", f"/resource/{resource_id}/target", json_body=req.to_api())
        return Target.from_api(data["data"])

    def list_targets(self, resource_id: int) -> list[Target]:
        """
        List all targets for a resource.
        """
        data = self._request("GET", f"/resource/{resource_id}/targets")
        return [Target.from_api(t) for t in data["data"]["targets"]]

    def delete_target(self, target_id: int) -> None:
        """
        Delete a target.
        """
        self._request("DELETE", f"/target/{target_id}")

    # ------------------------------------------------------------------
    # Domains
    # ------------------------------------------------------------------

    def create_domain(self, org_id: str, req: CreateDomainRequest) -> Domain:
        """
        Create a domain in the organisation.
        """
        data = self._request("PUT", f"/org/{org_id}/domain", json_body=req.to_api())
        return Domain.from_api({"domainId": data["data"]["domainId"], "baseDomain": req.base_domain, "type": req.type})

    def list_domains(self, org_id: str) -> list[Domain]:
        """
        List all domains in the organisation.
        """
        data = self._request("GET", f"/org/{org_id}/domains")
        return [Domain.from_api(d) for d in data["data"]["domains"]]

    def delete_domain(self, org_id: str, domain_id: str) -> None:
        """
        Delete a domain from the organisation.
        """
        self._request("DELETE", f"/org/{org_id}/domain/{domain_id}")

    def get_domain_by_base(self, org_id: str, base_domain: str) -> Domain | None:
        """
        Find a domain by its baseDomain, or None if not found.
        """
        for domain in self.list_domains(org_id):
            if domain.base_domain == base_domain:
                return domain
        return None

    def ensure_domain(self, org_id: str, base_domain: str, type: str = "wildcard") -> tuple[Domain, bool]:
        """
        Get existing domain by baseDomain, or create it.

        Returns (domain, created).
        """
        existing = self.get_domain_by_base(org_id, base_domain)
        if existing is not None:
            return existing, False
        domain = self.create_domain(org_id, CreateDomainRequest(base_domain=base_domain, type=type))
        return domain, True

    # ------------------------------------------------------------------
    # Blueprints
    # ------------------------------------------------------------------

    def apply_blueprint(self, org_id: str, blueprint: dict[str, Any]) -> dict[str, Any]:
        """
        Apply a blueprint dict to the organisation (encoded as base64 JSON internally).
        """
        encoded = base64.b64encode(json.dumps(blueprint).encode()).decode()
        return self._request(
            "PUT",
            f"/org/{org_id}/blueprint",
            json_body={"blueprint": encoded},
        )

    def apply_blueprint_yaml(self, org_id: str, blueprint_yaml: str) -> dict[str, Any]:
        """
        Apply a blueprint from a YAML string.
        """
        import yaml  # optional dep for this helper

        blueprint = yaml.safe_load(blueprint_yaml)
        return self.apply_blueprint(org_id, blueprint)

    def list_blueprints(self, org_id: str) -> list[Blueprint]:
        """
        List all blueprints for the organisation.
        """
        data = self._request("GET", f"/org/{org_id}/blueprints")
        return [Blueprint.from_api(b) for b in data["data"]["blueprints"]]

    def get_blueprint(self, org_id: str, blueprint_id: str) -> Blueprint:
        """
        Get a blueprint by ID.
        """
        data = self._request("GET", f"/org/{org_id}/blueprint/{blueprint_id}")
        return Blueprint.from_api(data["data"])

    # ------------------------------------------------------------------
    # Site Resources (ZTNA / private resources accessed via OLM clients)
    # ------------------------------------------------------------------

    def create_site_resource(self, org_id: str, req: CreateSiteResourceRequest) -> SiteResource:
        """
        Create a site resource (ZTNA private resource) in the organisation.
        """
        data = self._request("PUT", f"/org/{org_id}/site-resource", json_body=req.to_api())
        return SiteResource.from_api(data["data"])

    def get_site_resource(self, site_resource_id: int) -> SiteResource:
        """
        Get a site resource by numeric id.
        """
        data = self._request("GET", f"/site-resource/{site_resource_id}")
        return SiteResource.from_api(data["data"])

    def get_site_resource_by_nice_id(self, org_id: str, site_id: int, nice_id: str) -> SiteResource | None:
        """
        Get a site resource by ``niceId`` within a specific site, or None.

        Pangolin v1 has no dedicated lookup endpoint; we list and filter.
        """
        for sr in self.list_site_resources(org_id):
            if sr.nice_id != nice_id:
                continue
            if sr.site_ids and site_id in sr.site_ids:
                return sr
            if sr.site_id == site_id:
                return sr
        return None

    def get_site_resource_by_alias(self, org_id: str, alias: str) -> SiteResource | None:
        """
        Get a site resource by ``alias`` (globally unique in the org), or None.
        """
        for sr in self.list_site_resources(org_id):
            if sr.alias == alias:
                return sr
        return None

    def list_site_resources(self, org_id: str, page_size: int = 100, page: int = 1) -> list[SiteResource]:
        """
        List all site resources in the organisation.
        """
        data = self._request(
            "GET",
            f"/org/{org_id}/site-resources",
            params={"pageSize": page_size, "page": page},
        )
        return [SiteResource.from_api(r) for r in data["data"]["siteResources"]]

    def update_site_resource(self, site_resource_id: int, req: UpdateSiteResourceRequest) -> SiteResource:
        """
        Partial update of a site resource.
        """
        data = self._request("POST", f"/site-resource/{site_resource_id}", json_body=req.to_api())
        return SiteResource.from_api(data["data"])

    def delete_site_resource(self, site_resource_id: int) -> None:
        """
        Delete a site resource.
        """
        self._request("DELETE", f"/site-resource/{site_resource_id}")

    def ensure_site_resource(
        self, org_id: str, site_id: int, req: CreateSiteResourceRequest
    ) -> tuple[SiteResource, bool]:
        """
        Get an existing site resource by ``niceId`` (within ``site_id``) or create it.

        If the resource is not found by ``niceId`` but the requested ``alias`` is already
        in use by another (orphaned) site resource — typically left over after a parent
        site was deleted without cascading — that orphan is deleted before creating the
        new resource. Aliases are globally unique in Pangolin, so a stale orphan would
        otherwise produce an HTTP 409 forever.

        Returns ``(site_resource, created)``.
        """
        existing = self.get_site_resource_by_nice_id(org_id, site_id, req.nice_id)
        if existing is not None:
            return existing, False
        if req.alias:
            orphan = self.get_site_resource_by_alias(org_id, req.alias)
            if orphan is not None:
                self.delete_site_resource(orphan.site_resource_id)
        site_resource = self.create_site_resource(org_id, req)
        return site_resource, True

    def add_role_to_site_resource(self, site_resource_id: int, role_id: int) -> None:
        """
        Grant a role access to a site resource.
        """
        self._request(
            "POST",
            f"/site-resource/{site_resource_id}/roles/add",
            json_body={"roleId": role_id},
        )

    def ensure_role_on_site_resource(self, site_resource_id: int, role_id: int) -> bool:
        """
        Idempotent variant of :meth:`add_role_to_site_resource`.

        Returns ``True`` if the role was newly granted, ``False`` if it was already
        attached.
        """
        for role in self.list_site_resource_roles(site_resource_id):
            if role.role_id == role_id:
                return False
        self.add_role_to_site_resource(site_resource_id, role_id)
        return True

    def remove_role_from_site_resource(self, site_resource_id: int, role_id: int) -> None:
        """
        Revoke a role's access to a site resource.
        """
        self._request(
            "POST",
            f"/site-resource/{site_resource_id}/roles/remove",
            json_body={"roleId": role_id},
        )

    def list_site_resource_roles(self, site_resource_id: int) -> list[Role]:
        """
        List roles granted to a site resource.
        """
        data = self._request("GET", f"/site-resource/{site_resource_id}/roles")
        return [Role.from_api(r) for r in data["data"]["roles"]]

    def add_client_to_site_resource(self, site_resource_id: int, client_id: int) -> None:
        """
        Grant a machine client access to a site resource.
        """
        self._request(
            "POST",
            f"/site-resource/{site_resource_id}/clients/add",
            json_body={"clientId": client_id},
        )

    def ensure_client_on_site_resource(self, site_resource_id: int, client_id: int) -> bool:
        """
        Idempotent variant of :meth:`add_client_to_site_resource`.

        Returns ``True`` if the client was newly granted, ``False`` if it was already
        attached.
        """
        for c in self.list_site_resource_clients(site_resource_id):
            if c.client_id == client_id:
                return False
        self.add_client_to_site_resource(site_resource_id, client_id)
        return True

    def remove_client_from_site_resource(self, site_resource_id: int, client_id: int) -> None:
        """
        Revoke a machine client's access to a site resource.
        """
        self._request(
            "POST",
            f"/site-resource/{site_resource_id}/clients/remove",
            json_body={"clientId": client_id},
        )

    def list_site_resource_clients(self, site_resource_id: int) -> list[Client]:
        """
        List machine clients granted to a site resource.
        """
        data = self._request("GET", f"/site-resource/{site_resource_id}/clients")
        return [Client.from_api(c) for c in data["data"]["clients"]]

    def add_user_to_site_resource(self, site_resource_id: int, user_id: str) -> None:
        """
        Grant a user direct access to a site resource.
        """
        self._request(
            "POST",
            f"/site-resource/{site_resource_id}/users/add",
            json_body={"userId": user_id},
        )

    def remove_user_from_site_resource(self, site_resource_id: int, user_id: str) -> None:
        """
        Revoke a user's direct access to a site resource.
        """
        self._request(
            "POST",
            f"/site-resource/{site_resource_id}/users/remove",
            json_body={"userId": user_id},
        )

    # ------------------------------------------------------------------
    # Roles
    # ------------------------------------------------------------------

    def create_role(self, org_id: str, req: CreateRoleRequest) -> Role:
        """
        Create a new role in the organisation.
        """
        data = self._request("PUT", f"/org/{org_id}/role", json_body=req.to_api())
        return Role.from_api(data["data"])

    def get_role(self, role_id: int) -> Role:
        """
        Get a role by numeric id.
        """
        data = self._request("GET", f"/role/{role_id}")
        return Role.from_api(data["data"])

    def list_roles(self, org_id: str) -> list[Role]:
        """
        List all roles in the organisation.
        """
        data = self._request("GET", f"/org/{org_id}/roles")
        return [Role.from_api(r) for r in data["data"]["roles"]]

    def get_role_by_name(self, org_id: str, name: str) -> Role | None:
        """
        Find a role by its display name (linear scan), or None.
        """
        for role in self.list_roles(org_id):
            if role.name == name:
                return role
        return None

    def delete_role(self, role_id: int) -> None:
        """
        Delete a role.
        """
        self._request("DELETE", f"/role/{role_id}")

    def ensure_role(self, org_id: str, req: CreateRoleRequest) -> tuple[Role, bool]:
        """
        Get an existing role by name, or create it.

        Returns ``(role, created)``.
        """
        existing = self.get_role_by_name(org_id, req.name)
        if existing is not None:
            return existing, False
        role = self.create_role(org_id, req)
        return role, True

    # ------------------------------------------------------------------
    # Machine clients (OLM)
    # ------------------------------------------------------------------

    def pick_client_defaults(self, org_id: str) -> ClientDefaults:
        """
        Return pre-generated OLM credentials (olmId, olmSecret, subnet).
        """
        data = self._request("GET", f"/org/{org_id}/pick-client-defaults")
        return ClientDefaults.from_api(data["data"])

    def create_client(self, org_id: str, req: CreateClientRequest) -> Client:
        """
        Create a machine client (OLM) in the organisation.
        """
        data = self._request("PUT", f"/org/{org_id}/client", json_body=req.to_api())
        client = Client.from_api(data["data"])
        # API may not echo the secret/olm_id; inject from the request
        updates: dict[str, Any] = {}
        if client.secret is None:
            updates["secret"] = req.secret
        if client.olm_id is None:
            updates["olm_id"] = req.olm_id
        if updates:
            client = client.model_copy(update=updates)
        return client

    def get_client(self, client_id: int) -> Client:
        """
        Get a machine client by numeric id.
        """
        data = self._request("GET", f"/client/{client_id}")
        return Client.from_api(data["data"])

    def get_client_by_nice_id(self, org_id: str, nice_id: str) -> Client | None:
        """
        Get a machine client by its ``niceId``, or None if not found.
        """
        try:
            data = self._request("GET", f"/org/{org_id}/client/{nice_id}")
            return Client.from_api(data["data"])
        except PangolinNotFoundError:
            return None

    def list_clients(self, org_id: str, page_size: int = 100, page: int = 1) -> list[Client]:
        """
        List all machine clients in the organisation.
        """
        data = self._request(
            "GET",
            f"/org/{org_id}/clients",
            params={"pageSize": page_size, "page": page},
        )
        return [Client.from_api(c) for c in data["data"]["clients"]]

    def get_client_by_name(self, org_id: str, name: str) -> Client | None:
        """
        Find a machine client by its display name (linear scan), or None.
        """
        for c in self.list_clients(org_id):
            if c.name == name:
                return c
        return None

    def delete_client(self, client_id: int) -> None:
        """
        Delete a machine client.
        """
        self._request("DELETE", f"/client/{client_id}")

    def ensure_client(self, org_id: str, name: str) -> tuple[Client, bool]:
        """
        Get an existing machine client by name, or create it.

        On creation, OLM credentials are obtained via :meth:`pick_client_defaults`.
        Returns ``(client, created)``.
        """
        existing = self.get_client_by_name(org_id, name)
        if existing is not None:
            return existing, False
        defaults = self.pick_client_defaults(org_id)
        client = self.create_client(
            org_id,
            CreateClientRequest(
                name=name,
                olm_id=defaults.olm_id,
                secret=defaults.olm_secret,
                subnet=defaults.subnet,
            ),
        )
        return client, True
