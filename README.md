# hanauta-plugin-kdeconnect

KDE Connect plugin repository for Hanauta.

## Files
- `hanauta_plugin.py`: Hanauta plugin entrypoint and service section registration.
- `kdeconnect_battery_daemon.py`: background low-battery monitor daemon.
- `assets/icon.svg`: monochrome Material Design 3 icon.
- `assets/icon_color.svg`: color Material Design 3 icon.

## Privacy-first defaults
On install, Hanauta sets these defaults to `false`:
- `clipboard_sync_enabled`
- `mpris_enabled`
- `media_control_enabled`

Users can enable each option later from plugin settings.
