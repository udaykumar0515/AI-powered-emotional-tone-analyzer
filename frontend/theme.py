"""
frontend/theme.py – Centralized UI palette and theme resolution for Light and Dark modes.
"""

import streamlit as st


def get_current_theme() -> dict:
    is_dark = bool(st.session_state.get("dark_mode", False))
    if is_dark:
        return {
            "is_dark": True,
            "text_primary": "#f3ecf6",
            "text_secondary": "#cbd5e1",
            "text_muted": "#a098ad",
            "title_color": "#f5e6f3",
            "desc_color": "#cbd5e1",
            "heading_color": "#f5e6f3",
            "accent": "#7e3b75",
            "accent_hover": "#96478c",
            "history_id_color": "#e2b4d8",
            "box_bg": "#221d30",
            "box_border": "#362e45",
            "pos_bg": "#14291c",
            "pos_border": "#234a32",
            "pos_text": "#86efac",
            "neg_bg": "#30191c",
            "neg_border": "#59272b",
            "neg_text": "#fca5a5",
            "neu_bg": "#1e1b27",
            "neu_border": "#362e45",
            "neu_text": "#cbd5e1",
            "comp_pos": "#86efac",
            "comp_neg": "#fca5a5",
            "comp_neu": "#e2b4d8",
            "emo_themes": {
                "joy": {"fill": "#48bb78", "track": "#1a2e22", "border": "#274835"},
                "sadness": {"fill": "#63b3ed", "track": "#182638", "border": "#2a4362"},
                "anger": {"fill": "#fc8181", "track": "#331c1e", "border": "#5c2a2e"},
                "fear": {"fill": "#b794f4", "track": "#271c38", "border": "#4b316a"},
                "surprise": {"fill": "#f6ad55", "track": "#2e2417", "border": "#533e24"},
                "neutral": {"fill": "#a0aec0", "track": "#22202c", "border": "#3b364a"},
            },
        }
    else:
        return {
            "is_dark": False,
            "text_primary": "#2b2d42",
            "text_secondary": "#5a5f73",
            "text_muted": "#6b7280",
            "title_color": "#4a2545",
            "desc_color": "#4a4e69",
            "heading_color": "#4a2545",
            "accent": "#4a2545",
            "accent_hover": "#63325c",
            "history_id_color": "#4a2545",
            "box_bg": "#faf8f5",
            "box_border": "#ebe5df",
            "pos_bg": "#f7faf8",
            "pos_border": "#e1ebe3",
            "pos_text": "#2d6a4f",
            "neg_bg": "#fdf7f7",
            "neg_border": "#fae3e3",
            "neg_text": "#b91c1c",
            "neu_bg": "#f8f9fa",
            "neu_border": "#e9ecef",
            "neu_text": "#4b5563",
            "comp_pos": "#2d6a4f",
            "comp_neg": "#b91c1c",
            "comp_neu": "#4a2545",
            "emo_themes": {
                "joy": {"fill": "#2d6a4f", "track": "#eef7ed", "border": "#c7e9c0"},
                "sadness": {"fill": "#2b6cb0", "track": "#ebf3fa", "border": "#c5dbee"},
                "anger": {"fill": "#c53030", "track": "#fdf0f0", "border": "#f8c8c8"},
                "fear": {"fill": "#6b46c1", "track": "#f5eefb", "border": "#dfc6f8"},
                "surprise": {"fill": "#d69e2e", "track": "#fff8ec", "border": "#fed7aa"},
                "neutral": {"fill": "#718096", "track": "#f3f4f6", "border": "#e5e7eb"},
            },
        }
