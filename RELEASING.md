# Releasing

Releases are tag-driven and published from GitHub Actions. No PyPI token is stored: the publish
job uses Trusted Publishing (OIDC) with the `pypi` environment.

## Checklist

1. Bump `version` in `pyproject.toml`, update `CHANGELOG.md`, and merge the pull request.
2. Confirm that `main` is green.
3. Tag the release and push it:

   ```bash
   git tag -a v0.1.1 -m "v0.1.1"
   git push origin v0.1.1
   ```

4. The tag workflow runs the tests, builds, publishes to PyPI, and creates the GitHub Release.
5. Verify the PyPI page and a clean install:

   ```bash
   uv venv /tmp/pc-verify
   uv pip install --python /tmp/pc-verify/bin/python pangolin-client==0.1.1
   /tmp/pc-verify/bin/python -c "import pangolin_client; print('ok')"
   ```

## Rules

- `main` is the development branch. Package versions are independent SemVer; no version branch is
  maintained for this package today.
- Check the external links in `README.md` before tagging: a dead link is frozen in the published
  PyPI description. For example:

  ```bash
  curl -L -s -o /dev/null -w "%{http_code} %{url_effective}\n" \
    https://docs.pangolin.net/manage/integration-api
  ```

- Never re-tag a published version: PyPI cannot overwrite it. If an artifact is wrong, yank the
  version and release the next patch.
- A re-run of the same tag is safe: the PyPI publish uses `skip-existing`, and the GitHub Release
  upload uses `--clobber`.
- The release workflow creates the GitHub Release with `-R "$GITHUB_REPOSITORY"`; keep that flag if
  the release job is ever copied without a checkout.
