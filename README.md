# Development Docker images

`base` provides an Ubuntu AMD64 development environment with Docker and OpenCode. `npm` adds Node.js and a Playwright client. Browsers run in a separate service.

| What do you want to do? | Guide |
|---|---|
| Build locally, publish, or recover a release | [Image releases](docs/image-releases.md) |
| Set up OpenCode Go, Penpot or Git credentials | [Token setup](docs/token-setup.md#token-files) |
| Start browsers and connect a client | [Remote Playwright](docs/playwright.md) |
| Start a headless Android emulator | [Android on Ubuntu Server](docs/android-vm.md) |

## Build or publish

Choose **one** command from the repository root:

```bash
./scripts/release.sh --validate     # Check configuration offline
./scripts/release.sh --build-only   # Build local base:latest and npm:latest
./scripts/release.sh                # Publish VERSION (e.g. 0.2.2) and latest
```

**Both builds copy `~/.ssh`, `~/.gitconfig`, and all of `~/.config/token` into the images.** Anyone with image access can recover those files. Check the [build inputs](docs/image-releases.md#personal-files) before building or sharing an image.

## Optional

- **Tauri on X11:** Supply `tauri-dev:latest` for `compose/tauri-compose.yml`. The host command `xhost +local:docker` grants local Docker clients display access.
- **Host ADB:** For the [host ADB setup](https://twosixtech.com/blog/integrating-docker-and-adb/), start the server on the host before starting clients: `adb kill-server && adb -a nodaemon server start`. This listens on all interfaces. The [standalone emulator](docs/android-vm.md) uses its own loopback server instead.
- **React Native on Linux:** Add this entry to `scripts` in the app’s `package.json`, then run `npm run android-linux`:

  ```json
  "android-linux": "react-native bundle --platform android --dev false --entry-file index.js --bundle-output android/app/src/main/assets/index.android.bundle --assets-dest android/app/src/main/res && react-native run-android"
  ```
