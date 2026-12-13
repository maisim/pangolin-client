"""
Pydantic models for Pangolin Integration API v1.

Request models use snake_case and expose a ``to_api()`` method that returns the camelCase
dict expected by the API.

Response models parse camelCase API responses via ``from_api(data)``. Response schemas are
not documented in the OpenAPI spec, so field names are inferred from the request schemas
and common conventions. Adjust if the API returns different field names.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict

# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


class CreateSiteRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    type: str = "newt"  # "newt" | "wireguard" | "local"
    exit_node_id: int | None = None
    newt_id: str | None = None
    secret: str | None = None
    subnet: str | None = None
    address: str | None = None
    pub_key: str | None = None

    def to_api(self) -> dict[str, Any]:
        d: dict[str, Any] = {"name": self.name, "type": self.type}
        if self.exit_node_id is not None:
            d["exitNodeId"] = self.exit_node_id
        if self.newt_id is not None:
            d["newtId"] = self.newt_id
        if self.secret is not None:
            d["secret"] = self.secret
        if self.subnet is not None:
            d["subnet"] = self.subnet
        if self.address is not None:
            d["address"] = self.address
        if self.pub_key is not None:
            d["pubKey"] = self.pub_key
        return d


class CreateResourceRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    http: bool = True
    protocol: str = "tcp"
    domain_id: str
    subdomain: str | None = None
    sticky_session: bool = False
    post_auth_path: str | None = None

    def to_api(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "name": self.name,
            "http": self.http,
            "protocol": self.protocol,
            "domainId": self.domain_id,
        }
        if self.subdomain is not None:
            d["subdomain"] = self.subdomain
        if self.sticky_session:
            d["stickySession"] = self.sticky_session
        if self.post_auth_path is not None:
            d["postAuthPath"] = self.post_auth_path
        return d


class CreateTargetRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    site_id: int
    ip: str
    port: int
    method: str = "http"
    enabled: bool = True

    def to_api(self) -> dict[str, Any]:
        return {
            "siteId": self.site_id,
            "ip": self.ip,
            "port": self.port,
            "method": self.method,
        }


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class SiteDefaults(BaseModel):
    """
    Pre-requisite data returned by GET /org/{orgId}/pick-site-defaults.
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    newt_id: str
    secret: str
    subnet: str
    exit_node_id: int

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> SiteDefaults:
        return cls(
            newt_id=data["newtId"],
            secret=data["newtSecret"],
            subnet=data["subnet"],
            exit_node_id=data["exitNodeId"],
        )


