import calendar
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

from gui.styles import BG_MAIN, CARD_BG, TEXT_DARK, TEXT_MUTED
from modules.subscriptions.subscription_service import (
    ensure_default_user,
    get_all_subscriptions,
)
from modules.payments.payments_service import (
    get_due_subscriptions,
    mark_subscription_paid,
    get_payment_history,
    add_reminder,
    get_reminders,
    update_reminder_status,
    delete_reminder,
)
from utils.date_utils import get_today_str


class PaymentsRemindersFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Main.TFrame", padding=20)
        self.user_id = ensure_default_user()
        self.sub_map: dict[str, int] = {}

        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        ttk.Label(
            self,
            text="Payments & Upcoming Reminders",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 12))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        # Tab 1: Upcoming & Due Payments
        self.due_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.due_tab, text="  Upcoming & Due Payments  ")
        self._build_due_tab()

        # Tab 2: Reminders & Calendar
        self.reminders_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.reminders_tab, text="  Reminders & Schedule  ")
        self._build_reminders_tab()

        # Tab 3: Payment History
        self.history_tab = ttk.Frame(self.notebook, style="Main.TFrame", padding=12)
        self.notebook.add(self.history_tab, text="  Payment History  ")
        self._build_history_tab()

    # ---------------- TAB 1: DUE PAYMENTS ----------------
    def _build_due_tab(self):
        action_bar = tk.Frame(self.due_tab, bg=BG_MAIN)
        action_bar.pack(fill="x", pady=(0, 10))

        tk.Label(
            action_bar,
            text="Payment Date (YYYY-MM-DD):",
            bg=BG_MAIN,
            fg=TEXT_DARK,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(0, 6))

        self.pay_date_var = tk.StringVar(value=get_today_str())
        ttk.Entry(action_bar, textvariable=self.pay_date_var, width=14).pack(
            side="left", padx=(0, 12)
        )

        ttk.Button(
            action_bar,
            text="Mark Selected as Paid",
            command=self.handle_mark_paid,
        ).pack(side="left")

        columns = ("id", "service", "category", "amount", "cycle", "due_date", "urgency")
        self.due_tree = ttk.Treeview(self.due_tab, columns=columns, show="headings", height=15)

        headings = {
            "id": ("ID", 50),
            "service": ("Service", 170),
            "category": ("Category", 150),
            "amount": ("Amount (₹)", 110),
            "cycle": ("Cycle", 100),
            "due_date": ("Due Date", 120),
            "urgency": ("Status / Due In", 140),
        }
        for col, (text, width) in headings.items():
            self.due_tree.heading(col, text=text)
            self.due_tree.column(
                col,
                width=width,
                anchor="w" if col in ("service", "category") else "center",
            )

        self.due_tree.tag_configure("overdue", background="#FEE2E2", foreground="#991B1B")
        self.due_tree.tag_configure("today", background="#FEF3C7", foreground="#92400E")
        self.due_tree.tag_configure("soon", background="#DBEAFE", foreground="#1E40AF")

        self.due_tree.pack(fill="both", expand=True)

    # ---------------- TAB 2: REMINDERS & CALENDAR ----------------
    def _build_reminders_tab(self):
        split = tk.Frame(self.reminders_tab, bg=BG_MAIN)
        split.pack(fill="both", expand=True)

        # Left: Schedule Reminder + Calendar Widget
        left_panel = tk.Frame(split, bg=BG_MAIN)
        left_panel.pack(side="left", fill="y", padx=(0, 14))

        form_box = ttk.LabelFrame(left_panel, text="Schedule Reminder", padding=12)
        form_box.pack(fill="x", pady=(0, 12))

        ttk.Label(form_box, text="Select Subscription:").pack(anchor="w", pady=(2, 2))
        self.rem_sub_var = tk.StringVar()
        self.rem_sub_combo = ttk.Combobox(
            form_box, textvariable=self.rem_sub_var, state="readonly", width=26
        )
        self.rem_sub_combo.pack(fill="x", pady=(0, 8))

        ttk.Label(form_box, text="Reminder Date (YYYY-MM-DD):").pack(anchor="w", pady=(2, 2))
        self.rem_date_var = tk.StringVar(value=get_today_str())
        ttk.Entry(form_box, textvariable=self.rem_date_var, width=28).pack(fill="x", pady=(0, 10))

        ttk.Button(form_box, text="Add Reminder", command=self.handle_add_reminder).pack(fill="x")

        # Python calendar module display for current month
        cal_box = ttk.LabelFrame(left_panel, text="Payment Month Calendar", padding=10)
        cal_box.pack(fill="both", expand=True)

        now = datetime.now()
        cal_text = calendar.month(now.year, now.month)
        tk.Label(
            cal_box,
            text=cal_text,
            font=("Consolas", 10),
            bg=CARD_BG,
            fg=TEXT_DARK,
            justify="left",
            padx=10,
            pady=8,
        ).pack(fill="both", expand=True)

        # Right: Reminders List
        right_panel = ttk.LabelFrame(split, text="Scheduled Reminders", padding=10)
        right_panel.pack(side="right", fill="both", expand=True)

        rem_btns = tk.Frame(right_panel, bg=CARD_BG)
        rem_btns.pack(fill="x", pady=(0, 8))

        ttk.Button(
            rem_btns,
            text="Mark Completed",
            command=lambda: self.handle_reminder_status("Completed"),
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            rem_btns,
            text="Dismiss",
            command=lambda: self.handle_reminder_status("Dismissed"),
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            rem_btns,
            text="Delete",
            command=self.handle_delete_reminder,
        ).pack(side="left")

        rem_cols = ("id", "service", "amount", "due_date", "rem_date", "status")
        self.rem_tree = ttk.Treeview(right_panel, columns=rem_cols, show="headings", height=14)
        rem_headings = {
            "id": ("ID", 45),
            "service": ("Service", 140),
            "amount": ("Amount (₹)", 90),
            "due_date": ("Due Date", 105),
            "rem_date": ("Remind On", 105),
            "status": ("Status", 95),
        }
        for col, (text, width) in rem_headings.items():
            self.rem_tree.heading(col, text=text)
            self.rem_tree.column(col, width=width, anchor="w" if col == "service" else "center")

        self.rem_tree.pack(fill="both", expand=True)

    # ---------------- TAB 3: PAYMENT HISTORY ----------------
    def _build_history_tab(self):
        self.total_paid_var = tk.StringVar(value="Total Recorded Payments: ₹0.00")
        tk.Label(
            self.history_tab,
            textvariable=self.total_paid_var,
            bg=BG_MAIN,
            fg=TEXT_DARK,
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        hist_cols = ("id", "service", "category", "amount", "due_date", "paid_date", "status")
        self.hist_tree = ttk.Treeview(self.history_tab, columns=hist_cols, show="headings", height=15)

        hist_headings = {
            "id": ("Pay ID", 60),
            "service": ("Service", 170),
            "category": ("Category", 150),
            "amount": ("Amount Paid (₹)", 120),
            "due_date": ("Due Date", 115),
            "paid_date": ("Paid Date", 115),
            "status": ("Status", 90),
        }
        for col, (text, width) in hist_headings.items():
            self.hist_tree.heading(col, text=text)
            self.hist_tree.column(
                col,
                width=width,
                anchor="w" if col in ("service", "category") else "center",
            )

        self.hist_tree.pack(fill="both", expand=True)

    # ---------------- REFRESH & HANDLERS ----------------
    def refresh_all(self):
        self.refresh_due_table()
        self.refresh_reminders()
        self.refresh_history()

    def refresh_due_table(self):
        for item in self.due_tree.get_children():
            self.due_tree.delete(item)

        due_subs = get_due_subscriptions(self.user_id)
        for sub in due_subs:
            days = sub["days_remaining"]
            tag = ""
            if days < 0:
                tag = "overdue"
            elif days == 0:
                tag = "today"
            elif days <= 7:
                tag = "soon"

            self.due_tree.insert(
                "",
                "end",
                values=(
                    sub["subscription_id"],
                    sub["service_name"],
                    sub["category"],
                    f"{sub['amount']:.2f}",
                    sub["billing_cycle"],
                    sub["next_payment_date"],
                    sub["urgency"],
                ),
                tags=(tag,) if tag else (),
            )

    def refresh_reminders(self):
        subs = get_all_subscriptions(user_id=self.user_id, status="Active")
        self.sub_map = {
            f"{s['service_name']} (Due: {s['next_payment_date']})": s["subscription_id"]
            for s in subs
        }
        self.rem_sub_combo["values"] = list(self.sub_map.keys())
        if self.sub_map and not self.rem_sub_var.get():
            self.rem_sub_var.set(next(iter(self.sub_map.keys())))

        for item in self.rem_tree.get_children():
            self.rem_tree.delete(item)

        for rem in get_reminders(self.user_id):
            self.rem_tree.insert(
                "",
                "end",
                values=(
                    rem["reminder_id"],
                    rem["service_name"],
                    f"{rem['amount']:.2f}",
                    rem["next_payment_date"],
                    rem["reminder_date"],
                    rem["status"],
                ),
            )

    def refresh_history(self):
        for item in self.hist_tree.get_children():
            self.hist_tree.delete(item)

        records = get_payment_history(self.user_id)
        total = 0.0
        for rec in records:
            total += float(rec["amount"])
            self.hist_tree.insert(
                "",
                "end",
                values=(
                    rec["payment_id"],
                    rec["service_name"],
                    rec["category"],
                    f"{rec['amount']:.2f}",
                    rec["due_date"],
                    rec["payment_date"] or "-",
                    rec["status"],
                ),
            )
        self.total_paid_var.set(f"Total Recorded Payments: ₹{total:,.2f}")

    def handle_mark_paid(self):
        selected = self.due_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a subscription to mark as paid.")
            return

        values = self.due_tree.item(selected[0], "values")
        sub_id = int(values[0])
        service_name = values[1]

        try:
            new_date = mark_subscription_paid(sub_id, self.pay_date_var.get())
            messagebox.showinfo(
                "Payment Recorded",
                f"Payment logged for '{service_name}'.\nNext payment date updated to {new_date}.",
            )
            self.refresh_all()
        except ValueError as exc:
            messagebox.showerror("Invalid Input", str(exc))

    def handle_add_reminder(self):
        selected_label = self.rem_sub_var.get()
        if selected_label not in self.sub_map:
            messagebox.showwarning("Missing Subscription", "Please select a subscription.")
            return

        sub_id = self.sub_map[selected_label]
        try:
            add_reminder(sub_id, self.rem_date_var.get())
            messagebox.showinfo("Reminder Added", "Payment reminder scheduled.")
            self.refresh_reminders()
        except ValueError:
            messagebox.showerror("Invalid Date", "Reminder date must be in YYYY-MM-DD format.")

    def handle_reminder_status(self, new_status: str):
        selected = self.rem_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a reminder first.")
            return

        rem_id = int(self.rem_tree.item(selected[0], "values")[0])
        update_reminder_status(rem_id, new_status)
        self.refresh_reminders()

    def handle_delete_reminder(self):
        selected = self.rem_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a reminder to delete.")
            return

        rem_id = int(self.rem_tree.item(selected[0], "values")[0])
        delete_reminder(rem_id)
        self.refresh_reminders()