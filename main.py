import tkinter as tk
from database.create_tables import create_tables
from gui.styles import apply_styles
from gui.navigation import MainApplication


def main():
    create_tables()

    root = tk.Tk()
    root.title("KAUTILYA – Unified AutoPay & Subscription Intelligence Manager")
    root.geometry("1180x640")
    root.minsize(980, 560)

    apply_styles(root)
    MainApplication(root)

    root.mainloop()


if __name__ == "__main__":
    main()