# Goal

- [Command](#command)
- [Goal](#goal-1)
- [Suggestions](#suggestions)

## Command

- Remove `stage-<version>-`
- Remove arm64 build
- auto update version when build and release

## Goal

Remove the `stage-<version>-` prefix from staging image tags. Keep builds AMD64-only and update the version automatically for builds and releases.

## Suggestions

The release script already builds only `linux/amd64`. When planning, define the version bump rule and whether a release should reuse the preceding build’s version.
