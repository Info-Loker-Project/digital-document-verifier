"""Shared tactical theme tokens for the GUI layer."""
from pathlib import Path
import sys


TACTICAL_COLORS = {
    "bg_root": "#0d120d",
    "bg_surface": "#111a12",
    "bg_card": "#1a2318",
    "bg_card_alt": "#202b1d",
    "bg_header": "#192318",
    "bg_header_strip": "#c7a63a",
    "bg_panel_overlay": "#10170f",
    "bg_tab": "#263022",
    "bg_tab_hover": "#313d2b",
    "bg_tab_active": "#c7a63a",
    "bg_tab_active_hover": "#d7b74a",
    "text_primary": "#e5e7d8",
    "text_secondary": "#aeb59a",
    "text_header": "#f0e8bb",
    "text_header_dim": "#c6c29a",
    "border": "#5a6b3f",
    "border_soft": "#3e4b34",
    "accent": "#c7a63a",
    "accent_glow": "#e0bf55",
    "status_success": "#6fbf4b",
    "status_success_hover": "#7bcf58",
    "status_warning": "#d8a62e",
    "status_warning_hover": "#e4b33c",
    "status_danger": "#c64a3b",
    "status_danger_hover": "#b63f33",
    "status_info": "#7fa3d8",
    "status_info_hover": "#8caede",
}

TACTICAL_FONTS = {
    "title": ("Arial Black", 22),
    "subtitle": ("Arial", 11, "bold"),
    "tab": ("Arial", 12, "bold"),
}


def resolve_background_path():
    """Resolve a valid background file path for tactical mode."""
    candidates = []

    # PyInstaller runtime path.
    if getattr(sys, "_MEIPASS", None):
        bundle_dir = Path(sys._MEIPASS)
        candidates.extend(
            [
                bundle_dir / "assets" / "Cyber.jpg",
                bundle_dir / "assets" / "cyber.jpg",
            ]
        )

    project_root = Path(__file__).resolve().parents[2]
    candidates.extend(
        [
            project_root / "assets" / "Cyber.jpg",
            project_root / "assets" / "cyber.jpg",
            Path.cwd() / "assets" / "Cyber.jpg",
            Path.cwd() / "assets" / "cyber.jpg",
        ]
    )

    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return str(candidate)

    return None
