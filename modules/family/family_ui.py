import tkinter as tk
from tkinter import ttk, messagebox

from gui.styles import BG_MAIN, CARD_BG, TEXT_DARK, TEXT_MUTED
from modules.subscriptions.subscription_service import (
    ensure_default_user,
    get_all_subscriptions,
)
from modules.family.family_service import (
    get_or_create_default_family,
    get_family_details,
    update_family_name,
    add_family_member,
    remove_family_member,
    get_family_expense_comparison,
    assign_subscription_to_member,
)


ROLES = ("Member", "Spouse", "Parent", "Child", "Admin")


class FamilyManagerFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Main.TFrame", padding=20)
        self.primary_user_id = ensure_default_user()
        self.family_id = get_or_create_default_family(self.primary_user_id)

        self.member_map: dict[str, int] = {}
        self.sub_map: dict[str, int] = {}

        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        # Top Title + Family Name Editor
        top_bar = tk.Frame(self, bg=BG_MAIN)
        top_bar.pack(fill="x", pady=(0, 14))

        ttk.Label(
            top_bar,
            text="Family Management & Expense Comparison",
            style="Title.TLabel",
        ).pack(side="left")

        fam_edit = tk.Frame(top_bar, bg=BG_MAIN)
        fam_edit.pack(side="right")

        tk.Label(
            fam_edit,
            text="Family Name:",
            bg=BG_MAIN,
            fg=TEXT_DARK,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(0, 6))

        family = get_family_details(self.family_id)
        self.family_name_var = tk.StringVar(
            value=family["family_name"] if family else "My Family"
        )
        ttk.Entry(fam_edit, textvariable=self.family_name_var, width=20).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(fam_edit, text="Rename", command=self.handle_rename_family).pack(
            side="left"
        )

        # Split Container
        container = tk.Frame(self, bg=BG_MAIN)
        container.pack(fill="both", expand=True)

        # --- Left Column: Add Member + Assign Subscription ---
        left_col = tk.Frame(container, bg=BG_MAIN)
        left_col.pack(side="left", fill="y", padx=(0, 15))

        # Card 1: Add Family Member
        add_box = ttk.LabelFrame(left_col, text="Add Family Member", padding=12)
        add_box.pack(fill="x", pady=(0, 14))

        ttk.Label(add_box, text="Member Name *").pack(anchor="w", pady=(2, 2))
        self.member_name_var = tk.StringVar()
        ttk.Entry(add_box, textvariable=self.member_name_var, width=28).pack(
            fill="x", pady=(0, 8)
        )

        ttk.Label(add_box, text="Email (Optional)").pack(anchor="w", pady=(2, 2))
        self.member_email_var = tk.StringVar()
        ttk.Entry(add_box, textvariable=self.member_email_var, width=28).pack(
            fill="x", pady=(0, 8)
        )

        ttk.Label(add_box, text="Role").pack(anchor="w", pady=(2, 2))
        self.member_role_var = tk.StringVar(value="Member")
        ttk.Combobox(
            add_box,
            textvariable=self.member_role_var,
            values=ROLES,
            state="readonly",
            width=25,
        ).pack(fill="x", pady=(0, 10))

        ttk.Button(
            add_box, text="Add Member", command=self.handle_add_member
        ).pack(fill="x")

        # Card 2: Assign Subscription to Member
        assign_box = ttk.LabelFrame(
            left_col, text="Assign Subscription to Member", padding=12
        )
        assign_box.pack(fill="x")

        ttk.Label(assign_box, text="Select Subscription:").pack(anchor="w", pady=(2, 2))
        self.assign_sub_var = tk.StringVar()
        self.assign_sub_combo = ttk.Combobox(
            assign_box, textvariable=self.assign_sub_var, state="readonly", width=26
        )
        self.assign_sub_combo.pack(fill="x", pady=(0, 8))

        ttk.Label(assign_box, text="Assign To Member:").pack(anchor="w", pady=(2, 2))
        self.assign_member_var = tk.StringVar()
        self.assign_member_combo = ttk.Combobox(
            assign_box, textvariable=self.assign_member_var, state="readonly", width=26
        )
        self.assign_member_combo.pack(fill="x", pady=(0, 10))

        ttk.Button(
            assign_box,
            text="Assign Subscription",
            command=self.handle_assign_subscription,
        ).pack(fill="x")

        # --- Right Column: Family Expense Comparison Table ---
        right_col = ttk.LabelFrame(
            container, text="Family-Wise Expense Comparison", padding=12
        )
        right_col.pack(side="right", fill="both", expand=True)

        summary_bar = tk.Frame(right_col, bg=CARD_BG)
        summary_bar.pack(fill="x", pady=(0, 10))

        self.family_total_var = tk.StringVar(
            value="Total Family Monthly Spend: ₹0.00  |  Yearly: ₹0.00"
        )
        tk.Label(
            summary_bar,
            textvariable=self.family_total_var,
            bg=CARD_BG,
            fg=TEXT_DARK,
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        ttk.Button(
            summary_bar,
            text="Remove Selected Member",
            command=self.handle_remove_member,
        ).pack(side="right")

        cols = ("id", "name", "role", "email", "subs", "monthly", "yearly", "share")
        self.tree = ttk.Treeview(right_col, columns=cols, show="headings", height=15)

        headings = {
            "id": ("ID", 45),
            "name": ("Member Name", 130),
            "role": ("Role", 85),
            "email": ("Email", 150),
            "subs": ("Active Subs", 85),
            "monthly": ("Monthly (₹)", 105),
            "yearly": ("Yearly (₹)", 110),
            "share": ("Share %", 80),
        }
        for col, (text, width) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(
                col,
                width=width,
                anchor="w" if col in ("name", "email") else "center",
            )

        self.tree.pack(fill="both", expand=True)

    def refresh_all(self):
        members = get_family_expense_comparison(self.family_id)
        total_monthly = sum(m["monthly_spend"] for m in members)
        total_yearly = total_monthly * 12

        self.family_total_var.set(
            f"Total Family Monthly Spend: ₹{total_monthly:,.2f}  |  Yearly: ₹{total_yearly:,.2f}"
        )

        # Populate comparison table
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.member_map = {}
        for m in members:
            share_pct = (
                (m["monthly_spend"] / total_monthly * 100) if total_monthly > 0 else 0.0
            )
            self.tree.insert(
                "",
                "end",
                values=(
                    m["user_id"],
                    m["name"],
                    m["role"],
                    m["email"] or "-",
                    m["active_count"],
                    f"{m['monthly_spend']:,.2f}",
                    f"{m['yearly_spend']:,.2f}",
                    f"{share_pct:.1f}%",
                ),
            )
            self.member_map[f"{m['name']} ({m['role']})"] = m["user_id"]

        self.assign_member_combo["values"] = list(self.member_map.keys())
        if self.member_map:
            self.assign_member_var.set(next(iter(self.member_map.keys())))

        # Populate subscriptions dropdown (all users in family)
        all_subs = get_all_subscriptions()
        user_lookup = {m["user_id"]: m["name"] for m in members}
        self.sub_map = {}
        for s in all_subs:
            owner = user_lookup.get(s["user_id"], "Unassigned")
            label = f"{s['service_name']} (₹{s['amount']:.0f} - {owner})"
            self.sub_map[label] = s["subscription_id"]

        self.assign_sub_combo["values"] = list(self.sub_map.keys())
        if self.sub_map:
            self.assign_sub_var.set(next(iter(self.sub_map.keys())))

    def handle_rename_family(self):
        try:
            update_family_name(self.family_id, self.family_name_var.get())
            messagebox.showinfo("Updated", "Family name updated!")
        except ValueError as exc:
            messagebox.showerror("Invalid Name", str(exc))

    def handle_add_member(self):
        try:
            add_family_member(
                family_id=self.family_id,
                name=self.member_name_var.get(),
                email=self.member_email_var.get(),
                role=self.member_role_var.get(),
            )
            messagebox.showinfo("Member Added", "Family member added successfully!")
            self.member_name_var.set("")
            self.member_email_var.set("")
            self.member_role_var.set("Member")
            self.refresh_all()
        except ValueError as exc:
            messagebox.showerror("Validation Error", str(exc))

    def handle_assign_subscription(self):
        sub_label = self.assign_sub_var.get()
        mem_label = self.assign_member_var.get()
        if sub_label not in self.sub_map or mem_label not in self.member_map:
            messagebox.showwarning(
                "Missing Selection", "Select both a subscription and a family member."
            )
            return

        assign_subscription_to_member(
            self.sub_map[sub_label], self.member_map[mem_label]
        )
        messagebox.showinfo("Assigned", "Subscription assigned to member!")
        self.refresh_all()

    def handle_remove_member(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Select a family member to remove.")
            return

        values = self.tree.item(selected[0], "values")
        user_id = int(values[0])
        name = values[1]

        if not messagebox.askyesno(
            "Confirm Remove",
            f"Remove '{name}' from the family? Their subscriptions will transfer to Admin.",
        ):
            return

        try:
            remove_family_member(self.family_id, user_id)
            messagebox.showinfo("Removed", f"'{name}' removed from family.")
            self.refresh_all()
        except ValueError as exc:
            messagebox.showerror("Cannot Remove", str(exc))