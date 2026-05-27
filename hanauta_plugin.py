#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

PLUGIN_ROOT = Path(__file__).resolve().parent
KDECONNECT_DAEMON = PLUGIN_ROOT / "kdeconnect_battery_daemon.py"
SERVICE_KEY = "kdeconnect"

DEFAULT_SERVICE = {
    "enabled": True,
    "show_in_notification_center": True,
    "show_in_bar": True,
    "low_battery_fullscreen_notification": False,
    "low_battery_threshold": 20,
}

DEFAULT_PRIVACY = {
    "clipboard_sync_enabled": False,
    "mpris_enabled": False,
    "media_control_enabled": False,
}


def _save_settings(window) -> None:
    module = sys.modules.get(window.__class__.__module__)
    save_function = getattr(module, "save_settings_state", None) if module is not None else None
    if callable(save_function):
        save_function(window.settings_state)
        return
    callback = getattr(window, "_save_settings", None)
    if callable(callback):
        callback()


def _service_state(window) -> dict[str, object]:
    services = window.settings_state.setdefault("services", {})
    service = services.setdefault(SERVICE_KEY, dict(DEFAULT_SERVICE))
    if not isinstance(service, dict):
        service = dict(DEFAULT_SERVICE)
        services[SERVICE_KEY] = service
    for key, value in DEFAULT_SERVICE.items():
        service.setdefault(key, value)
    return service


def _privacy_state(window) -> dict[str, object]:
    kde = window.settings_state.setdefault("kdeconnect", {})
    if not isinstance(kde, dict):
        kde = dict(DEFAULT_PRIVACY)
        window.settings_state["kdeconnect"] = kde
    for key, value in DEFAULT_PRIVACY.items():
        kde.setdefault(key, value)
    return kde


def _set_privacy(window, key: str, enabled: bool) -> None:
    kde = _privacy_state(window)
    kde[key] = bool(enabled)
    _save_settings(window)


def _set_threshold(window, value: object) -> int:
    service = _service_state(window)
    try:
        parsed = int(str(value).strip() or "20")
    except Exception:
        parsed = 20
    threshold = max(1, min(100, parsed))
    service["low_battery_threshold"] = threshold
    _save_settings(window)
    return threshold


def _launch_battery_daemon(window, api: dict[str, object]) -> None:
    status = getattr(window, "kdeconnect_plugin_status", None)
    if not KDECONNECT_DAEMON.exists():
        if isinstance(status, QLabel):
            status.setText("kdeconnect_battery_daemon.py not found in plugin folder.")
        return

    entry_command = api.get("entry_command")
    run_bg = api.get("run_bg")
    command: list[str] = []
    if callable(entry_command):
        try:
            command = list(entry_command(KDECONNECT_DAEMON))
        except Exception:
            command = []
    if not command:
        command = ["python3", str(KDECONNECT_DAEMON)]

    if callable(run_bg):
        try:
            run_bg(command)
        except Exception:
            pass

    if isinstance(status, QLabel):
        status.setText("KDE Connect battery daemon launched.")


