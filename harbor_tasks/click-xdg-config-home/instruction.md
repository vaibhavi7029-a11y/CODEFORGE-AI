# Ignore relative XDG_CONFIG_HOME values in get_app_dir

Repository: https://github.com/pallets/click
Baseline commit: 08b803cf32ceb2ae6a772c62d5da42757a897d44

## Goal

Update click.utils.get_app_dir so that, on POSIX platforms, XDG_CONFIG_HOME is used only when it is an absolute path. If the variable is unset, empty, or relative, fall back to ~/.config before appending the normalized application name.

## Requirements

- Preserve behavior when XDG_CONFIG_HOME is an absolute path.
- Treat an empty or relative XDG_CONFIG_HOME as invalid and fall back to ~/.config.
- Preserve force_posix=True behavior.
- Preserve Windows roaming and non-roaming behavior.
- Keep application-name normalization unchanged.

## Acceptance criteria

- An absolute XDG_CONFIG_HOME is used as the config root.
- A relative XDG_CONFIG_HOME is ignored.
- An empty XDG_CONFIG_HOME is ignored.
- The fallback uses the current user's home directory.
- Existing Windows and force_posix branches remain unchanged.

Run the relevant repository test suite and the task verifier. Do not weaken existing assertions.
