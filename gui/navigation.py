import tkinter as tk
from gui.styles import BG_DARK, BG_DARK_HOVER, ACCENT, TEXT_LIGHT, BG_MAIN
from gui.dashboard import DashboardFrame
from modules.subscriptions.subscription_ui import SubscriptionManagerFrame
from modules.payments.payments_ui import PaymentsRemindersFrame
from modules.family.family_ui import FamilyManagerFrame
from modules.analytics.analytics_ui import AnalyticsIntelligenceFrame
from reports.reports_ui import ReportsBackupFrame


class MainApplication(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        self.nav_buttons: dict[str, tk.Button] = {}
        self.current_view: tk.Widget | None = None

        self._build_layout()
        self.show_view("dashboard")

    def _build_layout(self):
        # Left Sidebar
        sidebar = tk.Frame(self, bg=BG_DARK, width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # App Brand Title
        brand_frame = tk.Frame(sidebar, bg=BG_DARK, pady=22, padx=16)
        brand_frame.pack(fill="x")

        tk.Label(
            brand_frame,
            text="KAUTILYA",
            bg=BG_DARK,
            fg=TEXT_LIGHT,
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        tk.Label(
            brand_frame,
            text="Subscription Intelligence",
            bg=BG_DARK,
            fg="#94A3B8",
            font=("Segoe UI", 9),
        ).pack(anchor="w")

        # Navigation Items
        nav_items = [
            ("dashboard", "Dashboard"),
            ("subscriptions", "Subscriptions"),
            ("payments", "Payments & Reminders"),
            ("family", "Family Members"),
            ("analytics", "Expense Analytics"),
            ("reports", "Reports & Backup"),
        ]

        for key, label in nav_items:
            btn = tk.Button(
                sidebar,
                text=f"  {label}",
                anchor="w",
                bg=BG_DARK,
                fg=TEXT_LIGHT,
                activebackground=BG_DARK_HOVER,
                activeforeground=TEXT_LIGHT,
                relief="flat",
                bd=0,
                padx=16,
                pady=11,
                font=("Segoe UI", 10, "bold"),
                cursor="hand2",
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", pady=1)
            self.nav_buttons[key] = btn

        # Right Content Area
        self.content_area = tk.Frame(self, bg=BG_MAIN)
        self.content_area.pack(side="right", fill="both", expand=True)

    def show_view(self, view_key: str):
        # Update active sidebar button highlight
        for key, btn in self.nav_buttons.items():
            btn.configure(bg=ACCENT if key == view_key else BG_DARK)

        # Clear current screen
        if self.current_view is not None:
            self.current_view.destroy()

        # Load selected module
        if view_key == "dashboard":
            self.current_view = DashboardFrame(self.content_area)
        elif view_key == "subscriptions":
            self.current_view = SubscriptionManagerFrame(self.content_area)
        elif view_key == "payments":
            self.current_view = PaymentsRemindersFrame(self.content_area)
        elif view_key == "family":
            self.current_view = FamilyManagerFrame(self.content_area)
        elif view_key == "analytics":
            self.current_view = AnalyticsIntelligenceFrame(self.content_area)
        elif view_key == "reports":
            self.current_view = ReportsBackupFrame(self.content_area)

        self.current_view.pack(fill="both", expand=True)