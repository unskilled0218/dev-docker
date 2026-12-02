# Plan

1. Remove the image-wide `BASH_ENV` hook while keeping the existing serialized updater in interactive Bash. Download both setup scripts to files, execute only after curl succeeds, and delete each file in the same build layer.
2. Define one tuple of required build scripts for validation and snapshot creation. Preserve working-tree reads for local builds and committed blobs for publication.
3. Use the system temporary-directory selection in tests and the smoke runner. Replace raw Compose string checks with assertions on the `docker compose config --format json` model for each service, mount and network.
4. Correct the README command and manual image inventory, link the Android guide, and document shell startup and test prerequisites. Record patch release `0.2.2` in VERSION, release settings and notes.
5. Replace obsolete pipeline assertions. Exercise the two actual download command chains with a failing curl stub. Verify help and validation never call a marker updater under the image startup settings, while interactive Bash still invokes it.
6. Run offline release validation, Python and Node tests and shell syntax checks. Record results, then review the committed branch against the goal.