class Site(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    site_id: int
    org_id: str = ""
    name: str
    type: str
    nice_id: str | None = None
    newt_id: str | None = None
    secret: str | None = None
    subnet: str | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Site:
        return cls(
            site_id=data["siteId"],
            org_id=data.get("orgId", ""),
            name=data["name"],
            type=data["type"],
            nice_id=data.get("niceId"),
            newt_id=data.get("newtId"),
            secret=data.get("secret"),
            subnet=data.get("subnet"),
        )


class Resource(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    resource_id: int
    org_id: str = ""
    name: str
    nice_id: str | None = None
    subdomain: str | None = None
    full_domain: str | None = None
    enabled: bool = True
    sso: bool = False
    password_id: int | None = None
    email_whitelist_enabled: bool = False

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Resource:
        return cls(
            resource_id=data["resourceId"],
            org_id=data.get("orgId", ""),
            name=data["name"],
            nice_id=data.get("niceId"),
            subdomain=data.get("subdomain"),
            full_domain=data.get("fullDomain"),
            enabled=data.get("enabled", True),
            sso=bool(data.get("sso") or False),
            password_id=data.get("passwordId"),
            email_whitelist_enabled=bool(data.get("emailWhitelistEnabled") or False),
        )


class UpdateResourceRequest(BaseModel):
    """
    Partial update body for ``POST /resource/{resourceId}``.

    + sso: require Pangolin SSO for the resource (``True``) or clear it
      (``False``).
    + enabled: enable or disable the resource.
    + email_whitelist_enabled: enable or disable the resource email
      whitelist policy. The whitelist entries can only be set while it is
      enabled.
    """

    model_config = ConfigDict(frozen=True)

    sso: bool | None = None
    enabled: bool | None = None
    email_whitelist_enabled: bool | None = None

    def to_api(self) -> dict[str, Any]:
        d: dict[str, Any] = {}
        if self.sso is not None:
            d["sso"] = self.sso
        if self.enabled is not None:
            d["enabled"] = self.enabled
        if self.email_whitelist_enabled is not None:
            d["emailWhitelistEnabled"] = self.email_whitelist_enabled
        return d


class Target(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    target_id: int
    resource_id: int
    site_id: int
    ip: str
    port: int
    method: str | None = None
    enabled: bool = True

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Target:
        return cls(
            target_id=data["targetId"],
            resource_id=data["resourceId"],
            site_id=data["siteId"],
            ip=data["ip"],
            port=data["port"],
            method=data.get("method"),
            enabled=data.get("enabled", True),
        )


class CreateDomainRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    base_domain: str
    type: str = "wildcard"

    def to_api(self) -> dict[str, Any]:
        return {"baseDomain": self.base_domain, "type": self.type}


class Domain(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    domain_id: str
    base_domain: str
    verified: bool = False
    type: str = "wildcard"

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Domain:
        return cls(
            domain_id=data["domainId"],
            base_domain=data["baseDomain"],
            verified=data.get("verified", False),
            type=data.get("type", "wildcard"),
        )


class Blueprint(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    blueprint_id: str
    org_id: str
    created_at: str | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Blueprint:
        return cls(
            blueprint_id=data["blueprintId"],
            org_id=data["orgId"],
            created_at=data.get("createdAt"),
        )


# ---------------------------------------------------------------------------
# Site Resources (ZTNA / private resources accessed via OLM clients)
# ---------------------------------------------------------------------------


class CreateSiteResourceRequest(BaseModel):
    """
    Request body for ``PUT /org/{orgId}/site-resource``.

    + name: human-readable name.
    + nice_id: stable slug used for idempotent lookups (``[a-zA-Z0-9-]+``).
    + mode: ``"host"`` (TCP/UDP forward to a single host), ``"cidr"`` (route a
      whole subnet), or ``"http"`` (HTTP proxy via OLM).
    + site_id: numeric Newt site id; ignored when ``site_ids`` is set.
    + site_ids: list of Newt sites for redundant routing.
    + destination: target host/IP reached from inside the Newt site (only for
      ``mode in ("host", "http")``).
    + destination_port: target TCP/UDP port (only for ``mode in ("host", "http")``).
    + alias: internal FQDN advertised to OLM clients (eg.
      ``ssh.test123.dev.acme.foundry.internal``). Optional for ``mode="cidr"``.
    + scheme: HTTP scheme (``"http"`` or ``"https"``) — only for ``mode="http"``.
    + ssl: enable SSL certificates issued by Pangolin — only for ``mode="http"``.
    + enabled: enable the resource (default: True).
    """

    model_config = ConfigDict(frozen=True)

    name: str
    nice_id: str
    mode: str  # "host" | "cidr" | "http"
    site_id: int | None = None
    site_ids: tuple[int, ...] | None = None
    destination: str | None = None
    destination_port: int | None = None
    alias: str | None = None
    scheme: str | None = None
    ssl: bool | None = None
    enabled: bool = True

    def to_api(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "name": self.name,
            "niceId": self.nice_id,
            "mode": self.mode,
            # Pangolin v1 requires these arrays even when empty (zod validator
            # rejects "undefined"). Assignments are added later via PUT
            # /site-resource/{id}/{role,client,user}.
            "userIds": [],
            "roleIds": [],
            "clientIds": [],
        }
        if self.site_id is not None:
            d["siteId"] = self.site_id
        if self.site_ids is not None:
            d["siteIds"] = list(self.site_ids)
        if self.destination is not None:
            d["destination"] = self.destination
        if self.destination_port is not None:
            d["destinationPort"] = self.destination_port
        if self.alias is not None:
            d["alias"] = self.alias
        if self.scheme is not None:
            d["scheme"] = self.scheme
        if self.ssl is not None:
            d["ssl"] = self.ssl
        return d


class UpdateSiteResourceRequest(BaseModel):
    """
    Partial update body for ``POST /site-resource/{siteResourceId}``.

    Same shape as :class:`CreateSiteResourceRequest` but every field is optional and
    ``nice_id``/``site_id`` may be omitted.
    """

    model_config = ConfigDict(frozen=True)

    name: str | None = None
    mode: str | None = None
    site_id: int | None = None
    site_ids: tuple[int, ...] | None = None
    destination: str | None = None
    destination_port: int | None = None
    alias: str | None = None
    scheme: str | None = None
    ssl: bool | None = None
    enabled: bool | None = None

    def to_api(self) -> dict[str, Any]:
        d: dict[str, Any] = {}
        if self.name is not None:
            d["name"] = self.name
        if self.mode is not None:
            d["mode"] = self.mode
        if self.site_id is not None:
            d["siteId"] = self.site_id
        if self.site_ids is not None:
            d["siteIds"] = list(self.site_ids)
        if self.destination is not None:
            d["destination"] = self.destination
        if self.destination_port is not None:
            d["destinationPort"] = self.destination_port
        if self.alias is not None:
            d["alias"] = self.alias
        if self.scheme is not None:
            d["scheme"] = self.scheme
        if self.ssl is not None:
            d["ssl"] = self.ssl
        return d


class SiteResource(BaseModel):
    """
    Site resource (ZTNA private resource) returned by the API.
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    site_resource_id: int
    org_id: str = ""
    site_id: int | None = None
    site_ids: tuple[int, ...] | None = None
    name: str
    nice_id: str | None = None
    mode: str | None = None
    destination: str | None = None
    destination_port: int | None = None
    alias: str | None = None
    enabled: bool = True

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> SiteResource:
        site_ids = data.get("siteIds")
        return cls(
            site_resource_id=data["siteResourceId"],
            org_id=data.get("orgId", ""),
            site_id=data.get("siteId"),
            site_ids=tuple(site_ids) if site_ids else None,
            name=data["name"],
            nice_id=data.get("niceId"),
            mode=data.get("mode"),
            destination=data.get("destination"),
            destination_port=data.get("destinationPort"),
            alias=data.get("alias"),
            enabled=data.get("enabled", True),
        )


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------


class CreateRoleRequest(BaseModel):
    """
    Request body for ``PUT /org/{orgId}/role``.

    + name: role name (required).
    + description: free-text description.
    + require_device_approval: gate access on per-device approval.
    + allow_ssh: enable SSH access for resources tagged with this role.
    + ssh_sudo_mode: ``"none"`` | ``"full"`` | ``"commands"``.
    + ssh_sudo_commands: allowlist when ``ssh_sudo_mode="commands"``.
    + ssh_create_home_dir: create ``/home/<user>`` on first login.
    + ssh_unix_groups: extra Unix groups to assign on the target.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    description: str | None = None
    require_device_approval: bool | None = None
    allow_ssh: bool | None = None
    ssh_sudo_mode: str | None = None
    ssh_sudo_commands: tuple[str, ...] | None = None
    ssh_create_home_dir: bool | None = None
    ssh_unix_groups: tuple[str, ...] | None = None

    def to_api(self) -> dict[str, Any]:
        d: dict[str, Any] = {"name": self.name}
        if self.description is not None:
            d["description"] = self.description
        if self.require_device_approval is not None:
            d["requireDeviceApproval"] = self.require_device_approval
        if self.allow_ssh is not None:
            d["allowSsh"] = self.allow_ssh
        if self.ssh_sudo_mode is not None:
            d["sshSudoMode"] = self.ssh_sudo_mode
        if self.ssh_sudo_commands is not None:
            d["sshSudoCommands"] = list(self.ssh_sudo_commands)
        if self.ssh_create_home_dir is not None:
            d["sshCreateHomeDir"] = self.ssh_create_home_dir
        if self.ssh_unix_groups is not None:
            d["sshUnixGroups"] = list(self.ssh_unix_groups)
        return d


class Role(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    role_id: int
    org_id: str = ""
    name: str
    description: str | None = None
    is_admin: bool | None = None
    allow_ssh: bool | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Role:
        return cls(
            role_id=data["roleId"],
            org_id=data.get("orgId", ""),
            name=data["name"],
            description=data.get("description"),
            is_admin=data.get("isAdmin"),
            allow_ssh=data.get("allowSsh"),
        )


class OrgUser(BaseModel):
    model_config = ConfigDict(frozen=True, extra="allow")

    user_id: str
    username: str
    email: str | None = None
    name: str | None = None
    type: str | None = None
    idp_id: int | None = None
    idp_name: str | None = None
    is_admin: bool | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> OrgUser:
        return cls(
            user_id=data["userId"],
            username=data["username"],
            email=data.get("email"),
            name=data.get("name"),
            type=data.get("type"),
            idp_id=data.get("idpId"),
            idp_name=data.get("idpName"),
            is_admin=data.get("isAdmin"),
        )


# ---------------------------------------------------------------------------
# Machine Clients (OLM)
# ---------------------------------------------------------------------------


class ClientDefaults(BaseModel):
    """
    Pre-generated credentials returned by ``GET /org/{orgId}/pick-client-defaults``.
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    olm_id: str
    olm_secret: str
    subnet: str

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> ClientDefaults:
        return cls(
            olm_id=data["olmId"],
            olm_secret=data["olmSecret"],
            subnet=data["subnet"],
        )


class CreateClientRequest(BaseModel):
    """
    Request body for ``PUT /org/{orgId}/client``.

    All fields required by the API. Use :meth:`PangolinClient.pick_client_defaults` to
    obtain ``olm_id``/``olm_secret``/``subnet``.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    olm_id: str
    secret: str
    subnet: str
    type: str = "olm"

    def to_api(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "olmId": self.olm_id,
            "secret": self.secret,
            "subnet": self.subnet,
            "type": self.type,
        }


class Client(BaseModel):
    """
    Machine client (OLM) record.
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    client_id: int
    org_id: str = ""
    name: str
    nice_id: str | None = None
    olm_id: str | None = None
    secret: str | None = None
    subnet: str | None = None
    type: str = "olm"

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Client:
        return cls(
            client_id=data["clientId"],
            org_id=data.get("orgId", ""),
            name=data["name"],
            nice_id=data.get("niceId"),
            olm_id=data.get("olmId"),
            secret=data.get("secret"),
            subnet=data.get("subnet"),
            type=data.get("type", "olm"),
        )
