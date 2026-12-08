"""Centralized theme tokens and reusable styling helpers for ExpenseFlow."""

import json
import os
import customtkinter as ctk

FONT_FAMILY = "Segoe UI"
PREFS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "app_settings.json",
)

LIGHT_THEME = {
    "mode": "Light",
    "primary": "#4F46E5",
    "primary_hover": "#4338CA",
    "primary_soft": "#EEF2FF",
    "secondary": "#0F172A",
    "bg": "#F8FAFC",
    "card_bg": "#FFFFFF",
    "surface_alt": "#F1F5F9",
    "border": "#E2E8F0",
    "input_bg": "#F8FAFC",
    "input_border": "#CBD5E1",
    "success": "#16A34A",
    "success_soft": "#DCFCE7",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "danger_soft": "#FEE2E2",
    "warning": "#D97706",
    "warning_soft": "#FEF3C7",
    "text": "#1E293B",
    "heading": "#0F172A",
    "muted": "#64748B",
    "sidebar_bg": "#0F172A",
    "sidebar_card": "#1E293B",
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#4F46E5",
    "sidebar_active_hover": "#4338CA",
    "sidebar_text": "#CBD5E1",
    "sidebar_muted": "#94A3B8",
    "sidebar_border": "#334155",
    "chart_grid": "#E2E8F0",
}

DARK_THEME = {
    "mode": "Dark",
    "primary": "#6366F1",
    "primary_hover": "#4F46E5",
    "primary_soft": "#312E81",
    "secondary": "#020617",
    "bg": "#0B1120",
    "card_bg": "#111827",
    "surface_alt": "#1E293B",
    "border": "#1F2937",
    "input_bg": "#1E293B",
    "input_border": "#334155",
    "success": "#22C55E",
    "success_soft": "#14532D",
    "danger": "#EF4444",
    "danger_hover": "#DC2626",
    "danger_soft": "#7F1D1D",
    "warning": "#F59E0B",
    "warning_soft": "#78350F",
    "text": "#F1F5F9",
    "heading": "#FFFFFF",
    "muted": "#94A3B8",
    "sidebar_bg": "#020617",
    "sidebar_card": "#0F172A",
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#4F46E5",
    "sidebar_active_hover": "#4338CA",
    "sidebar_text": "#CBD5E1",
    "sidebar_muted": "#64748B",
    "sidebar_border": "#1E293B",
    "chart_grid": "#1F2937",
}

_current_mode = "Light"


def get_theme_mode():
    return _current_mode


def set_theme_mode(mode):
    global _current_mode
    _current_mode = "Dark" if str(mode).lower() == "dark" else "Light"
    ctk.set_appearance_mode(_current_mode)


def load_saved_theme():
    """Load persisted theme preference ('Light' or 'Dark'), defaulting to 'Light'."""
    try:
        if os.path.exists(PREFS_FILE):
            with open(PREFS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            mode = str(data.get("theme", "Light"))
            return "Dark" if mode.lower() == "dark" else "Light"
    except Exception:
        pass
    return "Light"


def save_theme_preference(mode):
    """Persist only UI theme preference locally (never store credentials)."""
    clean_mode = "Dark" if str(mode).lower() == "dark" else "Light"
    try:
        with open(PREFS_FILE, "w", encoding="utf-8") as f:
            json.dump({"theme": clean_mode}, f, indent=2)
    except Exception:
        pass


def get_theme():
    return DARK_THEME if _current_mode == "Dark" else LIGHT_THEME


def font(size=13, weight="normal"):
    if weight == "bold":
        return (FONT_FAMILY, size, "bold")
    return (FONT_FAMILY, size)


def get_initials(full_name):
    parts = [p for p in str(full_name or "").strip().split() if p]
    if not parts:
        return "U"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()
