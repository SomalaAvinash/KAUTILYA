import tkinter as tk
from tkinter import ttk, messagebox

from modules.subscriptions.subscription_service import (
    ensure_default_user,
    add_subscription,
    get_all_subscriptions,
    update_subscription,
    delete_subscription,
)
from utils.validators import (
    validate_subscription_input,
    VALID_BILLING_CYCLES,
    VALID_STATUSES,
)
from utils.date_utils import get_today_str


CATEGORIES = (
    "OTT & Streaming",
    "Music & Audio",
    "Cloud Storage",
    "Software & Apps",
    "Fitness & Gym",
    "Insurance",
    "Utilities & Telecom",
    "Other",
)


class SubscriptionManagerFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=15)
        self.user_id = ensure_default_user()
        self.selected_subscription_id: int | None = None

        self._build_ui()
        self.refresh_table()

    def _build_ui(self):
        # Header
        header = ttk.Label(
            self,
            text="Subscription Management",
            font=("Segoe UI", 16, "bold"),
        )
        header.pack(anchor="w", pady=(0, 12))

        # Main split container
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)

        # --- Left Panel: Form ---
        form_frame = ttk.LabelFrame(container, text="Subscription Details", padding=15)
        form_frame.pack(side="left", fill="y", padx=(0, 15))

        self.service_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.amount_var = tk.StringVar()
        self.cycle_var = tk.StringVar(value="Monthly")
        self.next_date_var = tk.StringVar(value=get_today_str())
        self.status_var = tk.StringVar(value="Active")
        self.last_used_var = tk.StringVar()

        fields = [
            ("Service Name *", ttk.Entry(form_frame, textvariable=self.service_var, width=28)),
            (
                "Category *",
                ttk.Combobox(
                    form_frame,
                    textvariable=self.category_var,
                    values=CATEGORIES,
                    width=25,
                ),
            ),
            ("Amount (₹) *", ttk.Entry(form_frame, textvariable=self.amount_var, width=28)),
            (
                "Billing Cycle *",
                ttk.Combobox(
                    form_frame,
                    textvariable=self.cycle_var,
                    values=VALID_BILLING_CYCLES,
                    state="readonly",
                    width=25,
                ),
            ),
            (
                "Next Payment (YYYY-MM-DD) *",
                ttk.Entry(form_frame, textvariable=self.next_date_var, width=28),
            ),
            (
                "Status *",
                ttk.Combobox(
                    form_frame,
                    textvariable=self.status_var,
                    values=VALID_STATUSES,
                    state="readonly",
                    width=25,
                ),
            ),
            (
                "Last Used (YYYY-MM-DD)",
                ttk.Entry(form_frame, textvariable=self.last_used_var, width=28),
            ),
        ]

        for row_idx, (label_text, widget) in enumerate(fields):
            ttk.Label(form_frame, text=label_text).grid(
                row=row_idx * 2, column=0, sticky="w", pady=(4, 1)
            )
            widget.grid(row=row_idx * 2 + 1, column=0, sticky="ew", pady=(0, 6))

        # Action Buttons
        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=len(fields) * 2, column=0, pady=(12, 0), sticky="ew")

        ttk.Button(btn_frame, text="Add", command=self.handle_add, width=10).grid(
            row=0, column=0, padx=2, pady=3
        )
        ttk.Button(btn_frame, text="Update", command=self.handle_update, width=10).grid(
            row=0, column=1, padx=2, pady=3
        )
        ttk.Button(btn_frame, text="Delete", command=self.handle_delete, width=10).grid(
            row=1, column=0, padx=2, pady=3
        )
        ttk.Button(btn_frame, text="Clear", command=self.clear_form, width=10).grid(
            row=1, column=1, padx=2, pady=3
        )

        # --- Right Panel: Table & Filter ---
        table_frame = ttk.LabelFrame(container, text="All Subscriptions", padding=10)
        table_frame.pack(side="right", fill="both", expand=True)

        # Filter bar
        filter_bar = ttk.Frame(table_frame)
        filter_bar.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_bar, text="Filter by Status:").pack(side="left", padx=(0, 6))
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.filter_var,
            values=("All",) + VALID_STATUSES,
            state="readonly",
            width=14,
        )
        filter_combo.pack(side="left")
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_table())

        # Treeview
        columns = ("id", "service", "category", "amount", "cycle", "next_date", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=16)

        headings = {
            "id": ("ID", 45),
            "service": ("Service", 140),
            "category": ("Category", 125),
            "amount": ("Amount (₹)", 90),
            "cycle": ("Cycle", 85),
            "next_date": ("Next Payment", 105),
            "status": ("Status", 80),
        }

        for col, (text, width) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center" if col in ("id", "amount", "cycle", "next_date", "status") else "w")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.on_row_select)

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        status_filter = self.filter_var.get()
        subscriptions = get_all_subscriptions(user_id=self.user_id, status=status_filter)

        for sub in subscriptions:
            self.tree.insert(
                "",
                "end",
                values=(
                    sub["subscription_id"],
                    sub["service_name"],
                    sub["category"],
                    f"{sub['amount']:.2f}",
                    sub["billing_cycle"],
                    sub["next_payment_date"],
                    sub["status"],
                ),
            )

    def on_row_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return

        values = self.tree.item(selected[0], "values")
        self.selected_subscription_id = int(values[0])
        self.service_var.set(values[1])
        self.category_var.set(values[2])
        self.amount_var.set(values[3])
        self.cycle_var.set(values[4])
        self.next_date_var.set(values[5])
        self.status_var.set(values[6])

    def handle_add(self):
        is_valid, error_msg, amount = validate_subscription_input(
            self.service_var.get(),
            self.category_var.get(),
            self.amount_var.get(),
            self.cycle_var.get(),
            self.next_date_var.get(),
            self.status_var.get(),
        )
        if not is_valid:
            messagebox.showerror("Validation Error", error_msg)
            return

        last_used = self.last_used_var.get().strip() or None
        add_subscription(
            user_id=self.user_id,
            service_name=self.service_var.get(),
            category=self.category_var.get(),
            amount=amount,
            billing_cycle=self.cycle_var.get(),
            next_payment_date=self.next_date_var.get(),
            status=self.status_var.get(),
            last_used_date=last_used,
        )
        messagebox.showinfo("Success", "Subscription added successfully!")
        self.clear_form()
        self.refresh_table()

    def handle_update(self):
        if self.selected_subscription_id is None:
            messagebox.showwarning("No Selection", "Select a subscription from the table first.")
            return

        is_valid, error_msg, amount = validate_subscription_input(
            self.service_var.get(),
            self.category_var.get(),
            self.amount_var.get(),
            self.cycle_var.get(),
            self.next_date_var.get(),
            self.status_var.get(),
        )
        if not is_valid:
            messagebox.showerror("Validation Error", error_msg)
            return

        last_used = self.last_used_var.get().strip() or None
        update_subscription(
            subscription_id=self.selected_subscription_id,
            service_name=self.service_var.get(),
            category=self.category_var.get(),
            amount=amount,
            billing_cycle=self.cycle_var.get(),
            next_payment_date=self.next_date_var.get(),
            status=self.status_var.get(),
            last_used_date=last_used,
        )
        messagebox.showinfo("Updated", "Subscription updated successfully!")
        self.clear_form()
        self.refresh_table()

    def handle_delete(self):
        if self.selected_subscription_id is None:
            messagebox.showwarning("No Selection", "Select a subscription from the table to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete '{self.service_var.get()}'?",
        )
        if confirm:
            delete_subscription(self.selected_subscription_id)
            messagebox.showinfo("Deleted", "Subscription deleted.")
            self.clear_form()
            self.refresh_table()

    def clear_form(self):
        self.selected_subscription_id = None
        self.service_var.set("")
        self.category_var.set(CATEGORIES[0])
        self.amount_var.set("")
        self.cycle_var.set("Monthly")
        self.next_date_var.set(get_today_str())
        self.status_var.set("Active")
        self.last_used_var.set("")
        for item in self.tree.selection():
            self.tree.selection_remove(item)