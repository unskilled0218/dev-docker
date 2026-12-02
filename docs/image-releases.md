# Image releases

## Commands

Run from the repository root. Choose the mode for your task:

| Command | Result |
|---|---|
| `./scripts/release.sh --help` | Print usage. Requires only Bash. |
| `./scripts/release.sh --validate` | Check settings, version, notes and source paths with Bash and Python 3.11+. No credentials, Docker or network. |
| `./scripts/release.sh --build-only` | Build `base:latest`, then `npm:latest`, into the local Docker image store. Nothing is pushed. |
| `./scripts/release.sh` | Publish both images under `git.l.an/dev`, link their packages and create the Git tag and Gitea release. |

The release tag is the exact value of `VERSION`, without a `v` prefix. A positional version is a deprecated assertion, not an override. For a new release, update `VERSION`, the notes path in [`scripts/release.json`](../scripts/release.json), the matching `docs/releases/` note and the README example. Commit and push `main` before publishing.

## Settings and prerequisites

- **Both builds:** Select a reachable Buildx builder with `linux/amd64` support. Supply the Git credential, CA and personal files below. `npm` builds from the verified `base` image.
- **Local build:** Use the Buildx `docker` driver and the same Docker endpoint and image store used for inspection. The script reads the working tree, loads local images and checks the parent ID before and after the child build. Avoid concurrent writers to those tags.
- **Publish:** Use clean, pushed `main`, one matching fetch/push destination, working Git authentication, curl and trusted HTTPS. Only one operator may write the repository, tags, image aliases and package links during publication. The checkout lock does not exclude remote writers.

The release graph contains only `base` and `npm`. [Android](android-vm.md) builds separately. Tauri Compose requires an external `tauri-dev:latest`; this repository provides no Tauri or Switchboard Dockerfile.

## Docker installation

The base build runs [`install-docker.sh`](../scripts/install-docker.sh) before switching to UID 1000. It installs Docker packages from Docker’s Ubuntu repository and grants the user Docker group membership. The build then runs the user setup and [OpenCode configuration](opencode.md). Only interactive Bash startup runs the automatic skills updater.

Keep `scripts/install-docker.sh` and `scripts/configure-opencode.py` as regular, non-symlinked files. Both go into the isolated build context: local builds read working-tree files; publication reads the selected Git commit.

## Credentials and trust

| Input | Selection, highest priority first |
|---|---|
| Release token **file path** | `GIT_TOKEN`, `FORGEJO_TOKEN_FILE`, then `token_file` (default `~/.config/token/git`) |
| Registry username | `GIT_USERNAME`, `FORGEJO_USERNAME`, then configured `username` |
| Custom CA file | `BUILD_CERT_FILE`, then `certificate_file` (default `/usr/local/share/ca-certificates/lan.crt`) |

Empty overrides use the next setting. Never put token **values** in these variables. Both builds require a non-symlink, caller-owned regular token file outside the repository, mode `0600` or `0400`. Publication uses it for API access and registry login. Overriding its path does not replace the files copied into the image.

Supply a nonempty CA file no larger than 1 MiB. Both builds copy it as `lan.crt`; `base` installs it and `npm` inherits it. Configure trust separately on the host, Docker daemon and builder. Keep TLS verification enabled.

## Personal files

**Anyone with image or build-cache access can recover the copied keys and tokens.** Both builds require these inputs outside the repository:

| Host default | Override | Destination under `/home/container/` |
|---|---|---|
| `~/.ssh` | `BUILD_SSH_DIR` | `.ssh/` |
| `~/.gitconfig` | `BUILD_GITCONFIG_FILE` | `.gitconfig` |
| `~/.config/token` | `BUILD_TOKEN_DIR` | `.config/token/` |

