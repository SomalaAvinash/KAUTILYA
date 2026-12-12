import tkinter as tk
from tkinter import ttk, messagebox

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from gui.styles import BG_MAIN, CARD_BG, TEXT_DARK, TEXT_MUTED
from modules.subscriptions.subscription_service import get_all_subscriptions
from modules.analytics.analytics_service import (
    monthly_equivalent,
    get_category_breakdown,
    get_member_spend_breakdown,
    get_price_history_records,
    detect_unused_subscriptions,
    log_subscription_usage,
)
from utils.date_utils import get_today_str


class AnalyticsIntelligenceFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Main.TFrame", padding=20)
        self.calc_vars: dict[int, tuple[tk.BooleanVar, float]] = {}

        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        ttk.Label(
            self,
            text="Expense Analytics & Subscription Intelligence",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        # Tab 1: Matplotlib Visual Charts
        self.charts_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.charts_tab, text="  Expense Charts  ")
        self._build_charts_tab()

        # Tab 2: Unused Subscription Detector
        self.unused_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.unused_tab, text="  Unused Subscription Detector  ")
        self._build_unused_tab()

        # Tab 3: Price Hike Tracker
        self.price_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.price_tab, text="  Price Increase Tracker  ")
        self._build_price_tab()

        # Tab 4: Cancellation Savings Calculator
        self.savings_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.savings_tab, text="  Cancellation Savings Calculator  ")
        self._build_savings_tab()

    # ---------------- TAB 1: MATPLOTLIB CHARTS ----------------
    def _build_charts_tab(self):
        self.chart_container = tk.Frame(self.charts_tab, bg=CARD_BG)
        self.chart_container.pack(fill="both", expand=True)

    def render_charts(self):
        for widget in self.chart_container.winfo_children():
            widget.destroy()

        cat_data = get_category_breakdown()
        mem_data = get_member_spend_breakdown()

        fig = Figure(figsize=(9.5, 4.4), dpi=100, facecolor=CARD_BG)
        ax1 = fig.add_subplot(121)
        ax2 = fig.add_subplot(122)

        # Chart 1: Category-wise Monthly Spend Pie Chart
        if cat_data:
            labels = [c["category"] for c in cat_data]
            values = [c["monthly"] for c in cat_data]
            ax1.pie(
                values,
                labels=labels,
                autopct="%1.1f%%",
                startangle=140,
                textprops={"fontsize": 8},
            )
            ax1.set_title("Monthly Spend by Category", fontsize=11, fontweight="bold")
        else:
            ax1.text(0.5, 0.5, "No Active Subscriptions", ha="center", va="center")

        # Chart 2: Member-wise Monthly vs Yearly Spend Bar Chart
        if mem_data:
            names = [m["name"] for m in mem_data]
            monthly_vals = [m["monthly"] for m in mem_data]
            bars = ax2.bar(names, monthly_vals, color="#2563EB", width=0.45)
            ax2.set_title("Monthly Spend by Family Member (₹)", fontsize=11, fontweight="bold")
            ax2.set_ylabel("Amount (₹)")
            ax2.grid(axis="y", linestyle="--", alpha=0.4)
            for bar in bars:
                h = bar.get_height()
                ax2.annotate(
                    f"₹{h:,.0f}",
                    xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                )
        else:
            ax2.text(0.5, 0.5, "No Member Data", ha="center", va="center")

        fig.tight_layout(pad=2.0)

        canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ---------------- TAB 2: UNUSED SUBSCRIPTIONS ----------------
    def _build_unused_tab(self):
        controls = tk.Frame(self.unused_tab, bg=BG_MAIN)
        controls.pack(fill="x", pady=(0, 10))

        tk.Label(
            controls,
            text="Inactivity Threshold (Days):",
            bg=BG_MAIN,
            fg=TEXT_DARK,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(0, 6))

        self.threshold_var = tk.StringVar(value="30")
        ttk.Entry(controls, textvariable=self.threshold_var, width=8).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            controls, text="Scan Unused", command=self.refresh_unused
        ).pack(side="left", padx=(0, 16))

        ttk.Button(
            controls,
            text="Log Usage Today (Mark Active)",
            command=self.handle_log_usage,
        ).pack(side="left")

        self.unused_summary_var = tk.StringVar(value="Potential Monthly Waste: ₹0.00")
        tk.Label(
            controls,
            textvariable=self.unused_summary_var,
            bg=BG_MAIN,
            fg="#B91C1C",
            font=("Segoe UI", 10, "bold"),
        ).pack(side="right")

        cols = ("id", "service", "owner", "category", "monthly", "yearly", "last_used", "reason")
        self.unused_tree = ttk.Treeview(self.unused_tab, columns=cols, show="headings", height=14)

        headings = {
            "id": ("ID", 45),
            "service": ("Service", 130),
            "owner": ("Member", 100),
            "category": ("Category", 120),
            "monthly": ("Monthly (₹)", 95),
            "yearly": ("Yearly (₹)", 95),
            "last_used": ("Last Used", 95),
            "reason": ("Detection Reason", 180),
        }
        for col, (text, width) in headings.items():
            self.unused_tree.heading(col, text=text)
            self.unused_tree.column(
                col,
                width=width,
                anchor="w" if col in ("service", "owner", "category", "reason") else "center",
            )

        self.unused_tree.pack(fill="both", expand=True)

    # ---------------- TAB 3: PRICE INCREASE TRACKER ----------------
    def _build_price_tab(self):
        tk.Label(
            self.price_tab,
            text="Automatic log of subscription price changes when amounts are updated:",
            bg=BG_MAIN,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(0, 8))

        cols = ("id", "service", "category", "old", "new", "diff", "pct", "date")
        self.price_tree = ttk.Treeview(self.price_tab, columns=cols, show="headings", height=15)

        headings = {
            "id": ("ID", 50),
            "service": ("Service", 160),
            "category": ("Category", 140),
            "old": ("Old Price (₹)", 105),
            "new": ("New Price (₹)", 105),
            "diff": ("Change (₹)", 100),
            "pct": ("Change %", 90),
            "date": ("Changed Date", 110),
        }
        for col, (text, width) in headings.items():
            self.price_tree.heading(col, text=text)
            self.price_tree.column(
                col,
                width=width,
                anchor="w" if col in ("service", "category") else "center",
            )

        self.price_tree.tag_configure("hike", background="#FEE2E2", foreground="#991B1B")
        self.price_tree.tag_configure("drop", background="#DCFCE7", foreground="#166534")

        self.price_tree.pack(fill="both", expand=True)

    # ---------------- TAB 4: CANCELLATION SAVINGS CALCULATOR ----------------
    def _build_savings_tab(self):
        split = tk.Frame(self.savings_tab, bg=BG_MAIN)
        split.pack(fill="both", expand=True)

        # Left: Checkboxes for Active Subscriptions
        left_box = ttk.LabelFrame(
            split, text="Select Subscriptions to Simulate Cancelling", padding=12
        )
        left_box.pack(side="left", fill="both", expand=True, padx=(0, 14))

        btn_row = tk.Frame(left_box, bg=CARD_BG)
        btn_row.pack(fill="x", pady=(0, 8))

        ttk.Button(
            btn_row,
            text="Select Unused Only",
            command=self.select_unused_in_calculator,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            btn_row,
            text="Clear Selection",
            command=self.clear_calculator_selection,
        ).pack(side="left")

        self.checklist_frame = tk.Frame(left_box, bg=CARD_BG)
        self.checklist_frame.pack(fill="both", expand=True)

        # Right: Live Savings Projection Card
        right_box = ttk.LabelFrame(split, text="Estimated Cancellation Savings", padding=18)
        right_box.pack(side="right", fill="y")

        self.save_monthly_var = tk.StringVar(value="₹0.00")
        self.save_6mo_var = tk.StringVar(value="₹0.00")
        self.save_yearly_var = tk.StringVar(value="₹0.00")
        self.save_count_var = tk.StringVar(value="0 subscriptions selected")

        for label, var in [
            ("Monthly Savings", self.save_monthly_var),
            ("6-Month Savings", self.save_6mo_var),
            ("Annual (1-Year) Savings", self.save_yearly_var),
        ]:
            tk.Label(
                right_box,
                text=label,
                bg=CARD_BG,
                fg=TEXT_MUTED,
                font=("Segoe UI", 10),
            ).pack(anchor="w", pady=(8, 0))
            tk.Label(
                right_box,
                textvariable=var,
                bg=CARD_BG,
                fg="#15803D",
                font=("Segoe UI", 18, "bold"),
            ).pack(anchor="w", pady=(2, 8))

        tk.Label(
            right_box,
            textvariable=self.save_count_var,
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "italic"),
        ).pack(anchor="w", pady=(12, 0))

    # ---------------- REFRESH & HANDLERS ----------------
    def refresh_all(self):
        self.render_charts()
        self.refresh_unused()
        self.refresh_price_history()
        self.refresh_savings_calculator()

    def refresh_unused(self):
        try:
            threshold = int(self.threshold_var.get())
        except ValueError:
            threshold = 30
            self.threshold_var.set("30")

        for item in self.unused_tree.get_children():
            self.unused_tree.delete(item)

        flagged = detect_unused_subscriptions(threshold)
        total_waste = sum(s["monthly_cost"] for s in flagged)
        self.unused_summary_var.set(
            f"Potential Monthly Waste: ₹{total_waste:,.2f} ({len(flagged)} flagged)"
        )

        for s in flagged:
            self.unused_tree.insert(
                "",
                "end",
                values=(
                    s["subscription_id"],
                    s["service_name"],
                    s["owner_name"],
                    s["category"],
                    f"{s['monthly_cost']:,.2f}",
                    f"{s['yearly_cost']:,.2f}",
                    s["last_used_date"] or "Never",
                    s["reason"],
                ),
            )

    def handle_log_usage(self):
        selected = self.unused_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a subscription to log usage.")
            return

        values = self.unused_tree.item(selected[0], "values")
        sub_id = int(values[0])
        service_name = values[1]
        today = log_subscription_usage(sub_id, get_today_str())
        messagebox.showinfo(
            "Usage Logged",
            f"Recorded usage for '{service_name}' on {today}.",
        )
        self.refresh_unused()

    def refresh_price_history(self):
        for item in self.price_tree.get_children():
            self.price_tree.delete(item)

        for rec in get_price_history_records():
            diff = rec["difference"]
            tag = "hike" if diff > 0 else ("drop" if diff < 0 else "")
            sign = "+" if diff > 0 else ""
            self.price_tree.insert(
                "",
                "end",
                values=(
                    rec["history_id"],
                    rec["service_name"],
                    rec["category"],
                    f"{rec['old_price']:,.2f}",
                    f"{rec['new_price']:,.2f}",
                    f"{sign}{diff:,.2f}",
                    f"{sign}{rec['pct_change']:.1f}%",
                    rec["changed_date"],
                ),
                tags=(tag,) if tag else (),
            )

    def refresh_savings_calculator(self):
        for widget in self.checklist_frame.winfo_children():
            widget.destroy()

        self.calc_vars.clear()
        subs = get_all_subscriptions(status="Active")

        for s in subs:
            m_cost = monthly_equivalent(s["amount"], s["billing_cycle"])
            var = tk.BooleanVar(value=False)
            self.calc_vars[s["subscription_id"]] = (var, m_cost)

            cb = tk.Checkbutton(
                self.checklist_frame,
                text=f"{s['service_name']} ({s['category']}) — ₹{m_cost:,.2f}/mo",
                variable=var,
                bg=CARD_BG,
                fg=TEXT_DARK,
                font=("Segoe UI", 10),
                anchor="w",
                command=self.recalculate_savings,
            )
            cb.pack(fill="x", pady=3)

        self.recalculate_savings()

    def recalculate_savings(self):
        monthly_saved = 0.0
        count = 0
        for var, m_cost in self.calc_vars.values():
            if var.get():
                monthly_saved += m_cost
                count += 1

        self.save_monthly_var.set(f"₹{monthly_saved:,.2f}")
        self.save_6mo_var.set(f"₹{monthly_saved * 6:,.2f}")
        self.save_yearly_var.set(f"₹{monthly_saved * 12:,.2f}")
        self.save_count_var.set(f"{count} subscription(s) selected")

    def select_unused_in_calculator(self):
        unused_ids = {s["subscription_id"] for s in detect_unused_subscriptions(30)}
        for sub_id, (var, _) in self.calc_vars.items():
            var.set(sub_id in unused_ids)
        self.recalculate_savings()

    def clear_calculator_selection(self):
        for var, _ in self.calc_vars.values():
            var.set(False)
        self.recalculate_savings()