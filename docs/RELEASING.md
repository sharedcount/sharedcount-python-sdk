# Releasing sharedcount to PyPI

Wait until the owner has recovered access to the existing `sharedcount` project
on PyPI and completed both setup steps below. Merging
[publish.yml](../.github/workflows/publish.yml) does not publish anything.
Only publishing a GitHub Release or manually dispatching the workflow starts a run.

## 1. Protect the GitHub repository

Complete these prerequisites in `sharedcount/sharedcount-python-sdk` **before
registering the PyPI trusted publisher**. PyPI trusts the workflow filename
and environment in this repository. A modified `publish.yml` on another ref
could request the same identity. The environment's ref restrictions and
required approval prevent an unauthorized deployment from publishing.

1. Under **Settings → Environments**, create the `pypi` environment. Set the
   repository owner as the required reviewer. If self-review is disabled,
   have another authorized maintainer start the run so the owner can approve it.
2. Under **Deployment branches and tags**, choose **Selected branches and tags**.
   Add only **tag** rules for release versions, for example `*.*.*` and `v*.*.*`.
3. Under **Settings → Rules → Rulesets**, create and activate two separate
   tag rulesets. Each must cover every tag pattern allowed by the `pypi`
   environment. Bypass permissions apply to the entire ruleset.
   - Restrict tag creation in the first ruleset. Allow only release maintainers
     to bypass it.
   - Prevent tag updates and deletion in the second ruleset. Allow no bypass.
4. Protect `master` by requiring pull request reviews and passing CI checks
   before merging.

Only if you want manual dispatch, add **branch** `master` to the `pypi`
deployment rules after protecting it. Tag rules alone allow the GitHub Release
path and block manual deployments.

## 2. Register the PyPI trusted publisher

1. Sign in to the PyPI account that owns [sharedcount](https://pypi.org/project/sharedcount/).
2. Open **Your projects**, click **Manage** for `sharedcount`, then open
   **Publishing** and select the **GitHub Actions** tab.
3. Add a trusted publisher with these exact values.

   | Field | Value |
   | --- | --- |
   | Owner | `sharedcount` |
   | Repository | `sharedcount-python-sdk` |
   | Workflow name | `publish.yml` |
   | Environment name | `pypi` |

Trusted Publishing uses GitHub's OpenID Connect (OIDC) identity. You do not
need to create or store a PyPI API token.

## Publish a release

1. Check that the version in [pyproject.toml](../pyproject.toml) and the
   entry in [CHANGELOG.md](../CHANGELOG.md) agree, and that CI is green on
   the intended `master` commit. Confirm the version is unpublished on PyPI.
2. In GitHub Releases, select the existing tag for that commit or create a
   tag targeting `master`. Use the version as the tag, for example `1.0.0`
   or `v1.0.0`. Publish a final release. Drafts and prereleases are ineligible.
3. Watch **Actions → Publish to PyPI**. The guard verifies the tag, commit,
   ancestry on `master` and version. Tests run on Python 3.9–3.14, then the
   build job runs `twine check --strict`, validates both distributions' metadata
   and tests the installed wheel. The artifact is retained for three days.
4. The owner must check the tag and commit shown in the publish job name
   and review the build results before approving the `pypi` deployment.
   The publish job downloads the build artifact and runs
   `pypa/gh-action-pypi-publish`, which verifies metadata and publishes via OIDC.
5. Verify the version and both files on [PyPI](https://pypi.org/project/sharedcount/).
   Check that each file shows provenance and attestations for this repository
   and workflow.

### Manual alternative

Manual dispatch requires the protected `master` branch in the `pypi` deployment
rules. The existing tag must point at the current `master` commit when the run
starts. GitHub sets `GITHUB_SHA` to that commit for dispatch. The guard rejects
a different tag commit so provenance identifies the commit actually built.
For an older commit on `master`, publish a GitHub Release using the existing
tag only if the tagged commit contains the reviewed `publish.yml` workflow.

For an unpublished version, go to **Actions → Publish to PyPI → Run workflow**.
Select `master`, enter the exact existing tag in `tag` and type `publish` in
`confirm`. Start the workflow and follow steps 3–5 above.

## Troubleshooting

- **OIDC failure** — Compare all four publisher fields with the table above.
  A case-sensitive mismatch in owner, repository, workflow filename or
  environment is a common cause. Use `publish.yml` as the filename, without
  the directory or the workflow display name.
- **Deployment blocked** — Check the environment's allowed refs for the
  chosen trigger and any pending reviewer approval.
