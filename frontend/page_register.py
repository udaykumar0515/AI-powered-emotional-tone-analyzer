"""
page_register.py – Compatibility wrapper routing into the unified auth-first opening page.
"""

from frontend import page_home


def render() -> None:
    page_home.render()
