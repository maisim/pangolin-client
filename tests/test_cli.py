"""
Smoke tests for the CLI.

The command line had no tests at all until the site-resource, role and client groups were
added; these pin the surface without touching the network.
"""

from __future__ import annotations

from typer.testing import CliRunner

from pangolin_client.cli import app

runner = CliRunner()


def _credentials() -> list[str]:
    """
    The client is built before a command validates its own options, so it needs a URL and
    a key.
    """
    return ["--api-url", "https://api.example.com/v1", "--api-key", "test-key"]


def test_command_name_is_pangolin_api():
    """
    The command avoids colliding with the official `pangolin` network client.
    """
    assert app.info.name == "pangolin-api"


def test_root_help_lists_every_command_group():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    for group in ("site", "resource", "target", "blueprint", "domain", "site-resource", "role", "client"):
        assert group in result.output


def test_site_resource_commands_are_exposed():
    result = runner.invoke(app, ["site-resource", "--help"])

    assert result.exit_code == 0
    for command in ("list", "get", "create", "ensure", "delete"):
        assert command in result.output


def test_role_and_client_commands_are_exposed():
    for group in ("role", "client"):
        result = runner.invoke(app, [group, "--help"])

        assert result.exit_code == 0
        for command in ("list", "get", "create", "ensure", "delete"):
            assert command in result.output


def test_site_resource_get_needs_a_lookup_key():
    """--alias alone, or --site with --nice-id: anything else stops before reaching the API."""
    result = runner.invoke(app, ["site-resource", "get", "--org", "my-org", *_credentials()])

    assert result.exit_code == 1
    assert "Pass --alias, or both --site and --nice-id" in result.output


def test_site_resource_get_rejects_an_incomplete_lookup():
    result = runner.invoke(
        app,
        ["site-resource", "get", "--org", "my-org", "--nice-id", "acme-ssh", *_credentials()],
    )

    assert result.exit_code == 1
    assert "Pass --alias, or both --site and --nice-id" in result.output
