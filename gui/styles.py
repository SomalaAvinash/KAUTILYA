import tkinter as tk
from tkinter import ttk

# Color Palette
BG_DARK = "#1E293B"        # Sidebar slate
BG_DARK_HOVER = "#334155"  # Sidebar active/hover
BG_MAIN = "#F8FAFC"        # Main content light background
CARD_BG = "#FFFFFF"        # Card surface
ACCENT = "#2563EB"         # Primary blue
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#64748B"
TEXT_LIGHT = "#F8FAFC"
BORDER_COLOR = "#E2E8F0"


def apply_styles(root: tk.Tk):
    """Configure global ttk styles for KAUTILYA."""
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("Main.TFrame", background=BG_MAIN)
    style.configure("Card.TFrame", background=CARD_BG, relief="solid", borderwidth=1)
    style.configure("Sidebar.TFrame", background=BG_DARK)

    style.configure(
        "Title.TLabel",
        background=BG_MAIN,
        foreground=TEXT_DARK,
        font=("Segoe UI", 16, "bold"),
    )
    style.configure(
        "CardTitle.TLabel",
        background=CARD_BG,
        foreground=TEXT_MUTED,
        font=("Segoe UI", 10),
    )
    style.configure(
        "CardValue.TLabel",
        background=CARD_BG,
        foreground=TEXT_DARK,
        font=("Segoe UI", 18, "bold"),
    )

    style.configure(
        "Treeview",
        background=CARD_BG,
        fieldbackground=CARD_BG,
        foreground=TEXT_DARK,
        rowheight=28,
        font=("Segoe UI", 10),
    )
    style.configure(
        "Treeview.Heading",
        font=("Segoe UI", 10, "bold"),
        background="#E2E8F0",
        foreground=TEXT_DARK,
    )