def build_kdeconnect_service_section(window, api: dict[str, object]) -> QWidget:
    SettingsRow = api["SettingsRow"]
    SwitchButton = api["SwitchButton"]
    ExpandableServiceSection = api["ExpandableServiceSection"]
    material_icon = api["material_icon"]
    icon_path = str(api.get("plugin_icon_path", "")).strip()

    service = _service_state(window)
    privacy = _privacy_state(window)

    content = QWidget()
    layout = QVBoxLayout(content)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(10)

    display_switch = SwitchButton(bool(service.get("show_in_notification_center", True)))
    display_switch.toggledValue.connect(
        lambda enabled: window._set_service_notification_visibility(SERVICE_KEY, enabled)
    )
    window.service_display_switches[SERVICE_KEY] = display_switch
    layout.addWidget(
        SettingsRow(
            material_icon("widgets"),
            "Show in notification center",
            "Expose KDE Connect controls in notification center services.",
            window.icon_font,
            window.ui_font,
            display_switch,
        )
    )

    bar_switch = SwitchButton(bool(service.get("show_in_bar", True)))
    bar_switch.toggledValue.connect(
        lambda enabled: window._set_service_bar_visibility(SERVICE_KEY, enabled)
    )
    layout.addWidget(
        SettingsRow(
            material_icon("devices"),
            "Show on bar",
            "Keep KDE Connect status visible in the top bar.",
            window.icon_font,
            window.ui_font,
            bar_switch,
        )
    )

    clipboard_switch = SwitchButton(bool(privacy.get("clipboard_sync_enabled", False)))
    clipboard_switch.toggledValue.connect(
        lambda enabled: _set_privacy(window, "clipboard_sync_enabled", enabled)
    )
    layout.addWidget(
        SettingsRow(
            material_icon("content_paste"),
            "Clipboard sync",
            "Share clipboard between phone and PC.",
            window.icon_font,
            window.ui_font,
            clipboard_switch,
        )
    )

    mpris_switch = SwitchButton(bool(privacy.get("mpris_enabled", False)))
    mpris_switch.toggledValue.connect(lambda enabled: _set_privacy(window, "mpris_enabled", enabled))
    layout.addWidget(
        SettingsRow(
            material_icon("music_note"),
            "MPRIS integration",
            "Expose media session state and metadata to KDE Connect.",
            window.icon_font,
            window.ui_font,
            mpris_switch,
        )
    )

    media_control_switch = SwitchButton(bool(privacy.get("media_control_enabled", False)))
    media_control_switch.toggledValue.connect(
        lambda enabled: _set_privacy(window, "media_control_enabled", enabled)
    )
    layout.addWidget(
        SettingsRow(
            material_icon("play_arrow"),
            "Media controls",
            "Allow phone to control playback on this PC.",
            window.icon_font,
            window.ui_font,
            media_control_switch,
        )
    )

    low_battery_switch = SwitchButton(bool(service.get("low_battery_fullscreen_notification", False)))

    def _set_low_battery(enabled: bool) -> None:
        service_state = _service_state(window)
        service_state["low_battery_fullscreen_notification"] = bool(enabled)
        _save_settings(window)

    low_battery_switch.toggledValue.connect(_set_low_battery)
    layout.addWidget(
        SettingsRow(
            material_icon("warning"),
            "Fullscreen low-battery alerts",
            "Use fullscreen alerts when phone battery is low.",
            window.icon_font,
            window.ui_font,
            low_battery_switch,
        )
    )

    threshold_button = QPushButton("Set threshold to 20%")
    threshold_button.setObjectName("secondaryButton")
    threshold_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def _reset_threshold() -> None:
        threshold = _set_threshold(window, 20)
        status_label.setText(f"Low-battery alert threshold set to {threshold}%.")

    threshold_button.clicked.connect(_reset_threshold)
    layout.addWidget(
        SettingsRow(
            material_icon("battery_2_bar"),
            "Low-battery threshold",
            "Current threshold is saved in settings (default 20%).",
            window.icon_font,
            window.ui_font,
            threshold_button,
        )
    )

    start_daemon_button = QPushButton("Start battery daemon")
    start_daemon_button.setObjectName("secondaryButton")
    start_daemon_button.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
    start_daemon_button.clicked.connect(lambda: _launch_battery_daemon(window, api))
    layout.addWidget(
        SettingsRow(
            material_icon("bolt"),
            "Background daemon",
            "Start KDE Connect battery monitor daemon now.",
            window.icon_font,
            window.ui_font,
            start_daemon_button,
        )
    )

    status_label = QLabel("KDE Connect plugin ready (privacy-first defaults enabled).")
    status_label.setWordWrap(True)
    status_label.setStyleSheet("color: rgba(246,235,247,0.72);")
    layout.addWidget(status_label)
    window.kdeconnect_plugin_status = status_label

    section = ExpandableServiceSection(
        SERVICE_KEY,
        "KDE Connect",
        "Phone integration with privacy-first defaults for clipboard and media controls.",
        "?",
        window.icon_font,
        window.ui_font,
        content,
        window._service_enabled(SERVICE_KEY),
        lambda enabled: window._set_service_enabled(SERVICE_KEY, enabled),
        icon_path=icon_path,
    )
    window.service_sections[SERVICE_KEY] = section
    return section


def register_hanauta_plugin() -> dict[str, object]:
    return {
        "id": SERVICE_KEY,
        "name": "KDE Connect",
        "api_min_version": 1,
        "service_sections": [
            {
                "key": SERVICE_KEY,
                "builder": build_kdeconnect_service_section,
                "supports_show_on_bar": True,
            }
        ],
    }
