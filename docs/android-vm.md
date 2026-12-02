# Android emulator on Ubuntu Server

Use the headless emulator for UI tests and simulated calls or SMS. Use a physical SIM phone for carrier or wired call-audio tests.

## Enable KVM on the Ubuntu host

On an x86_64 Ubuntu host, run `ls -l /dev/kvm`. If the device is missing, check hardware virtualization and the host KVM module. For Ubuntu inside a VM, enable nested virtualization on the outer host.

## Start the standalone Compose VM

Use Compose 2.17 or later. Keep host loopback ports `5037`, `5554` and `5555` free. The build downloads the API 36 system image and accepts the [Android SDK licenses](https://developer.android.com/studio/terms).

```sh
export KVM_GID=$(stat -c %g /dev/kvm)
docker compose -f compose/android.yml up -d --build --wait --wait-timeout 360
docker compose -f compose/android.yml exec android id
docker compose -f compose/android.yml exec android adb devices
```

Expect UID/GID `1000:1000`, supplementary KVM group access, and `emulator-5554` listed as `device`. Run `docker compose -f compose/android.yml down` in the same shell to stop. The `android-data` volume retains apps and data; it must be writable by UID 1000.

## Use the same Android device from multiple containers

The emulator container owns the ADB server. Give each trusted Linux client `network_mode: host` and matching Android platform-tools. In each client:

```sh
export ADB_SERVER_SOCKET=tcp:127.0.0.1:5037
adb devices
adb -s emulator-5554 shell getprop sys.boot_completed
```

Expect `device` and boot result `1`. Bridge clients have a different loopback address. Do not publish port 5037 or run `adb kill-server` from a client. All clients share one screen and data store, so run UI tests one at a time.

## Simulate calls and SMS from a dev container

Mount the owner’s console token read-only in the trusted client:

```yaml
services:
  app:
    volumes:
      - console-auth:/run/android-console:ro
volumes:
  console-auth:
    external: true
    name: android-vm-console-auth
```

Recreate the client. As UID 1000, link the token and test the console:

```sh
ln -sfn /run/android-console/.emulator_console_auth_token "$HOME/.emulator_console_auth_token"
adb -s emulator-5554 emu gsm list
adb -s emulator-5554 emu gsm call 5550100
adb -s emulator-5554 emu gsm cancel 5550100
adb -s emulator-5554 emu sms send 5550100 'Test message'
```

With no active calls, `gsm list` returns `OK` and no entries. Recreate the link if the client home is replaced.

## Control Android from your laptop

Install `adb` and `scrcpy`. In one terminal, open an SSH tunnel to the Ubuntu host and leave it running:

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15555:127.0.0.1:5555 user@ubuntu-server
```

In another terminal:

```sh
adb connect 127.0.0.1:15555
scrcpy -s 127.0.0.1:15555
```

If Android requests authorization, approve the laptop through the owner’s authorized ADB connection. When finished, close scrcpy, run `adb disconnect 127.0.0.1:15555`, then stop the tunnel with `Ctrl+C`.
