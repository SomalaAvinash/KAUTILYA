import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from gui.styles import BG_MAIN, CARD_BG, TEXT_DARK, TEXT_MUTED
from reports.export_csv import (
    export_subscriptions_csv,
    export_payments_csv,
    export_expense_summary_csv,
)
from reports.report_generator import (
    backup_database_to_json,
    restore_database_from_json,
)
from utils.date_utils import get_today_str


class ReportsBackupFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Main.TFrame", padding=20)
        self._build_ui()

    def _build_ui(self):
        ttk.Label(
            self,
            text="Reports & Data Backup",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 14))

        # --- Section 1: CSV Exports ---
        csv_box = ttk.LabelFrame(
            self, text="Export Reports (CSV Format)", padding=16
        )
        csv_box.pack(fill="x", pady=(0, 16))

        tk.Label(
            csv_box,
            text="Generate spreadsheet-compatible CSV reports for your subscriptions, payments, and expense summaries:",
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(0, 12))

        csv_btn_row = tk.Frame(csv_box, bg=CARD_BG)
        csv_btn_row.pack(fill="x")

        ttk.Button(
            csv_btn_row,
            text="Export All Subscriptions (.csv)",
            command=self.handle_export_subscriptions,
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            csv_btn_row,
            text="Export Payment History (.csv)",
            command=self.handle_export_payments,
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            csv_btn_row,
            text="Export Expense Summary (.csv)",
            command=self.handle_export_summary,
        ).pack(side="left")

        # --- Section 2: JSON Backup & Restore ---
        json_box = ttk.LabelFrame(
            self, text="Database Backup & Restore (JSON Format)", padding=16
        )
        json_box.pack(fill="x", pady=(0, 16))

        tk.Label(
            json_box,
            text="Create a complete local backup of all 8 database tables or restore from an existing JSON backup file:",
            bg=CARD_BG,
            fg=TEXT_MUTED,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(0, 12))

        json_btn_row = tk.Frame(json_box, bg=CARD_BG)
        json_btn_row.pack(fill="x")

        ttk.Button(
            json_btn_row,
            text="Create Full JSON Backup",
            command=self.handle_json_backup,
        ).pack(side="left", padx=(0, 10))

        ttk.Button(
            json_btn_row,
            text="Restore from JSON Backup",
            command=self.handle_json_restore,
        ).pack(side="left")

        # --- Activity Log Box ---
        log_box = ttk.LabelFrame(self, text="Operation Log", padding=12)
        log_box.pack(fill="both", expand=True)

        self.log_text = tk.Text(
            log_box,
            height=10,
            bg=CARD_BG,
            fg=TEXT_DARK,
            font=("Consolas", 10),
            state="disabled",
            relief="flat",
        )
        self.log_text.pack(fill="both", expand=True)
        self._append_log("Ready to export reports or manage JSON backups.")

    def _append_log(self, message: str):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"• {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def handle_export_subscriptions(self):
        filepath = filedialog.asksaveasfilename(
            title="Save Subscriptions CSV",
            defaultextension=".csv",
            initialfile=f"kautilya_subscriptions_{get_today_str()}.csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not filepath:
            return

        count = export_subscriptions_csv(filepath)
        self._append_log(f"Exported {count} subscription(s) to {filepath}")
        messagebox.showinfo("Export Complete", f"Exported {count} subscription(s) to CSV.")

    def handle_export_payments(self):
        filepath = filedialog.asksaveasfilename(
            title="Save Payment History CSV",
            defaultextension=".csv",
            initialfile=f"kautilya_payments_{get_today_str()}.csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not filepath:
            return

        count = export_payments_csv(filepath)
        self._append_log(f"Exported {count} payment record(s) to {filepath}")
        messagebox.showinfo("Export Complete", f"Exported {count} payment record(s) to CSV.")

    def handle_export_summary(self):
        filepath = filedialog.asksaveasfilename(
            title="Save Expense Summary CSV",
            defaultextension=".csv",
            initialfile=f"kautilya_expense_summary_{get_today_str()}.csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not filepath:
            return

        export_expense_summary_csv(filepath)
        self._append_log(f"Exported category & family expense summary to {filepath}")
        messagebox.showinfo("Export Complete", "Expense summary exported to CSV.")

    def handle_json_backup(self):
        filepath = filedialog.asksaveasfilename(
            title="Save KAUTILYA JSON Backup",
            defaultextension=".json",
            initialfile=f"kautilya_backup_{get_today_str()}.json",
            filetypes=[("JSON Files", "*.json")],
        )
        if not filepath:
            return

        counts = backup_database_to_json(filepath)
        total_rows = sum(counts.values())
        self._append_log(
            f"JSON backup created ({total_rows} total rows across 8 tables) -> {filepath}"
        )
        messagebox.showinfo(
            "Backup Created",
            f"Full backup saved successfully!\nTotal records backed up: {total_rows}",
        )

    def handle_json_restore(self):
        filepath = filedialog.askopenfilename(
            title="Select KAUTILYA JSON Backup",
            filetypes=[("JSON Files", "*.json")],
        )
        if not filepath:
            return

        if not messagebox.askyesno(
            "Confirm Restore",
            "Restoring will replace all current database records with the backup file.\nContinue?",
        ):
            return

        try:
            counts = restore_database_from_json(filepath)
            total_rows = sum(counts.values())
            self._append_log(
                f"Database restored ({total_rows} total rows) from {filepath}"
            )
            messagebox.showinfo(
                "Restore Complete",
                f"Database restored successfully ({total_rows} records).",
            )
        except Exception as exc:
            messagebox.showerror("Restore Failed", str(exc))