"""
CLI for the Pangolin Integration API.

Configuration via environment variables:
  PANGOLIN_API_URL   Base URL (e.g. https://api.pangolin.example.com/v1)
  PANGOLIN_API_KEY   Bearer token / API key
  PANGOLIN_ORG_ID    Default organisation ID

Usage examples:
  pangolin-api site list
  pangolin-api site create --name acme-dev --nice-id acme-dev
  pangolin-api site get --nice-id acme-dev
  pangolin-api site delete 42

  pangolin-api resource list
  pangolin-api resource create --name "Acme Odoo" --domain my-domain --subdomain acme-dev
  pangolin-api resource get --nice-id acme-dev-odoo
  pangolin-api resource delete 7

  pangolin-api target create --resource 7 --site 42 --ip odoo --port 8069

  pangolin-api blueprint apply --file blueprint.yaml
  pangolin-api blueprint apply --file blueprint.json

  pangolin-api domain list

  pangolin-api site-resource list
  pangolin-api site-resource ensure --name "Odoo SSH" --nice-id acme-odoo-ssh --site 42 \
      --destination odoo --destination-port 22 --alias ssh.acme.foundry.internal
  pangolin-api site-resource get --alias ssh.acme.foundry.internal
  pangolin-api role ensure --name acme-dev --allow-ssh --ssh-sudo-mode commands \
      --ssh-sudo-command "systemctl restart odoo"
  pangolin-api client ensure --name gitlab-acme-dev
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated

import typer

from pangolin_client.client import PangolinClient
from pangolin_client.exceptions import PangolinAPIError
from pangolin_client.models import (
    CreateClientRequest,
    CreateResourceRequest,
    CreateRoleRequest,
    CreateSiteRequest,
    CreateSiteResourceRequest,
    CreateTargetRequest,
)

app = typer.Typer(
    name="pangolin-api",
    help="Pangolin Integration API CLI",
    no_args_is_help=True,
)
site_app = typer.Typer(help="Manage sites (Newt tunnels)", no_args_is_help=True)
resource_app = typer.Typer(help="Manage public resources", no_args_is_help=True)
target_app = typer.Typer(help="Manage resource targets", no_args_is_help=True)
blueprint_app = typer.Typer(help="Manage blueprints", no_args_is_help=True)
domain_app = typer.Typer(help="Manage domains", no_args_is_help=True)
site_resource_app = typer.Typer(help="Manage ZTNA site resources", no_args_is_help=True)
role_app = typer.Typer(help="Manage access roles", no_args_is_help=True)
client_app = typer.Typer(help="Manage machine clients (OLM)", no_args_is_help=True)

app.add_typer(site_app, name="site")
app.add_typer(resource_app, name="resource")
app.add_typer(target_app, name="target")
app.add_typer(blueprint_app, name="blueprint")
app.add_typer(domain_app, name="domain")
app.add_typer(site_resource_app, name="site-resource")
app.add_typer(role_app, name="role")
app.add_typer(client_app, name="client")


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _env(name: str, flag: str | None) -> str:
    """
    Return flag value, or environment variable, or abort.
    """
    value = flag or os.environ.get(name)
    if not value:
        typer.echo(f"Error: {name} is required (set --{name.lower().replace('_', '-')} or ${name})", err=True)
        raise typer.Exit(1)
    return value


def _client(api_url: str | None = None, api_key: str | None = None) -> PangolinClient:
    url = _env("PANGOLIN_API_URL", api_url)
    key = _env("PANGOLIN_API_KEY", api_key)
    return PangolinClient(base_url=url, api_key=key)


def _org(org_id: str | None) -> str:
    return _env("PANGOLIN_ORG_ID", org_id)


def _print_json(obj: object) -> None:
    if hasattr(obj, "model_dump"):
        typer.echo(json.dumps(obj.model_dump(), indent=2))
    elif isinstance(obj, list):
        typer.echo(json.dumps([x.model_dump() if hasattr(x, "model_dump") else x for x in obj], indent=2))
    else:
        typer.echo(json.dumps(obj, indent=2))


def _handle_error(exc: PangolinAPIError) -> None:
    typer.echo(f"API error {exc.status_code}: {exc.message}", err=True)
    raise typer.Exit(1)


# Common options as module-level aliases

ApiUrlOpt = Annotated[str | None, typer.Option("--api-url", envvar="PANGOLIN_API_URL", help="API base URL")]
ApiKeyOpt = Annotated[str | None, typer.Option("--api-key", envvar="PANGOLIN_API_KEY", help="API key / bearer token")]
OrgOpt = Annotated[str | None, typer.Option("--org", envvar="PANGOLIN_ORG_ID", help="Organisation ID")]


# ---------------------------------------------------------------------------
# Site commands
# ---------------------------------------------------------------------------


@site_app.command("list")
def site_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List all sites in the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            sites = client.list_sites(_org(org))
            _print_json(sites)
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_app.command("create")
def site_create(
    name: Annotated[str, typer.Option("--name", help="Site display name")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Create a new Newt site (credentials are auto-generated).
    """
    with _client(api_url, api_key) as client:
        try:
            org_id = _org(org)
            defaults = client.pick_site_defaults(org_id)
            site = client.create_site(
                org_id,
                CreateSiteRequest(
                    name=name,
                    newt_id=defaults.newt_id,
                    secret=defaults.secret,
                    subnet=defaults.subnet,
                    exit_node_id=defaults.exit_node_id,
                ),
            )
            _print_json(site)
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_app.command("ensure")
def site_ensure(
    name: Annotated[str, typer.Option("--name", help="Site display name")],
    nice_id: Annotated[str, typer.Option("--nice-id", help="Readable site ID (unique per org)")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get or create a site by niceId (idempotent).
    """
    with _client(api_url, api_key) as client:
        try:
            site, created = client.ensure_site(_org(org), name, nice_id)
            data = site.model_dump()
            data["_created"] = created
            typer.echo(json.dumps(data, indent=2))
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_app.command("get")
def site_get(
    nice_id: Annotated[str, typer.Option("--nice-id", help="Readable site ID")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get a site by niceId.
    """
    with _client(api_url, api_key) as client:
        try:
            site = client.get_site_by_nice_id(_org(org), nice_id)
            if site is None:
                typer.echo(f"Site '{nice_id}' not found", err=True)
                raise typer.Exit(1)
            _print_json(site)
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_app.command("delete")
def site_delete(
    site_id: Annotated[int, typer.Argument(help="Numeric site ID")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Delete a site and all its data.
    """
    if not yes:
        typer.confirm(f"Delete site {site_id} and all its data?", abort=True)
    with _client(api_url, api_key) as client:
        try:
            client.delete_site(site_id)
            typer.echo(f"Site {site_id} deleted.")
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Resource commands
# ---------------------------------------------------------------------------


@resource_app.command("list")
def resource_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List all resources in the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            resources = client.list_resources(_org(org))
            _print_json(resources)
        except PangolinAPIError as exc:
            _handle_error(exc)


@resource_app.command("create")
def resource_create(
    name: Annotated[str, typer.Option("--name", help="Resource display name")],
    domain: Annotated[str, typer.Option("--domain", help="Domain ID")],
    subdomain: Annotated[str | None, typer.Option("--subdomain", help="Subdomain")] = None,
    protocol: Annotated[str, typer.Option("--protocol", help="Protocol: tcp or udp")] = "tcp",
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Create a new HTTP public resource.
    """
    with _client(api_url, api_key) as client:
        try:
            resource = client.create_resource(
                _org(org),
                CreateResourceRequest(
                    name=name,
                    domain_id=domain,
                    subdomain=subdomain,
                    protocol=protocol,
                ),
            )
            _print_json(resource)
        except PangolinAPIError as exc:
            _handle_error(exc)


@resource_app.command("get")
def resource_get(
    nice_id: Annotated[str, typer.Option("--nice-id", help="Readable resource ID")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get a resource by niceId.
    """
    with _client(api_url, api_key) as client:
        try:
            resource = client.get_resource_by_nice_id(_org(org), nice_id)
            if resource is None:
                typer.echo(f"Resource '{nice_id}' not found", err=True)
                raise typer.Exit(1)
            _print_json(resource)
        except PangolinAPIError as exc:
            _handle_error(exc)


@resource_app.command("delete")
def resource_delete(
    resource_id: Annotated[int, typer.Argument(help="Numeric resource ID")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Delete a resource.
    """
    if not yes:
        typer.confirm(f"Delete resource {resource_id}?", abort=True)
    with _client(api_url, api_key) as client:
        try:
            client.delete_resource(resource_id)
            typer.echo(f"Resource {resource_id} deleted.")
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Target commands
# ---------------------------------------------------------------------------


@target_app.command("create")
def target_create(
    resource_id: Annotated[int, typer.Option("--resource", help="Numeric resource ID")],
    site_id: Annotated[int, typer.Option("--site", help="Numeric site ID")],
    ip: Annotated[str, typer.Option("--ip", help="Backend hostname or IP")],
    port: Annotated[int, typer.Option("--port", help="Backend port")],
    method: Annotated[str, typer.Option("--method", help="HTTP method hint")] = "http",
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Add a backend target to a resource.
    """
    with _client(api_url, api_key) as client:
        try:
            target = client.create_target(
                resource_id,
                CreateTargetRequest(site_id=site_id, ip=ip, port=port, method=method),
            )
            _print_json(target)
        except PangolinAPIError as exc:
            _handle_error(exc)


@target_app.command("list")
def target_list(
    resource_id: Annotated[int, typer.Argument(help="Numeric resource ID")],
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List all targets for a resource.
    """
    with _client(api_url, api_key) as client:
        try:
            targets = client.list_targets(resource_id)
            _print_json(targets)
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Blueprint commands
# ---------------------------------------------------------------------------


@blueprint_app.command("apply")
def blueprint_apply(
    file: Annotated[Path, typer.Option("--file", "-f", help="Blueprint file (YAML or JSON)")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Apply a blueprint file to the organisation.
    """
    if not file.exists():
        typer.echo(f"File not found: {file}", err=True)
        raise typer.Exit(1)

    content = file.read_text()
    with _client(api_url, api_key) as client:
        try:
            if file.suffix in (".yaml", ".yml"):
                result = client.apply_blueprint_yaml(_org(org), content)
            else:
                result = client.apply_blueprint(_org(org), json.loads(content))
            _print_json(result)
        except PangolinAPIError as exc:
            _handle_error(exc)


@blueprint_app.command("list")
def blueprint_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List all blueprints for the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            blueprints = client.list_blueprints(_org(org))
            _print_json(blueprints)
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Domain commands
# ---------------------------------------------------------------------------


@domain_app.command("list")
def domain_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List all domains in the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            domains = client.list_domains(_org(org))
            _print_json(domains)
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Site resource commands (ZTNA private resources)
# ---------------------------------------------------------------------------


@site_resource_app.command("list")
def site_resource_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List the site resources of the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            _print_json(client.list_site_resources(_org(org)))
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_resource_app.command("get")
def site_resource_get(
    alias: Annotated[
        str | None,
        typer.Option("--alias", help="Internal FQDN advertised to OLM clients"),
    ] = None,
    site: Annotated[
        int | None,
        typer.Option("--site", help="Numeric site ID, required with --nice-id"),
    ] = None,
    nice_id: Annotated[
        str | None,
        typer.Option("--nice-id", help="Readable site-resource ID"),
    ] = None,
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get a site resource by alias, or by its site and niceId.
    """
    with _client(api_url, api_key) as client:
        try:
            org_id = _org(org)
            if alias is not None:
                site_resource = client.get_site_resource_by_alias(org_id, alias)
            elif site is not None and nice_id is not None:
                site_resource = client.get_site_resource_by_nice_id(org_id, site, nice_id)
            else:
                typer.echo("Pass --alias, or both --site and --nice-id", err=True)
                raise typer.Exit(1)
            if site_resource is None:
                typer.echo(f"Site resource '{alias or nice_id}' not found", err=True)
                raise typer.Exit(1)
            _print_json(site_resource)
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_resource_app.command("create")
def site_resource_create(
    name: Annotated[str, typer.Option("--name", help="Site resource display name")],
    nice_id: Annotated[str, typer.Option("--nice-id", help="Readable ID (unique per org)")],
    mode: Annotated[str, typer.Option("--mode", help="host, cidr or http")] = "host",
    site: Annotated[int | None, typer.Option("--site", help="Numeric site ID")] = None,
    destination: Annotated[
        str | None,
        typer.Option("--destination", help="Host or subnet reached inside the site"),
    ] = None,
    destination_port: Annotated[
        int | None,
        typer.Option("--destination-port", help="Target TCP/UDP port"),
    ] = None,
    alias: Annotated[
        str | None,
        typer.Option("--alias", help="Internal FQDN advertised to OLM clients"),
    ] = None,
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Create a site resource.
    """
    request = CreateSiteResourceRequest(
        name=name,
        nice_id=nice_id,
        mode=mode,
        site_id=site,
        destination=destination,
        destination_port=destination_port,
        alias=alias,
    )
    with _client(api_url, api_key) as client:
        try:
            _print_json(client.create_site_resource(_org(org), request))
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_resource_app.command("ensure")
def site_resource_ensure(
    name: Annotated[str, typer.Option("--name", help="Site resource display name")],
    nice_id: Annotated[str, typer.Option("--nice-id", help="Readable ID (unique per org)")],
    site: Annotated[int, typer.Option("--site", help="Numeric site ID")],
    mode: Annotated[str, typer.Option("--mode", help="host, cidr or http")] = "host",
    destination: Annotated[
        str | None,
        typer.Option("--destination", help="Host or subnet reached inside the site"),
    ] = None,
    destination_port: Annotated[
        int | None,
        typer.Option("--destination-port", help="Target TCP/UDP port"),
    ] = None,
    alias: Annotated[
        str | None,
        typer.Option("--alias", help="Internal FQDN advertised to OLM clients"),
    ] = None,
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get or create a site resource (idempotent).
    """
    request = CreateSiteResourceRequest(
        name=name,
        nice_id=nice_id,
        mode=mode,
        destination=destination,
        destination_port=destination_port,
        alias=alias,
    )
    with _client(api_url, api_key) as client:
        try:
            site_resource, created = client.ensure_site_resource(_org(org), site, request)
            data = site_resource.model_dump()
            data["_created"] = created
            typer.echo(json.dumps(data, indent=2))
        except PangolinAPIError as exc:
            _handle_error(exc)


@site_resource_app.command("delete")
def site_resource_delete(
    site_resource_id: Annotated[int, typer.Argument(help="Numeric site-resource ID")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Delete a site resource.
    """
    if not yes:
        typer.confirm(f"Delete site resource {site_resource_id}?", abort=True)
    with _client(api_url, api_key) as client:
        try:
            client.delete_site_resource(site_resource_id)
            typer.echo(f"Site resource {site_resource_id} deleted.")
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Role commands
# ---------------------------------------------------------------------------


@role_app.command("list")
def role_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List the roles of the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            _print_json(client.list_roles(_org(org)))
        except PangolinAPIError as exc:
            _handle_error(exc)


@role_app.command("get")
def role_get(
    name: Annotated[str, typer.Option("--name", help="Role name (unique per org)")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get a role by name.
    """
    with _client(api_url, api_key) as client:
        try:
            role = client.get_role_by_name(_org(org), name)
            if role is None:
                typer.echo(f"Role '{name}' not found", err=True)
                raise typer.Exit(1)
            _print_json(role)
        except PangolinAPIError as exc:
            _handle_error(exc)


@role_app.command("create")
def role_create(
    name: Annotated[str, typer.Option("--name", help="Role name")],
    description: Annotated[str | None, typer.Option("--description", help="Free-text description")] = None,
    allow_ssh: Annotated[
        bool | None,
        typer.Option("--allow-ssh/--no-allow-ssh", help="Enable SSH for resources using this role"),
    ] = None,
    ssh_sudo_mode: Annotated[
        str | None,
        typer.Option("--ssh-sudo-mode", help="none, full or commands"),
    ] = None,
    ssh_sudo_command: Annotated[
        list[str] | None,
        typer.Option("--ssh-sudo-command", help="Allowed command when --ssh-sudo-mode=commands"),
    ] = None,
    ssh_create_home_dir: Annotated[
        bool | None,
        typer.Option("--ssh-create-home-dir/--no-ssh-create-home-dir", help="Create /home/<user> on first login"),
    ] = None,
    ssh_unix_group: Annotated[
        list[str] | None,
        typer.Option("--ssh-unix-group", help="Extra Unix group assigned on the target"),
    ] = None,
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Create a role.
    """
    request = CreateRoleRequest(
        name=name,
        description=description,
        allow_ssh=allow_ssh,
        ssh_sudo_mode=ssh_sudo_mode,
        ssh_sudo_commands=tuple(ssh_sudo_command) if ssh_sudo_command else None,
        ssh_create_home_dir=ssh_create_home_dir,
        ssh_unix_groups=tuple(ssh_unix_group) if ssh_unix_group else None,
    )
    with _client(api_url, api_key) as client:
        try:
            _print_json(client.create_role(_org(org), request))
        except PangolinAPIError as exc:
            _handle_error(exc)


@role_app.command("ensure")
def role_ensure(
    name: Annotated[str, typer.Option("--name", help="Role name")],
    description: Annotated[str | None, typer.Option("--description", help="Free-text description")] = None,
    allow_ssh: Annotated[
        bool | None,
        typer.Option("--allow-ssh/--no-allow-ssh", help="Enable SSH for resources using this role"),
    ] = None,
    ssh_sudo_mode: Annotated[
        str | None,
        typer.Option("--ssh-sudo-mode", help="none, full or commands"),
    ] = None,
    ssh_sudo_command: Annotated[
        list[str] | None,
        typer.Option("--ssh-sudo-command", help="Allowed command when --ssh-sudo-mode=commands"),
    ] = None,
    ssh_create_home_dir: Annotated[
        bool | None,
        typer.Option("--ssh-create-home-dir/--no-ssh-create-home-dir", help="Create /home/<user> on first login"),
    ] = None,
    ssh_unix_group: Annotated[
        list[str] | None,
        typer.Option("--ssh-unix-group", help="Extra Unix group assigned on the target"),
    ] = None,
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get or create a role (idempotent).
    """
    request = CreateRoleRequest(
        name=name,
        description=description,
        allow_ssh=allow_ssh,
        ssh_sudo_mode=ssh_sudo_mode,
        ssh_sudo_commands=tuple(ssh_sudo_command) if ssh_sudo_command else None,
        ssh_create_home_dir=ssh_create_home_dir,
        ssh_unix_groups=tuple(ssh_unix_group) if ssh_unix_group else None,
    )
    with _client(api_url, api_key) as client:
        try:
            role, created = client.ensure_role(_org(org), request)
            data = role.model_dump()
            data["_created"] = created
            typer.echo(json.dumps(data, indent=2))
        except PangolinAPIError as exc:
            _handle_error(exc)


@role_app.command("delete")
def role_delete(
    role_id: Annotated[int, typer.Argument(help="Numeric role ID")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Delete a role.
    """
    if not yes:
        typer.confirm(f"Delete role {role_id}?", abort=True)
    with _client(api_url, api_key) as client:
        try:
            client.delete_role(role_id)
            typer.echo(f"Role {role_id} deleted.")
        except PangolinAPIError as exc:
            _handle_error(exc)


# ---------------------------------------------------------------------------
# Machine client commands
# ---------------------------------------------------------------------------


@client_app.command("list")
def client_list(
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    List the machine clients of the organisation.
    """
    with _client(api_url, api_key) as client:
        try:
            _print_json(client.list_clients(_org(org)))
        except PangolinAPIError as exc:
            _handle_error(exc)


@client_app.command("get")
def client_get(
    name: Annotated[str, typer.Option("--name", help="Client name (unique per org)")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get a machine client by name.
    """
    with _client(api_url, api_key) as client:
        try:
            machine_client = client.get_client_by_name(_org(org), name)
            if machine_client is None:
                typer.echo(f"Client '{name}' not found", err=True)
                raise typer.Exit(1)
            _print_json(machine_client)
        except PangolinAPIError as exc:
            _handle_error(exc)


@client_app.command("create")
def client_create(
    name: Annotated[str, typer.Option("--name", help="Client display name")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Create a machine client (credentials are auto-generated).
    """
    with _client(api_url, api_key) as client:
        try:
            org_id = _org(org)
            defaults = client.pick_client_defaults(org_id)
            machine_client = client.create_client(
                org_id,
                CreateClientRequest(
                    name=name,
                    olm_id=defaults.olm_id,
                    secret=defaults.olm_secret,
                    subnet=defaults.subnet,
                ),
            )
            _print_json(machine_client)
        except PangolinAPIError as exc:
            _handle_error(exc)


@client_app.command("ensure")
def client_ensure(
    name: Annotated[str, typer.Option("--name", help="Client display name")],
    org: OrgOpt = None,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Get or create a machine client by name (idempotent).
    """
    with _client(api_url, api_key) as client:
        try:
            machine_client, created = client.ensure_client(_org(org), name)
            data = machine_client.model_dump()
            data["_created"] = created
            typer.echo(json.dumps(data, indent=2))
        except PangolinAPIError as exc:
            _handle_error(exc)


@client_app.command("delete")
def client_delete(
    client_id: Annotated[int, typer.Argument(help="Numeric client ID")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation")] = False,
    api_url: ApiUrlOpt = None,
    api_key: ApiKeyOpt = None,
) -> None:
    """
    Delete a machine client.
    """
    if not yes:
        typer.confirm(f"Delete machine client {client_id}?", abort=True)
    with _client(api_url, api_key) as client:
        try:
            client.delete_client(client_id)
            typer.echo(f"Machine client {client_id} deleted.")
        except PangolinAPIError as exc:
            _handle_error(exc)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
