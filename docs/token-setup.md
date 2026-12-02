# Token setup for OpenCode Go, Penpot and Git

## Token files

Put keys on the **build host** before building the images. Use `~/.config/token/` (mode `0700`) and private files (mode `0600`).

| Service | Host file | Contents |
|---|---|---|
| OpenCode Go | `~/.config/token/opencode-go.key` | Your subscribed workspace’s API key, without a trailing newline |
| Penpot MCP | `~/.config/token/penpot` | The key from **Your account → Integrations → MCP Server**, not the full URL |
| Git publication | `~/.config/token/git` | The namespace owner’s release token; see [permissions](image-releases.md#repository-package-visibility) |

To create a new OpenCode Go key file in Bash without echoing the key or overwriting an existing file:

```bash
(
  set -eC
  umask 077
  mkdir -p ~/.config/token
  chmod 700 ~/.config/token
  IFS= read -rsp 'OpenCode Go key: ' key
  printf '\n'
  test -n "$key"
  printf '%s' "$key" > ~/.config/token/opencode-go.key
)
```

Use the same procedure with the Penpot key and its filename. To migrate an existing Git token, run `(umask 077; set -C; cat ~/.config/git/token > ~/.config/token/git)` after creating the directory. This keeps the original and refuses to overwrite the destination. The release script does not search the old path automatically.

## Compose

Both images contain the **entire** token directory. Anyone with access to the image, cache or backup can extract it. See [personal build inputs and rotation](image-releases.md#personal-files).

After changing a key, rebuild, select the new image in Compose, and recreate the app:

```bash
docker compose -f compose/docker-compose.yml up -d --force-recreate app
```

## Image configuration

[`configure-opencode.py`](../scripts/configure-opencode.py) sets two global defaults in `base`; `npm` inherits them:

- OpenCode Go reads `{file:/home/container/.config/token/opencode-go.key}` at runtime.
- Penpot uses `https://penpot.l.an/mcp/stream?userToken={file:/home/container/.config/token/penpot}` with OAuth disabled.

The helper preserves unrelated settings. It accepts one JSON or JSONC file, removes comments when writing, and replaces setup’s known skills-config symlink with a private local file. Invalid configs, duplicate keys, conflicting files and other symlinks stop the build. The build neither starts OpenCode nor authenticates to Penpot.

## Connect and verify

1. Open a design at `https://penpot.l.an`. Choose **File → MCP Server → Connect** and keep the tab active.
2. In OpenCode, check `/mcps` or run `opencode mcp list`.
3. Ask: “List the pages in this Penpot file without changing anything.” A successful read confirms access.

## Troubleshooting

Missing, unreadable or empty keys can load as empty strings without a config error. Check the file path, permissions and selected image. Project settings can override global settings; a config-directory mount can hide the generated file. Use `/reload` after config changes. Keep expanded URLs and debug output private: they may contain keys.