Use the [token file guide](opencode.md#token-files) for OpenCode Go, Git and Penpot. The whole directory is copied, including hidden files. No application-specific key is required merely to copy the directory. Relative overrides resolve from the caller’s working directory; `~` expands to their home.

Use readable directories and regular files. Symlinks, agent sockets and other special files are refused. Limits: 1 MiB per file, 16 MiB total, 1,024 entries including roots, and 16 levels below each root. In the image, UID/GID is `1000:1000`; directories use `0700`, files `0600`, and owner-executable files `0700`. Host files are unchanged.

Keep inputs stable. The release identity includes the CA and a combined fingerprint of personal file names, modes and contents. To rotate keys, revoke obsolete credentials, build a new version and recreate containers. Old images and backups still contain old keys.

**Manual base builds:** Prepare a private context outside Git with the Dockerfile, `lan.crt`, both helper scripts, `user-config/ssh/`, `user-config/gitconfig` and `user-config/token/`. Preserve the permissions above. Git includes and absolute paths are copied literally.

## Repository package visibility

Use the individual `dev` namespace owner’s login and token, with `read:user`, `write:repository` and `write:package`, including access to private resources as needed. Enable Packages on `dev/dev-docker`. The API must confirm the active owner’s identity, repository admin access and exact package associations.

First publication does not require a local build or pre-created packages. An initial named-package `404` is insufficient: the complete authorized owner inventory must confirm no exact match. Foreign links, incomplete listings and conflicting evidence stop publication. An internal-only or versionless record may still prevent linking.

Automatic linking requires a server that refuses reassignment, even for hidden links. Otherwise link packages manually first. The script checks responses, not the server version. It never unlinks or forces reassignment. Verify `base` and `npm` on the [Packages page](https://git.l.an/dev/dev-docker/packages).

## Build proxies

Publication uses a private Docker config. It preserves connection settings, plugin discovery and validated `proxies`, but excludes caller registry credentials and credential helpers. Build-only uses the caller’s config directly. Docker selects `default` or per-daemon proxy settings; the script does not configure daemon networking.

Use string values for `httpProxy`, `httpsProxy`, `ftpProxy`, `noProxy` and `allProxy`. Empty overrides are allowed. Invalid or oversized config stops the build. Do not share config dumps: proxy URLs may contain credentials.

## Publication and recovery

1. The script checks the source, prior tags, releases, package links and image aliases. A matching legacy `v<VERSION>` or newer stable release blocks publication.
2. It builds or reuses verified staging images, then confirms both package links. Staging pushes and links can remain if a later step fails.
3. It pushes an annotated tag binding the commit, inputs, digests and prior aliases. It promotes the verified digests to version and `latest` aliases without rebuilding, creates the release from the committed notes and verifies the result.

| State after interruption | What to do |
|---|---|
| Only verified staging images or confirmed links exist | A fresh retry can reuse them after verification. |
| Release is complete | Rerun with the same inputs for read-only verification. |
| Tag only, release only, orphan version alias, partial promotion, missing link on a completed release, or conflicting digest | Stop. Compare the reported phase, source, tag, release, both aliases and package links. Obtain separate approval for manual recovery. |

Publication spans Git, Gitea and the registry; it is not atomic. Do not delete evidence, rewrite tags, force links or roll back aliases to make a retry pass. Temporary files are removed on normal exit and handled signals. Inspect leftovers privately after `SIGKILL`.

## HTTP error diagnostics

`Unexpected HTTP status: 403` means the server refused the request. Check token scopes, owner identity and repository access. A `404` does not by itself prove absence. Transport failures, malformed responses and size limits are separate errors. Repeated Bash diagnostics do not imply repeated writes.

## Build logs

Both build modes stream filtered Buildx output and progress to stderr. Known credentials, private paths and URLs are filtered; unknown secrets or transformed values may still appear. Inspect logs privately before sharing. There is no raw-log switch.

Drain redirected stderr. A stalled or broken destination stops the build. Records over 64 KiB before filtering or 128 KiB afterward are omitted. Pending delivery is limited to 256 KiB and five seconds for the oldest record. Build capture is bounded at 16 MiB stdout, 1 MiB stderr and 7,200 seconds.

## Offline verification

Run from the repository root. Python configuration tests need Docker Compose v2 with `config --format json`, but no running daemon. Set `TMPDIR` to change the temporary directory.

```bash
python3 -B -m unittest discover -s tests -v
bash -n scripts/release.sh
./scripts/release.sh --validate
```

The suite uses test repositories and simulated external services. Passing does not establish native builder behavior or successful publication.

## Native readiness checklist

With separate authorization, use disposable names and synthetic credentials. Record versions, outcomes and skipped variants without logging secrets:

1. Check `docker version`, `docker buildx version`, `docker context show` and `docker buildx inspect --bootstrap`. Verify AMD64 support and the `docker` driver for local builds.
2. Compare plugin discovery, Buildx selection, Docker context, host and TLS paths before and during private-config isolation. Include config-local plugins, nondefault contexts and relative paths.
3. Load a marked local parent, build its child with `--pull=false`, then verify the marker, stable parent ID and child parent label. Check that a container-backed builder refuses local build-only mode.
4. Compare default and per-daemon proxy forwarding, including empty overrides and `noProxy`, using synthetic values. Record only whether values matched.

These checks do not authorize production builds or pushes.

## Reference and limits

The [release entry point](../scripts/release.sh) controls write order. [Release checks](../scripts/release_data.py), [bounded I/O](../scripts/release_io.py) and [log filtering](../scripts/release_logs.py) define refusal conditions. Package behavior was checked against Gitea [`v1.24.7`](https://github.com/go-gitea/gitea/tree/v1.24.7) and [`v28.2.0`](https://github.com/go-gitea/gitea/tree/v28.2.0); other versions need verification.

HTTP reads time out after 60 seconds. Inventories share limits of 1,002 pages, 100,000 items, 64 MiB and 600 seconds. These limits do not cap Docker storage or Git pack size. Mutable upstream packages and setup scripts mean the same source need not reproduce identical images.
