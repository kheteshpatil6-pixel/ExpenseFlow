"""Modern Transaction Management view for ExpenseFlow."""

import math
from datetime import datetime, date
import customtkinter as ctk
from tkinter import messagebox

from database.finance_service import (
    get_categories,
    get_transactions,
    create_transaction,
    update_transaction,
    delete_transaction_by_id,
    format_currency,
)
from views.theme import get_theme, font


SORT_LABEL_TO_KEY = {
    "Date (Newest)": "date_desc",
    "Date (Oldest)": "date_asc",
    "Amount (High → Low)": "amount_desc",
    "Amount (Low → High)": "amount_asc",
}


class TransactionsFrame(ctk.CTkFrame):
    """Full-featured Transaction Management page (Add, Edit, Delete, Search, Filter, Sort)."""

    def __init__(self, master, user, on_back=None):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.user = user
        self.on_back = on_back
        self.categories = {}
        self.editing_tx_id = None
        self._search_after_id = None

        self.create_widgets()
        self.load_categories()
        self.load_transactions()

    # =================================
    # MAIN UI
    # =================================

    def create_widgets(self):
        theme = get_theme()

        # Header
        header = ctk.CTkFrame(
            self,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        header.pack(fill="x", padx=24, pady=(20, 14))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", padx=22, pady=16)

        ctk.CTkLabel(
            title_col,
            text="Transactions",
            font=font(24, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        self.header_subtitle = ctk.CTkLabel(
            title_col,
            text="Add, edit, search, and filter your income and expenses",
            font=font(12),
            text_color=theme["muted"],
        )
        self.header_subtitle.pack(anchor="w", pady=(2, 0))

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.pack(side="right", padx=18)

        ctk.CTkButton(
            header_actions,
            text="↻  Refresh",
            width=106,
            height=36,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(12, "bold"),
            command=self._refresh_all,
        ).pack(side="right", padx=(8, 0))

        if self.on_back is not None:
            ctk.CTkButton(
                header_actions,
                text="←  Dashboard",
                width=120,
                height=36,
                corner_radius=10,
                fg_color=theme["primary"],
                hover_color=theme["primary_hover"],
                text_color="#FFFFFF",
                font=font(12, "bold"),
                command=self.on_back,
            ).pack(side="right")

        # Main 2-Column Workspace
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        workspace.grid_columnconfigure(0, weight=0, minsize=330)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_rowconfigure(0, weight=1)

        self._build_form_panel(workspace)
        self._build_history_panel(workspace)

    def _build_form_panel(self, parent):
        theme = get_theme()

        self.form = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
            width=330,
        )
        self.form.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.form.grid_propagate(False)

        form_scroll = ctk.CTkScrollableFrame(self.form, fg_color="transparent")
        form_scroll.pack(fill="both", expand=True, padx=6, pady=6)
        self.form_inner = form_scroll

        self.form_title_label = ctk.CTkLabel(
            self.form_inner,
            text="Add New Transaction",
            font=font(18, "bold"),
            text_color=theme["heading"],
        )
        self.form_title_label.pack(anchor="w", padx=14, pady=(12, 2))

        self.form_subtitle_label = ctk.CTkLabel(
            self.form_inner,
            text="Record a new income or expense entry",
            font=font(12),
            text_color=theme["muted"],
        )
        self.form_subtitle_label.pack(anchor="w", padx=14, pady=(0, 14))

        # Transaction Type (Segmented Control)
        self.create_label("Transaction Type *")
        self.type_menu = ctk.CTkSegmentedButton(
            self.form_inner,
            values=["Expense", "Income"],
            height=38,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            selected_color=theme["primary"],
            selected_hover_color=theme["primary_hover"],
            unselected_color="#64748B",
            unselected_hover_color="#475569",
            text_color="#FFFFFF",
            font=font(13, "bold"),
        )
        self.type_menu.set("Expense")
        self.type_menu.pack(fill="x", padx=14)

        # Amount
        self.create_label("Amount (₹) *")
        self.amount_entry = self.create_entry("0.00")

        # Category
        self.create_label("Category *")
        self.category_menu = ctk.CTkOptionMenu(
            self.form_inner,
            values=["Other"],
            height=40,
            corner_radius=10,
            fg_color=theme["input_bg"],
            button_color=theme["primary"],
            button_hover_color=theme["primary_hover"],
            text_color=theme["text"],
            font=font(13),
            dropdown_font=font(12),
        )
        self.category_menu.pack(fill="x", padx=14)

        # Date + Today helper
        date_label_row = ctk.CTkFrame(self.form_inner, fg_color="transparent")
        date_label_row.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(
            date_label_row,
            text="Transaction Date (YYYY-MM-DD) *",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(side="left")

        ctk.CTkButton(
            date_label_row,
            text="Today",
            width=54,
            height=24,
            corner_radius=6,
            fg_color=theme["primary_soft"],
            hover_color=theme["border"],
            text_color=theme["primary"],
            font=font(11, "bold"),
            command=self._fill_today_date,
        ).pack(side="right")

        self.date_entry = self.create_entry("YYYY-MM-DD")
        self._fill_today_date()

        # Description
        self.create_label("Description")
        self.description_entry = self.create_entry("Optional note (e.g. Groceries, Rent)")

        for entry in (self.amount_entry, self.date_entry, self.description_entry):
            entry.bind("<Return>", lambda _e: self.save_transaction())

        # Inline feedback message
        self.form_status_label = ctk.CTkLabel(
            self.form_inner,
            text="",
            font=font(12),
            text_color=theme["danger"],
            wraplength=280,
            justify="left",
        )
        self.form_status_label.pack(anchor="w", padx=14, pady=(12, 4))

        # Action Buttons
        self.save_btn = ctk.CTkButton(
            self.form_inner,
            text="Save Transaction",
            height=44,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(14, "bold"),
            command=self.save_transaction,
        )
        self.save_btn.pack(fill="x", padx=14, pady=(8, 6))

        self.cancel_edit_btn = ctk.CTkButton(
            self.form_inner,
            text="Cancel Edit",
            height=38,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(13, "bold"),
            command=self.cancel_edit,
        )

    def _build_history_panel(self, parent):
        theme = get_theme()

        self.history = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        self.history.grid(row=0, column=1, sticky="nsew")

        # Filter Toolbar
        toolbar = ctk.CTkFrame(
            self.history,
            fg_color=theme["surface_alt"],
            corner_radius=12,
        )
        toolbar.pack(fill="x", padx=18, pady=(18, 10))

        # Row 1: Search, Type, Category, Sort
        row1 = ctk.CTkFrame(toolbar, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=(12, 6))
        row1.grid_columnconfigure(0, weight=3)
        row1.grid_columnconfigure(1, weight=1)
        row1.grid_columnconfigure(2, weight=2)
        row1.grid_columnconfigure(3, weight=2)

        self.search_entry = ctk.CTkEntry(
            row1,
            placeholder_text="Search description or category...",
            height=36,
            corner_radius=8,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["card_bg"],
            text_color=theme["text"],
            font=font(12),
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", self._on_search_changed)

        self.filter_type_menu = ctk.CTkOptionMenu(
            row1,
            values=["All", "Income", "Expense"],
            height=36,
            corner_radius=8,
            fg_color=theme["card_bg"],
            button_color=theme["primary"],
            button_hover_color=theme["primary_hover"],
            text_color=theme["text"],
            font=font(12),
            command=lambda _v: self.load_transactions(),
        )
        self.filter_type_menu.set("All")
        self.filter_type_menu.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        self.filter_category_menu = ctk.CTkOptionMenu(
            row1,
            values=["All Categories"],
            height=36,
            corner_radius=8,
            fg_color=theme["card_bg"],
            button_color=theme["primary"],
            button_hover_color=theme["primary_hover"],
            text_color=theme["text"],
            font=font(12),
            command=lambda _v: self.load_transactions(),
        )
        self.filter_category_menu.set("All Categories")
        self.filter_category_menu.grid(row=0, column=2, sticky="ew", padx=(0, 8))

        self.sort_menu = ctk.CTkOptionMenu(
            row1,
            values=list(SORT_LABEL_TO_KEY.keys()),
            height=36,
            corner_radius=8,
            fg_color=theme["card_bg"],
            button_color=theme["primary"],
            button_hover_color=theme["primary_hover"],
            text_color=theme["text"],
            font=font(12),
            command=lambda _v: self.load_transactions(),
        )
        self.sort_menu.set("Date (Newest)")
        self.sort_menu.grid(row=0, column=3, sticky="ew")

        # Row 2: Date Range Filters & Quick Presets
        row2 = ctk.CTkFrame(toolbar, fg_color="transparent")
        row2.pack(fill="x", padx=12, pady=(4, 12))

        ctk.CTkLabel(
            row2,
            text="From:",
            font=font(12, "bold"),
            text_color=theme["muted"],
        ).pack(side="left", padx=(0, 6))

        self.date_from_entry = ctk.CTkEntry(
            row2,
            placeholder_text="YYYY-MM-DD",
            width=115,
            height=32,
            corner_radius=8,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["card_bg"],
            text_color=theme["text"],
            font=font(12),
        )
        self.date_from_entry.pack(side="left", padx=(0, 12))
        self.date_from_entry.bind("<Return>", lambda _e: self.load_transactions())

        ctk.CTkLabel(
            row2,
            text="To:",
            font=font(12, "bold"),
            text_color=theme["muted"],
        ).pack(side="left", padx=(0, 6))

        self.date_to_entry = ctk.CTkEntry(
            row2,
            placeholder_text="YYYY-MM-DD",
            width=115,
            height=32,
            corner_radius=8,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["card_bg"],
            text_color=theme["text"],
            font=font(12),
        )
        self.date_to_entry.pack(side="left", padx=(0, 10))
        self.date_to_entry.bind("<Return>", lambda _e: self.load_transactions())

        ctk.CTkButton(
            row2,
            text="Apply Dates",
            width=96,
            height=32,
            corner_radius=8,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(11, "bold"),
            command=self.load_transactions,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            row2,
            text="This Month",
            width=88,
            height=32,
            corner_radius=8,
            fg_color=theme["card_bg"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(11, "bold"),
            command=self._filter_this_month,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            row2,
            text="Reset",
            width=70,
            height=32,
            corner_radius=8,
            fg_color=theme["card_bg"],
            hover_color=theme["border"],
            text_color=theme["muted"],
            font=font(11, "bold"),
            command=self.reset_filters,
        ).pack(side="right")

        # Filtered Summary Strip
        summary_strip = ctk.CTkFrame(self.history, fg_color="transparent")
        summary_strip.pack(fill="x", padx=20, pady=(2, 8))

        self.count_label = ctk.CTkLabel(
            summary_strip,
            text="0 transactions",
            font=font(13, "bold"),
            text_color=theme["heading"],
        )
        self.count_label.pack(side="left")

        self.filtered_totals_label = ctk.CTkLabel(
            summary_strip,
            text="",
            font=font(12, "bold"),
            text_color=theme["muted"],
        )
        self.filtered_totals_label.pack(side="right")

        # Table Column Header
        table_header = ctk.CTkFrame(
            self.history,
            fg_color=theme["surface_alt"],
            corner_radius=8,
        )
        table_header.pack(fill="x", padx=18, pady=(0, 6))
        col_weights = [2, 2, 3, 2, 2, 2]
        for idx, weight in enumerate(col_weights):
            table_header.grid_columnconfigure(idx, weight=weight, uniform="hist_col")

        for idx, title in enumerate(["Date", "Category", "Description", "Type", "Amount", "Actions"]):
            anchor = "e" if idx == 4 else ("center" if idx == 5 else "w")
            ctk.CTkLabel(
                table_header,
                text=title.upper(),
                font=font(11, "bold"),
                text_color=theme["muted"],
                anchor=anchor,
            ).grid(row=0, column=idx, padx=10, pady=8, sticky="ew")

        # Scrollable Transaction Rows
        self.history_list = ctk.CTkScrollableFrame(
            self.history,
            fg_color="transparent",
        )
        self.history_list.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    # =================================
    # FORM HELPERS
    # =================================

    def create_label(self, title):
        theme = get_theme()
        ctk.CTkLabel(
            self.form_inner,
            text=title,
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", padx=14, pady=(12, 4))

    def create_entry(self, placeholder):
        theme = get_theme()
        entry = ctk.CTkEntry(
            self.form_inner,
            placeholder_text=placeholder,
            height=40,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        entry.pack(fill="x", padx=14)
        return entry

    def _fill_today_date(self):
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

    def _set_form_status(self, message, is_error=True):
        theme = get_theme()
        self.form_status_label.configure(
            text=message,
            text_color=theme["danger"] if is_error else theme["success"],
        )

    def _refresh_all(self):
        self.load_categories()
        self.load_transactions()

    # =================================
    # LOAD CATEGORIES
    # =================================

    def load_categories(self):
        ok, result = get_categories()
        if not ok:
            messagebox.showerror("Database Error", result)
            return

        self.categories = {row["name"]: row["id"] for row in result}
        names = list(self.categories.keys())

        if names:
            current_form_cat = self.category_menu.get()
            self.category_menu.configure(values=names)
            self.category_menu.set(current_form_cat if current_form_cat in self.categories else names[0])

            current_filter_cat = self.filter_category_menu.get()
            filter_vals = ["All Categories"] + names
            self.filter_category_menu.configure(values=filter_vals)
            self.filter_category_menu.set(
                current_filter_cat if current_filter_cat in filter_vals else "All Categories"
            )
        else:
            self.category_menu.configure(values=["No Categories"])
            self.category_menu.set("No Categories")
            self.filter_category_menu.configure(values=["All Categories"])
            self.filter_category_menu.set("All Categories")

    # =================================
    # ADD / EDIT TRANSACTION
    # =================================

    def _validate_form_inputs(self):
        transaction_type = self.type_menu.get()
        amount_text = self.amount_entry.get().strip()
        category = self.category_menu.get()
        date_text = self.date_entry.get().strip()
        description = self.description_entry.get().strip()

        if not amount_text or not date_text or not category:
            self._set_form_status("Amount, category, and date are required.", is_error=True)
            return None

        try:
            amount = float(amount_text)
            if not math.isfinite(amount) or amount <= 0 or amount > 9999999999.99:
                raise ValueError
        except ValueError:
            self._set_form_status(
                "Enter a valid positive amount (0.01 to 9,999,999,999.99).",
                is_error=True,
            )
            return None

        try:
            datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            self._set_form_status("Invalid date. Use YYYY-MM-DD format.", is_error=True)
            return None

        if category not in self.categories:
            self._set_form_status("Please select a valid category.", is_error=True)
            return None

        return {
            "transaction_type": transaction_type,
            "amount": round(amount, 2),
            "category_id": self.categories[category],
            "transaction_date": date_text,
            "description": description,
        }

    def save_transaction(self):
        validated = self._validate_form_inputs()
        if not validated:
            return

        if self.editing_tx_id is None:
            ok, result = create_transaction(
                self.user["id"],
                validated["category_id"],
                validated["transaction_type"],
                validated["amount"],
                validated["description"],
                validated["transaction_date"],
            )
            if ok:
                self._set_form_status("Transaction added successfully!", is_error=False)
                self.amount_entry.delete(0, "end")
                self.description_entry.delete(0, "end")
                self.load_transactions()
            else:
                self._set_form_status(result, is_error=True)
        else:
            ok, result = update_transaction(
                self.user["id"],
                self.editing_tx_id,
                validated["category_id"],
                validated["transaction_type"],
                validated["amount"],
                validated["description"],
                validated["transaction_date"],
            )
            if ok:
                self.cancel_edit(clear_status=False)
                self._set_form_status("Transaction updated successfully!", is_error=False)
                self.load_transactions()
            else:
                self._set_form_status(result, is_error=True)

    # Preserve add_transaction alias for backward compatibility
    def add_transaction(self):
        self.editing_tx_id = None
        self.save_transaction()

    def start_edit(self, transaction):
        theme = get_theme()
        self.editing_tx_id = transaction["id"]
        self.form.configure(border_color=theme["primary"], border_width=2)
        self.form_title_label.configure(text=f"Edit Transaction #{transaction['id']}")
        self.form_subtitle_label.configure(text="Modify details below and save changes")
        self.save_btn.configure(text="Update Transaction")

        self.type_menu.set(transaction["transaction_type"])

        self.amount_entry.delete(0, "end")
        self.amount_entry.insert(0, f"{float(transaction['amount']):.2f}")

        if transaction["category"] in self.categories:
            self.category_menu.set(transaction["category"])

        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, str(transaction["transaction_date"]))

        self.description_entry.delete(0, "end")
        if transaction["description"]:
            self.description_entry.insert(0, transaction["description"])

        self._set_form_status("", is_error=False)
        self.cancel_edit_btn.pack(fill="x", padx=14, pady=(0, 12))

    def cancel_edit(self, clear_status=True):
        theme = get_theme()
        self.editing_tx_id = None
        self.form.configure(border_color=theme["border"], border_width=1)
        self.form_title_label.configure(text="Add New Transaction")
        self.form_subtitle_label.configure(text="Record a new income or expense entry")
        self.save_btn.configure(text="Save Transaction")
        self.cancel_edit_btn.pack_forget()

        self.type_menu.set("Expense")
        self.amount_entry.delete(0, "end")
        self.description_entry.delete(0, "end")
        self._fill_today_date()
        if clear_status:
            self._set_form_status("", is_error=False)

    # =================================
    # FILTERS & LOAD HISTORY
    # =================================

    def _on_search_changed(self, _event=None):
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
        self._search_after_id = self.after(220, self.load_transactions)

    def _filter_this_month(self):
        today = date.today()
        first_day = today.replace(day=1).strftime("%Y-%m-%d")
        today_str = today.strftime("%Y-%m-%d")
        self.date_from_entry.delete(0, "end")
        self.date_from_entry.insert(0, first_day)
        self.date_to_entry.delete(0, "end")
        self.date_to_entry.insert(0, today_str)
        self.load_transactions()

    def reset_filters(self):
        self.search_entry.delete(0, "end")
        self.filter_type_menu.set("All")
        self.filter_category_menu.set("All Categories")
        self.sort_menu.set("Date (Newest)")
        self.date_from_entry.delete(0, "end")
        self.date_to_entry.delete(0, "end")
        self.load_transactions()

    def _parse_filter_dates(self):
        date_from = self.date_from_entry.get().strip() or None
        date_to = self.date_to_entry.get().strip() or None

        for label, val in (("From Date", date_from), ("To Date", date_to)):
            if val is not None:
                try:
                    datetime.strptime(val, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror(
                        "Invalid Filter Date",
                        f"{label} must be in YYYY-MM-DD format.",
                    )
                    return False, None, None

        if date_from and date_to and date_from > date_to:
            messagebox.showerror(
                "Invalid Date Range",
                "'From' date cannot be later than 'To' date.",
            )
            return False, None, None

        return True, date_from, date_to

    def load_transactions(self):
        theme = get_theme()
        for widget in self.history_list.winfo_children():
            widget.destroy()

        valid_dates, date_from, date_to = self._parse_filter_dates()
        if not valid_dates:
            return

        selected_cat = self.filter_category_menu.get()
        category_id = self.categories.get(selected_cat) if selected_cat != "All Categories" else None
        sort_key = SORT_LABEL_TO_KEY.get(self.sort_menu.get(), "date_desc")

        ok, transactions = get_transactions(
            user_id=self.user["id"],
            search=self.search_entry.get(),
            tx_type=self.filter_type_menu.get(),
            category_id=category_id,
            date_from=date_from,
            date_to=date_to,
            sort_by=sort_key,
        )

        if not ok:
            self.count_label.configure(text="Error loading transactions")
            self.filtered_totals_label.configure(text="")
            ctk.CTkLabel(
                self.history_list,
                text=transactions,
                text_color=theme["danger"],
                font=font(13),
            ).pack(pady=24)
            return

        count = len(transactions)
        income_sum = sum(float(t["amount"]) for t in transactions if t["transaction_type"] == "Income")
        expense_sum = sum(float(t["amount"]) for t in transactions if t["transaction_type"] == "Expense")
        net_sum = income_sum - expense_sum

        self.count_label.configure(
            text=f"{count} transaction{'s' if count != 1 else ''}"
        )
        self.filtered_totals_label.configure(
            text=(
                f"Income: {format_currency(income_sum)}   |   "
                f"Expenses: {format_currency(expense_sum)}   |   "
                f"Net: {format_currency(net_sum)}"
            )
        )

        if not transactions:
            empty = ctk.CTkFrame(
                self.history_list,
                fg_color=theme["surface_alt"],
                corner_radius=12,
            )
            empty.pack(fill="x", pady=16, padx=4)

            ctk.CTkLabel(
                empty,
                text="No matching transactions found",
                font=font(14, "bold"),
                text_color=theme["heading"],
            ).pack(pady=(20, 4))

            ctk.CTkLabel(
                empty,
                text="Add a new transaction on the left or adjust your search/filter criteria.",
                font=font(12),
                text_color=theme["muted"],
            ).pack(pady=(0, 20))
            return

        for tx in transactions:
            self.create_transaction_row(tx)

    # =================================
    # TRANSACTION ROW
    # =================================

    def create_transaction_row(self, transaction):
        theme = get_theme()
        row = ctk.CTkFrame(
            self.history_list,
            fg_color=theme["surface_alt"],
            corner_radius=10,
        )
        row.pack(fill="x", pady=4, padx=2)

        col_weights = [2, 2, 3, 2, 2, 2]
        for idx, weight in enumerate(col_weights):
            row.grid_columnconfigure(idx, weight=weight, uniform="hist_col")

        is_income = transaction["transaction_type"] == "Income"
        amt_color = theme["success"] if is_income else theme["danger"]
        badge_bg = theme["success_soft"] if is_income else theme["danger_soft"]
        sign = "+" if is_income else "-"

        ctk.CTkLabel(
            row,
            text=str(transaction["transaction_date"]),
            font=font(12),
            text_color=theme["muted"],
            anchor="w",
        ).grid(row=0, column=0, padx=10, pady=10, sticky="ew")

        ctk.CTkLabel(
            row,
            text=transaction["category"],
            font=font(12, "bold"),
            text_color=theme["text"],
            anchor="w",
        ).grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        desc_text = transaction["description"] or "—"
        ctk.CTkLabel(
            row,
            text=desc_text,
            font=font(12),
            text_color=theme["text"],
            anchor="w",
        ).grid(row=0, column=2, padx=10, pady=10, sticky="ew")

        type_holder = ctk.CTkFrame(row, fg_color="transparent")
        type_holder.grid(row=0, column=3, padx=10, pady=8, sticky="w")
        ctk.CTkLabel(
            type_holder,
            text=transaction["transaction_type"],
            font=font(11, "bold"),
            text_color=amt_color,
            fg_color=badge_bg,
            corner_radius=6,
            padx=8,
            pady=2,
        ).pack(anchor="w")

        ctk.CTkLabel(
            row,
            text=f"{sign}{format_currency(transaction['amount'])}",
            font=font(12, "bold"),
            text_color=amt_color,
            anchor="e",
        ).grid(row=0, column=4, padx=10, pady=10, sticky="ew")

        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.grid(row=0, column=5, padx=8, pady=6)

        ctk.CTkButton(
            actions,
            text="Edit",
            width=48,
            height=28,
            corner_radius=7,
            fg_color=theme["primary_soft"],
            hover_color=theme["border"],
            text_color=theme["primary"],
            font=font(11, "bold"),
            command=lambda t=transaction: self.start_edit(t),
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            actions,
            text="Del",
            width=44,
            height=28,
            corner_radius=7,
            fg_color=theme["danger"],
            hover_color=theme["danger_hover"],
            text_color="#FFFFFF",
            font=font(11, "bold"),
            command=lambda tid=transaction["id"]: self.delete_transaction(tid),
        ).pack(side="left")

    # =================================
    # DELETE TRANSACTION
    # =================================

    def delete_transaction(self, transaction_id):
        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete this transaction?",
        )
        if not confirm:
            return

        ok, message = delete_transaction_by_id(self.user["id"], transaction_id)
        if ok:
            if self.editing_tx_id == transaction_id:
                self.cancel_edit(clear_status=False)
            self._set_form_status(message, is_error=False)
            self.load_transactions()
        else:
            messagebox.showerror("Delete Error", message)
