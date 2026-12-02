# Brooks-Lint Health Dashboard

**Mode:** Health Dashboard  
**Scope:** `dev-docker` at `5fc3b2d`: Dockerfiles, Compose, all scripts, tests, README, active guides and historical release notes. PR lens: the single local commit ahead of `origin/main` (`934b694`); working tree was clean. Default balanced configuration.
**Composite Score:** 89/100

| Dimension | Score | Deduction | Retained findings |
|-----------|-------|-----------|-------------------|
| Code Quality | 99/100 | 1 | P1 (R2, suggestion) |
| Architecture | 80/100 | 20 | A1 (R2, critical); A2 (R5, warning) |
| Tech Debt | 90/100 | 10 | D1 (R3, warning); D2 (R3, warning) |
| Test Quality | 90/100 | 10 | T1 (T1, warning); T2 (T2, warning) |

Preset: `balanced`.
Weighted sum: `25 × 99 + 30 × 80 + 25 × 90 + 20 × 90 = 8925`; retained weight: `100`.
Half-up rounding is applied once to `8925/100`.

## Module dependency graph

```mermaid
graph TD
  shell[release.sh] --> data[release_data.py]
  data --> settings[release.json / VERSION / notes]
  data --> logs[release_logs.py]
  data --> io[release_io.py]
  logs --> io
  io --> ports[Git / Docker / HTTPS]
  data --> context[Build context]
  context --> base[base image]
  base --> tools[install-docker.sh / configure-opencode.py]
  npm[npm image] --> base
  app[App Compose] --> npm
  app --> browser[Playwright Compose]
  browser --> probe[playwright-healthcheck.cjs]
  client[playwright-connect.cjs] --> browser
  android[Android Compose] --> emulator[Android Dockerfile]
  tauri[Tauri Compose] --> external[Externally supplied tauri-dev image]
```

Arrows denote use. The Python release imports are acyclic. Bash controls mutation order; Python validates evidence; the I/O layer bounds external operations. The Android emulator and browser service have independent lifecycles.

## Findings used in scoring

### Architecture

- **A1 · Critical · Credential rotation requires an image release (R2).** `Dockerfile/base.Dockerfile:46–49` copies the operator’s SSH directory and complete token directory into a published layer. `npm` inherits it. As `docs/image-releases.md` explains under *Personal files*, image, cache and backup readers can recover those credentials; file modes do not separate those audiences. This is intentional, but it ties every credential’s lifetime and readership to both images. Move personal files to per-user runtime mounts or secret injection. If images have already been distributed, rebuilding alone cannot revoke the old credentials.
- **A2 · Warning · Offline commands depend on a skills update (R5).** `Dockerfile/base.Dockerfile:26–32,51–53` installs a blocking `flock` and updater as `BASH_ENV` for UID 1000. Even `./scripts/release.sh --help` and `--validate` wait for the updater before the script parses arguments, contrary to the standalone/offline contract in `docs/image-releases.md:25–29`. A slow updater blocks unrelated scripts; ignoring its exit status does not bound the wait. Keep automatic updates at interactive startup or make them explicit. Verify offline commands with a marker updater that must never run.

### Debt

- **D1 · Warning · Manual image instructions describe a retired graph (R3).** `README.md:15` and `docs/image-releases.md:37` promise Tauri and Switchboard Dockerfiles; neither is tracked. The guide also names `npm:latest` as Android’s parent, but `Dockerfile/android.Dockerfile:1` uses Debian. Someone following the manual procedure cannot build the promised images. Link Android to `docs/android-vm.md`, document the external image required by Tauri Compose, and remove obsolete build instructions from active guides.
- **D2 · Warning · Two installers mask download errors (R3).** `Dockerfile/base.Dockerfile:38` and the NodeSource install in `Dockerfile/npm.Dockerfile` pipe `curl -fsSL` into Bash. Under Docker’s default shell, each pipeline reports the Bash status. An empty failed download can therefore pass that step; a later check may fail elsewhere, or npm’s build may install the distribution’s Node package instead. Download to a temporary file and run it only after curl succeeds. Verify that a failed download prevents the next install step.

### Test quality

- **T1 · Warning · Test setup requires an undocumented host directory (T1).** `tests/test_http_diagnostics.py:14`, `tests/test_build_logs.py:92`, `tests/test_penpot_mcp.py:21` and `tests/run_playwright_smoke.py:44` pass `/tmp/opencode` as the parent for temporary directories. It exists in this harness, but the verification guides do not create it. On a fresh host those cases fail before reaching their assertions. Use the configured system temporary directory, as `tests/test_release.py:26` already does.
- **T2 · Warning · Compose tests check YAML spelling and miss field ownership (T2).** `tests/test_playwright.py:31–64` searches the entire file for strings such as `read_only: true` and `name: development`. A quote-only edit can fail a check; moving a setting to the wrong mount can preserve a match. Check parsed service, mount and network fields instead. Keep the actual WebSocket handshake tests for readiness behavior.

### PR quality

- **P1 · Suggestion · Build-input rename has two owners inside the release helper (R2).** The OpenCode configuration change had to rename the same script in both `settings()` and `snapshot()` (`scripts/release_data.py:97–98,847`). Updating only validation could let preflight pass before snapshot creation asks for the obsolete file. Iterate one build-script path list in both places, retaining the distinct working-tree and committed-blob reads.

## Additional observations

- README’s release example still names `0.1.26`; `VERSION` and `scripts/release.json` select `0.2.1`. `README.md:66` says `npm run anroid-linux`; the script defined on line 56 is `android-linux`. These bounded documentation issues are unscored.
- Suite map: 167 Python test methods and 10 Node cases, plus one opt-in Docker/browser end-to-end runner. By fixture, 117 Python methods use the shared temporary release repository, spanning command integration and direct boundary tests. The remaining 50 mix unit/configuration assertions with subprocess integration. Five Node cases exercise the HTTP/upgrade boundary and five exercise retry/redaction behavior. These are inventory counts, not coverage percentages.
- Verification run: offline release validation, Bash syntax, all 10 Node cases and all 13 Python OpenCode configuration tests passed. The full Python suite, native Docker builds, Android/KVM, browser smoke and publication were not run. No conclusions about live package access or installed toolchain versions follow from the offline checks.
- Scores cover the abbreviated change-propagation, dependency, maintenance and test checks above. They do not certify operational safety. Historical release notes describe their original versions and were not treated as current instructions.

## Recommendation

Decide first whether every reader of either image should also have access to the build operator’s credentials. That decision controls the highest-impact finding. Next, restore offline Bash entry points and make installer downloads fail at the source. The manual-image guide and test portability fixes can proceed independently.
