import tkinter as tk
from tkinter import ttk
from modules.subscriptions.subscription_service import (
    ensure_default_user,
    get_all_subscriptions,
)
from gui.styles import BG_MAIN, CARD_BG, TEXT_DARK, TEXT_MUTED


def _monthly_equivalent(amount: float, cycle: str) -> float:
    cycle = cycle.strip().lower()
    if cycle == "weekly":
        return amount * 4.33
    if cycle == "quarterly":
        return amount / 3.0
    if cycle == "yearly":
        return amount / 12.0
    return amount


class DashboardFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Main.TFrame", padding=20)
        self.user_id = ensure_default_user()
        self._build_ui()
        self.refresh_dashboard()

    def _build_ui(self):
        header = ttk.Label(self, text="Dashboard Overview", style="Title.TLabel")
        header.pack(anchor="w", pady=(0, 16))

        # KPI Cards Row
        cards_row = tk.Frame(self, bg=BG_MAIN)
        cards_row.pack(fill="x", pady=(0, 20))

        self.active_count_var = tk.StringVar(value="0")
        self.monthly_spend_var = tk.StringVar(value="₹0.00")
        self.yearly_spend_var = tk.StringVar(value="₹0.00")
        self.top_category_var = tk.StringVar(value="-")

        card_specs = [
            ("Active Subscriptions", self.active_count_var),
            ("Est. Monthly Spend", self.monthly_spend_var),
            ("Est. Yearly Spend", self.yearly_spend_var),
            ("Highest Spend Category", self.top_category_var),
        ]

        for idx, (title, var) in enumerate(card_specs):
            card = tk.Frame(
                cards_row,
                bg=CARD_BG,
                highlightbackground="#CBD5E1",
                highlightthickness=1,
                padx=16,
                pady=14,
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 10, 0))
            cards_row.columnconfigure(idx, weight=1)

            tk.Label(
                card,
                text=title,
                bg=CARD_BG,
                fg=TEXT_MUTED,
                font=("Segoe UI", 10),
            ).pack(anchor="w")

            tk.Label(
                card,
                textvariable=var,
                bg=CARD_BG,
                fg=TEXT_DARK,
                font=("Segoe UI", 17, "bold"),
            ).pack(anchor="w", pady=(6, 0))

        # Upcoming Renewals Table
        upcoming_box = ttk.LabelFrame(self, text="Upcoming Subscriptions", padding=12)
        upcoming_box.pack(fill="both", expand=True)

        columns = ("service", "category", "amount", "cycle", "next_date", "status")
        self.tree = ttk.Treeview(upcoming_box, columns=columns, show="headings", height=12)

        headings = {
            "service": ("Service", 180),
            "category": ("Category", 160),
            "amount": ("Amount (₹)", 110),
            "cycle": ("Billing Cycle", 110),
            "next_date": ("Next Payment Date", 140),
            "status": ("Status", 100),
        }
        for col, (text, width) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="w" if col in ("service", "category") else "center")

        self.tree.pack(fill="both", expand=True)

    def refresh_dashboard(self):
        subs = get_all_subscriptions(user_id=self.user_id)
        active_subs = [s for s in subs if s["status"] == "Active"]

        monthly_total = sum(_monthly_equivalent(s["amount"], s["billing_cycle"]) for s in active_subs)
        yearly_total = monthly_total * 12

        # Determine highest spending category
        category_totals: dict[str, float] = {}
        for s in active_subs:
            cat = s["category"]
            category_totals[cat] = category_totals.get(cat, 0.0) + _monthly_equivalent(
                s["amount"], s["billing_cycle"]
            )
        top_cat = max(category_totals, key=category_totals.get) if category_totals else "None"

        self.active_count_var.set(str(len(active_subs)))
        self.monthly_spend_var.set(f"₹{monthly_total:,.2f}")
        self.yearly_spend_var.set(f"₹{yearly_total:,.2f}")
        self.top_category_var.set(top_cat)

        for item in self.tree.get_children():
            self.tree.delete(item)

        for sub in active_subs:
            self.tree.insert(
                "",
                "end",
                values=(
                    sub["service_name"],
                    sub["category"],
                    f"{sub['amount']:.2f}",
                    sub["billing_cycle"],
                    sub["next_payment_date"],
                    sub["status"],
                ),
            )