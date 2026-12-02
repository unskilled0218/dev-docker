# Remote Playwright browsers

Tests run in your client container; Chromium, Firefox and WebKit run in the Playwright service. Clients connect to `ws://playwright:3000/` on the shared `development` network.

## Architecture and versions

Use `1.64.1` for the browser image, server package and client package. Upgrade the tag, digest in [Playwright Compose](../compose/playwright-compose.yml), and package pins together. The first server start downloads the pinned npm package. The `npm` development image includes the client but no browsers; `base` includes neither Node nor Playwright.

## Start and stop

From the repository root, start the browser service first. Wait for a healthy WebSocket handshake before starting clients:

```bash
docker compose -f compose/playwright-compose.yml up -d --wait --wait-timeout 120
docker compose -f compose/docker-compose.yml up -d
```

The browser project owns the `development` bridge network. Resolve any name conflict before starting. Its only bind mount is `scripts/playwright-healthcheck.cjs`; that path must exist **on the Docker daemon host**, including when Compose uses a remote socket.

Stop all other connected clients, then shut down in reverse order:

```bash
docker compose -f compose/docker-compose.yml down
docker compose -f compose/playwright-compose.yml down
```

## Connect another container

Use a separate Compose project name and the existing network:

```yaml
name: example-browser-client
services:
  client:
    image: git.l.an/dev/npm:latest
    command: ["sleep", "infinity"]
    environment:
      PW_TEST_CONNECT_WS_ENDPOINT: ws://playwright:3000/
    networks: [development]
networks:
  development:
    external: true
    name: development
```

For an existing container, use `docker network connect development <container>`. Attach only trusted clients: any container on this network can control the browser service. No host port is needed.

## Run tests and library code

Run inside the client project that contains `package.json`. Replace `/path/to/dev-docker` with the repository path visible to that client:

```bash
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install --save-dev --save-exact @playwright/test@1.64.1
export PW_TEST_CONNECT_WS_ENDPOINT=ws://playwright:3000/
node /path/to/dev-docker/scripts/playwright-connect.cjs
npx playwright test
```

The helper retries for up to 60 seconds and closes its test connection. Give the tests themselves a finite connection timeout in `playwright.config.js`:

```js
const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  use: {
    connectOptions: { wsEndpoint: process.env.PW_TEST_CONNECT_WS_ENDPOINT, timeout: 5000 },
    baseURL: 'http://my-application:8080',
  },
});
```

For library code, install `playwright@1.64.1` with browser downloads disabled. Use `await chromium.connect('ws://playwright:3000/', { timeout: 5000 })` instead of `chromium.launch()`. Close the returned browser in `finally`. The endpoint variable alone does not redirect library calls.

## Troubleshooting and trust

| Symptom | What to check |
|---|---|
| Missing network, DNS error or refused connection | Start the server, check `docker compose -f compose/playwright-compose.yml ps`, then `docker compose -f compose/playwright-compose.yml logs --tail 50 playwright`. Confirm both projects use `development`. |
| Version mismatch or HTTP 428 | Match the client to server version `1.64.1`. Increasing the timeout will not help. |
| `EINTEGRITY` after an interrupted download | Stop clients, then run `docker compose -f compose/playwright-compose.yml up -d --force-recreate --wait --wait-timeout 120`. This replaces the server’s local cache. |
| Browser cannot reach the app | Bind the app to `0.0.0.0` and use its unique network alias and port. `localhost` is the browser container. Client files and CA trust do not transfer; configure browser-side trust for internal HTTPS. |

The service runs as `pwuser`. It is for trusted development workloads, not isolation of untrusted websites.

## Verification

Offline checks need Node, Python and Docker Compose v2 with `config --format json`; no daemon or browser download is required:

```bash
python3 -B -m unittest discover -s tests -v
node --test tests/test_playwright.cjs
docker compose -f compose/playwright-compose.yml config --quiet
docker compose -f compose/docker-compose.yml config --quiet
```

**Optional live smoke test:** With a running Docker daemon, a built client image and registry access, run `python3 tests/run_playwright_smoke.py --client-image git.l.an/dev/npm:latest`. It exercises all three remote browsers on a separate test network.
