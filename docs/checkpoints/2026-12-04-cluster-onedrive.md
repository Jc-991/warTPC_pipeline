# Cluster working directory and OneDrive setup

4 December 2026. Follows the [3 December production checkpoint](2026-12-03-y-only-production.md).

## Cluster working directory

The current working directory on `vulcan3` for `phrvbh` is `/storage/physics/phrvbh`.

## OneDrive setup

- `rclone v1.75.2` is installed on `vulcan3`. At the start of the retry, `rclone listremotes` reported that the default config file, `/home/physics/phrvbh/.config/rclone/rclone.conf`, was missing.
- Interactive setup reached `Waiting for code...` during browser authentication. OneDrive access from the cluster is still unverified.
- To retry, run `rclone config` on `vulcan3`, enter `onedrive` at `Storage>`, and answer `n` when asked to use a browser. Run the exact `rclone authorize ...` command printed by the cluster in a local Mac terminal. After signing in, paste the token directly into the cluster's `config_token>` prompt, select the drive, and save the remote. Verify with `rclone lsd onedrive:` if the remote was named `onedrive`. [Rclone headless setup](https://rclone.org/remote_setup/)
