# Changelog

## 0.1.7

- Add resource role and user grant helpers: list/add/remove roles and users.
- Add `PangolinClient.get_org_user_by_username` and the `OrgUser` model.

## 0.1.6

- Add `PangolinClient.list_resource_whitelist` and `set_resource_whitelist`.
- Enable the resource email whitelist policy through
  `UpdateResourceRequest.email_whitelist_enabled`.

## 0.1.5

- Add `PangolinClient.set_resource_password` and expose `Resource.password_id`.
- Remove the resource password by passing `None`.

## 0.1.4

- Accept a null `sso` value from the API and expose it as `False`. A newly created resource
  returns null until an access policy is set.

## 0.1.3

- Add `PangolinClient.update_resource` and `UpdateResourceRequest` to reconcile SSO and
  enabled state after creation.
- Expose `Resource.sso` from the API response.

## 0.1.2

- Fix the Integration API documentation link in the README. No API change.

## 0.1.1

- Rename the CLI command from `pangolin` to `pangolin-api` to avoid colliding with the official
  Pangolin network client (`fosrl/cli`). The Python API is unchanged.

## 0.1.0

First public release.

- `PangolinClient` with sites, resources, targets, domains, blueprints, site resources, roles and
  machine clients.
- Pydantic v2 request/response models.
- `pangolin` Typer CLI with eight command groups.
- `pangolin-client` requires Python 3.11 or newer, below 4.0.
