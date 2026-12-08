"""Monthly Budgets & Spending Alerts view for ExpenseFlow."""

import math
from datetime import datetime
import customtkinter as ctk
from tkinter import messagebox

from database.finance_service import (
    get_categories,
    get_budgets_with_spending,
    upsert_budget,
    delete_budget_by_id,
    format_currency,
)
from views.theme import get_theme, font


class BudgetsFrame(ctk.CTkFrame):
    """Workspace for configuring monthly category budgets and tracking spending limits."""

    def __init__(self, master, user):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.user = user
        self.categories = {}
        self.editing_budget_id = None

        self._build_ui()
        self.load_categories()
        self.load_budgets()

    def _build_ui(self):
        theme = get_theme()

        # Header
        header = ctk.CTkFrame(
            self,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        header.pack(fill="x", padx=24, pady=(20, 12))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", padx=22, pady=16)

        ctk.CTkLabel(
            title_col,
            text="Budgets & Alerts",
            font=font(24, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        self.subtitle_label = ctk.CTkLabel(
            title_col,
            text=f"Set monthly spending limits and monitor category alerts ({datetime.now().strftime('%B %Y')})",
            font=font(12),
            text_color=theme["muted"],
        )
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        ctk.CTkButton(
            header,
            text="↻  Refresh",
            width=106,
            height=36,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(12, "bold"),
            command=self._refresh_all,
        ).pack(side="right", padx=18)

        # KPI Summary Strip
        kpi_strip = ctk.CTkFrame(self, fg_color="transparent")
        kpi_strip.pack(fill="x", padx=24, pady=(0, 12))
        for col in range(4):
            kpi_strip.grid_columnconfigure(col, weight=1, uniform="bdg_kpi")

        self.kpi_total_budget = self._create_kpi_card(
            kpi_strip, 0, "TOTAL MONTHLY BUDGET", theme["primary"], (0, 6)
        )
        self.kpi_total_spent = self._create_kpi_card(
            kpi_strip, 1, "SPENT IN BUDGETS", theme["danger"], (6, 6)
        )
        self.kpi_remaining = self._create_kpi_card(
            kpi_strip, 2, "REMAINING ALLOWANCE", theme["success"], (6, 6)
        )
        self.kpi_alerts = self._create_kpi_card(
            kpi_strip, 3, "ACTIVE ALERTS (>=80%)", theme["warning"], (6, 0)
        )

        # Two-Column Workspace
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        workspace.grid_columnconfigure(0, weight=0, minsize=330)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_rowconfigure(0, weight=1)

        # Left Form Card
        self.form_card = ctk.CTkFrame(
            workspace,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
            width=330,
        )
        self.form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.form_card.grid_propagate(False)

        form_inner = ctk.CTkFrame(self.form_card, fg_color="transparent")
        form_inner.pack(fill="both", expand=True, padx=20, pady=20)

        self.form_title = ctk.CTkLabel(
            form_inner,
            text="Set Category Budget",
            font=font(18, "bold"),
            text_color=theme["heading"],
        )
        self.form_title.pack(anchor="w")

        self.form_subtitle = ctk.CTkLabel(
            form_inner,
            text="Define a monthly spending cap for a category",
            font=font(12),
            text_color=theme["muted"],
        )
        self.form_subtitle.pack(anchor="w", pady=(2, 18))

        ctk.CTkLabel(
            form_inner,
            text="Category *",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 6))

        self.category_menu = ctk.CTkOptionMenu(
            form_inner,
            values=["Food"],
            height=40,
            corner_radius=10,
            fg_color=theme["input_bg"],
            button_color=theme["primary"],
            button_hover_color=theme["primary_hover"],
            text_color=theme["text"],
            font=font(13),
            dropdown_font=font(12),
        )
        self.category_menu.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(
            form_inner,
            text="Monthly Limit (₹) *",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 6))

        self.limit_entry = ctk.CTkEntry(
            form_inner,
            placeholder_text="e.g. 5000.00",
            height=42,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        self.limit_entry.pack(fill="x")
        self.limit_entry.bind("<Return>", lambda _e: self.save_budget())

        self.status_label = ctk.CTkLabel(
            form_inner,
            text="",
            font=font(12),
            text_color=theme["danger"],
            wraplength=285,
            justify="left",
        )
        self.status_label.pack(anchor="w", pady=(12, 8))

        self.save_btn = ctk.CTkButton(
            form_inner,
            text="Save Budget",
            height=44,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(14, "bold"),
            command=self.save_budget,
        )
        self.save_btn.pack(fill="x", pady=(4, 8))

        self.cancel_btn = ctk.CTkButton(
            form_inner,
            text="Cancel Edit",
            height=38,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(13, "bold"),
            command=self.cancel_edit,
        )

        # Alert Legend Box
        legend_box = ctk.CTkFrame(
            form_inner,
            fg_color=theme["surface_alt"],
            corner_radius=12,
        )
        legend_box.pack(fill="x", side="bottom", pady=(14, 0))

        ctk.CTkLabel(
            legend_box,
            text="Alert Thresholds",
            font=font(12, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            legend_box,
            text=(
                "• Under 80%: On track (Green)\n"
                "• 80% – 99%: Approaching limit (Amber)\n"
                "• 100%+: Budget exceeded (Red)"
            ),
            font=font(11),
            text_color=theme["muted"],
            justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 12))

        # Right Column: Budget Progress Cards
        list_card = ctk.CTkFrame(
            workspace,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        list_card.grid(row=0, column=1, sticky="nsew")

        list_head = ctk.CTkFrame(list_card, fg_color="transparent")
        list_head.pack(fill="x", padx=20, pady=(18, 10))

        self.list_heading_label = ctk.CTkLabel(
            list_head,
            text="Monthly Budget Tracker",
            font=font(16, "bold"),
            text_color=theme["heading"],
        )
        self.list_heading_label.pack(side="left")

        self.list_scroll = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.list_scroll.pack(fill="both", expand=True, padx=14, pady=(0, 16))

    def _create_kpi_card(self, parent, col, title, color, padx):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=14,
            border_width=1,
            border_color=theme["border"],
            height=100,
        )
        card.grid(row=0, column=col, sticky="ew", padx=padx)
        card.pack_propagate(False)

        ctk.CTkFrame(card, fg_color=color, height=4, corner_radius=4).pack(
            fill="x", padx=16, pady=(10, 6)
        )
        ctk.CTkLabel(
            card,
            text=title,
            font=font(10, "bold"),
            text_color=theme["muted"],
            anchor="w",
        ).pack(fill="x", padx=16)

        val = ctk.CTkLabel(
            card,
            text="₹0.00",
            font=font(20, "bold"),
            text_color=color,
            anchor="w",
        )
        val.pack(fill="x", padx=16, pady=(4, 8))
        return val

    def _set_status(self, message, is_error=True):
        theme = get_theme()
        self.status_label.configure(
            text=message,
            text_color=theme["danger"] if is_error else theme["success"],
        )

    def _refresh_all(self):
        self.load_categories()
        self.load_budgets()

    def load_categories(self):
        ok, rows = get_categories()
        if not ok:
            return
        self.categories = {r["name"]: r["id"] for r in rows}
        names = list(self.categories.keys())
        if names:
            current = self.category_menu.get()
            self.category_menu.configure(values=names)
            self.category_menu.set(current if current in self.categories else names[0])
        else:
            self.category_menu.configure(values=["No Categories"])
            self.category_menu.set("No Categories")

    def load_budgets(self):
        theme = get_theme()
        for widget in self.list_scroll.winfo_children():
            widget.destroy()

        ok, payload = get_budgets_with_spending(self.user["id"])
        if not ok:
            self.list_heading_label.configure(text="Budgets Unavailable")
            ctk.CTkLabel(
                self.list_scroll,
                text=payload,
                text_color=theme["danger"],
                font=font(13),
            ).pack(pady=24)
            return

        summary = payload["summary"]
        items = payload["items"]

        self.kpi_total_budget.configure(text=format_currency(summary["total_budget"]))
        self.kpi_total_spent.configure(text=format_currency(summary["total_spent"]))
        rem = summary["total_remaining"]
        self.kpi_remaining.configure(
            text=format_currency(rem),
            text_color=theme["success"] if rem >= 0 else theme["danger"],
        )
        alerts_total = summary["warning_count"] + summary["exceeded_count"]
        self.kpi_alerts.configure(
            text=f"{alerts_total} alert{'s' if alerts_total != 1 else ''}",
            text_color=theme["danger"] if summary["exceeded_count"] > 0 else (
                theme["warning"] if alerts_total > 0 else theme["success"]
            ),
        )

        self.list_heading_label.configure(
            text=f"{summary['month_label']} Budgets ({summary['budget_count']})"
        )

        if not items:
            empty = ctk.CTkFrame(
                self.list_scroll,
                fg_color=theme["surface_alt"],
                corner_radius=12,
            )
            empty.pack(fill="x", pady=14, padx=4)
            ctk.CTkLabel(
                empty,
                text="No monthly budgets configured yet",
                font=font(14, "bold"),
                text_color=theme["heading"],
            ).pack(pady=(20, 4))
            ctk.CTkLabel(
                empty,
                text="Select a category on the left and enter a monthly limit to track your spending.",
                font=font(12),
                text_color=theme["muted"],
            ).pack(pady=(0, 20))
            return

        for item in items:
            self._render_budget_card(item)

    def _render_budget_card(self, item):
        theme = get_theme()
        status = item["status"]
        if status == "exceeded":
            accent = theme["danger"]
            badge_bg = theme["danger_soft"]
            badge_text = "Exceeded"
        elif status == "warning":
            accent = theme["warning"]
            badge_bg = theme["warning_soft"]
            badge_text = "Near Limit"
        else:
            accent = theme["success"]
            badge_bg = theme["success_soft"]
            badge_text = "On Track"

        card = ctk.CTkFrame(
            self.list_scroll,
            fg_color=theme["surface_alt"],
            corner_radius=12,
            border_width=1,
            border_color=accent if status != "healthy" else theme["border"],
        )
        card.pack(fill="x", pady=5, padx=2)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=14, pady=(12, 6))

        left_meta = ctk.CTkFrame(top_row, fg_color="transparent")
        left_meta.pack(side="left")

        ctk.CTkLabel(
            left_meta,
            text=item["category"],
            font=font(15, "bold"),
            text_color=theme["heading"],
        ).pack(side="left", padx=(0, 10))

        ctk.CTkLabel(
            left_meta,
            text=f"{badge_text} ({item['usage_pct']:.0f}%)",
            font=font(11, "bold"),
            text_color=accent,
            fg_color=badge_bg,
            corner_radius=6,
            padx=8,
            pady=2,
        ).pack(side="left")

        actions = ctk.CTkFrame(top_row, fg_color="transparent")
        actions.pack(side="right")

        ctk.CTkButton(
            actions,
            text="Edit",
            width=52,
            height=28,
            corner_radius=7,
            fg_color=theme["primary_soft"],
            hover_color=theme["border"],
            text_color=theme["primary"],
            font=font(11, "bold"),
            command=lambda b=item: self.start_edit(b),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            actions,
            text="Del",
            width=46,
            height=28,
            corner_radius=7,
            fg_color=theme["danger"],
            hover_color=theme["danger_hover"],
            text_color="#FFFFFF",
            font=font(11, "bold"),
            command=lambda b=item: self.delete_budget(b),
        ).pack(side="left")

        bar = ctk.CTkProgressBar(
            card,
            height=9,
            corner_radius=5,
            fg_color=theme["border"],
            progress_color=accent,
        )
        bar.set(max(0.0, min(1.0, item["usage_pct"] / 100.0)))
        bar.pack(fill="x", padx=14, pady=(2, 8))

        bottom_row = ctk.CTkFrame(card, fg_color="transparent")
        bottom_row.pack(fill="x", padx=14, pady=(0, 12))

        ctk.CTkLabel(
            bottom_row,
            text=f"Spent: {format_currency(item['spent'])}  /  Limit: {format_currency(item['monthly_limit'])}",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(side="left")

        rem = item["remaining"]
        rem_text = (
            f"Remaining: {format_currency(rem)}"
            if rem >= 0
            else f"Over by {format_currency(abs(rem))}"
        )
        ctk.CTkLabel(
            bottom_row,
            text=rem_text,
            font=font(12, "bold"),
            text_color=accent,
        ).pack(side="right")

    def save_budget(self):
        cat_name = self.category_menu.get()
        limit_text = self.limit_entry.get().strip()

        if cat_name not in self.categories:
            self._set_status("Please select a valid category.", is_error=True)
            return

        try:
            amount = float(limit_text)
            if not math.isfinite(amount) or amount <= 0 or amount > 9999999999.99:
                raise ValueError
        except ValueError:
            self._set_status(
                "Enter a valid positive limit (0.01 to 9,999,999,999.99).",
                is_error=True,
            )
            return

        ok, message = upsert_budget(self.user["id"], self.categories[cat_name], amount)
        if ok:
            self.cancel_edit(clear_status=False)
            self._set_status(message, is_error=False)
            self.load_budgets()
        else:
            self._set_status(message, is_error=True)

    def start_edit(self, budget):
        theme = get_theme()
        self.editing_budget_id = budget["id"]
        self.form_card.configure(border_color=theme["primary"], border_width=2)
        self.form_title.configure(text=f"Edit {budget['category']} Budget")
        self.form_subtitle.configure(text="Update the monthly spending limit")
        self.save_btn.configure(text="Update Budget")

        if budget["category"] in self.categories:
            self.category_menu.set(budget["category"])
        self.limit_entry.delete(0, "end")
        self.limit_entry.insert(0, f"{budget['monthly_limit']:.2f}")
        self._set_status("", is_error=False)
        self.cancel_btn.pack(fill="x", pady=(0, 8))

    def cancel_edit(self, clear_status=True):
        theme = get_theme()
        self.editing_budget_id = None
        self.form_card.configure(border_color=theme["border"], border_width=1)
        self.form_title.configure(text="Set Category Budget")
        self.form_subtitle.configure(text="Define a monthly spending cap for a category")
        self.save_btn.configure(text="Save Budget")
        self.cancel_btn.pack_forget()
        self.limit_entry.delete(0, "end")
        if clear_status:
            self._set_status("", is_error=False)

    def delete_budget(self, budget):
        confirm = messagebox.askyesno(
            "Remove Budget",
            f"Remove monthly budget for '{budget['category']}'?",
        )
        if not confirm:
            return

        ok, message = delete_budget_by_id(self.user["id"], budget["id"])
        if ok:
            if self.editing_budget_id == budget["id"]:
                self.cancel_edit(clear_status=False)
            self._set_status(message, is_error=False)
            self.load_budgets()
        else:
            messagebox.showerror("Delete Error", message)
