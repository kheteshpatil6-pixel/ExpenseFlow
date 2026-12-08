"""Modern Dashboard view for ExpenseFlow."""

import customtkinter as ctk
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from database.finance_service import get_dashboard_data, format_currency
from views.theme import get_theme, font


class DashboardFrame(ctk.CTkFrame):
    """Financial overview dashboard powered by live MySQL data."""

    def __init__(self, master, user, on_logout=None, on_transactions=None, on_budgets=None):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.user = user
        self.on_logout = on_logout
        self.on_transactions = on_transactions
        self.on_budgets = on_budgets

        self.create_widgets()
        self.load_dashboard_data()

    # =================================
    # MAIN UI
    # =================================

    def create_widgets(self):
        theme = get_theme()

        # Top Header Card
        header = ctk.CTkFrame(
            self,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        header.pack(fill="x", padx=24, pady=(20, 12))

        header_left = ctk.CTkFrame(header, fg_color="transparent")
        header_left.pack(side="left", padx=22, pady=16)

        ctk.CTkLabel(
            header_left,
            text=f"Welcome back, {self.user['full_name']}",
            font=font(23, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        today_str = datetime.now().strftime("%A, %d %B %Y")
        ctk.CTkLabel(
            header_left,
            text=f"Financial Overview  •  {today_str}",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 0))

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.pack(side="right", padx=18)

        ctk.CTkButton(
            header_actions,
            text="↻  Refresh",
            width=108,
            height=38,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(13, "bold"),
            command=self.load_dashboard_data,
        ).pack(side="right", padx=(8, 0))

        if self.on_transactions is not None:
            ctk.CTkButton(
                header_actions,
                text="+  Add Transaction",
                width=148,
                height=38,
                corner_radius=10,
                fg_color=theme["primary"],
                hover_color=theme["primary_hover"],
                text_color="#FFFFFF",
                font=font(13, "bold"),
                command=self.on_transactions,
            ).pack(side="right")

        # Scrollable Body
        self.body = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
        )
        self.body.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        # Status / Error Banner (hidden unless needed)
        self.error_banner = ctk.CTkFrame(
            self.body,
            fg_color=theme["danger_soft"],
            corner_radius=12,
            border_width=1,
            border_color=theme["danger"],
        )
        self.error_label = ctk.CTkLabel(
            self.error_banner,
            text="",
            font=font(13, "bold"),
            text_color=theme["danger"],
        )
        self.error_label.pack(side="left", padx=16, pady=10)

        # Budget Alert Banner (shown when any category >= 80% of monthly budget)
        self.budget_alert_banner = ctk.CTkFrame(
            self.body,
            fg_color=theme["warning_soft"],
            corner_radius=12,
            border_width=1,
            border_color=theme["warning"],
        )
        self.budget_alert_label = ctk.CTkLabel(
            self.budget_alert_banner,
            text="",
            font=font(12, "bold"),
            text_color=theme["warning"],
            justify="left",
        )
        self.budget_alert_label.pack(side="left", padx=16, pady=10)

        if self.on_budgets is not None:
            ctk.CTkButton(
                self.budget_alert_banner,
                text="View Budgets  →",
                width=120,
                height=28,
                corner_radius=8,
                fg_color=theme["warning"],
                hover_color=theme["primary_hover"],
                text_color="#FFFFFF",
                font=font(11, "bold"),
                command=self.on_budgets,
            ).pack(side="right", padx=14, pady=8)

        # 1. KPI Summary Cards (3 equal columns)
        self.cards_frame = ctk.CTkFrame(self.body, fg_color="transparent")
        self.cards_frame.pack(fill="x", padx=8, pady=(4, 12))
        for col in range(3):
            self.cards_frame.grid_columnconfigure(col, weight=1, uniform="kpi")

        self.income_value, self.income_sub = self.create_card(
            self.cards_frame,
            column=0,
            title="TOTAL INCOME",
            badge_text="All Time",
            color=theme["success"],
            badge_bg=theme["success_soft"],
        )
        self.expense_value, self.expense_sub = self.create_card(
            self.cards_frame,
            column=1,
            title="TOTAL EXPENSES",
            badge_text="All Time",
            color=theme["danger"],
            badge_bg=theme["danger_soft"],
        )
        self.balance_value, self.balance_sub = self.create_card(
            self.cards_frame,
            column=2,
            title="AVAILABLE BALANCE",
            badge_text="Net Worth",
            color=theme["primary"],
            badge_bg=theme["primary_soft"],
        )

        # 2. Monthly Financial Summary Strip
        self.monthly_summary_card = ctk.CTkFrame(
            self.body,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        self.monthly_summary_card.pack(fill="x", padx=8, pady=(0, 14))

        ms_header = ctk.CTkFrame(self.monthly_summary_card, fg_color="transparent")
        ms_header.pack(fill="x", padx=20, pady=(14, 8))

        self.monthly_summary_title = ctk.CTkLabel(
            ms_header,
            text=f"{datetime.now().strftime('%B %Y')} Financial Summary",
            font=font(16, "bold"),
            text_color=theme["heading"],
        )
        self.monthly_summary_title.pack(side="left")

        self.monthly_badge = ctk.CTkLabel(
            ms_header,
            text="0 transactions this month",
            font=font(11, "bold"),
            text_color=theme["primary"],
            fg_color=theme["primary_soft"],
            corner_radius=8,
            padx=10,
            pady=4,
        )
        self.monthly_badge.pack(side="right")

        ms_grid = ctk.CTkFrame(self.monthly_summary_card, fg_color="transparent")
        ms_grid.pack(fill="x", padx=16, pady=(0, 16))
        for col in range(4):
            ms_grid.grid_columnconfigure(col, weight=1, uniform="ms")

        self.m_income_lbl = self._create_mini_metric(ms_grid, 0, "Monthly Income", theme["success"])
        self.m_expense_lbl = self._create_mini_metric(ms_grid, 1, "Monthly Expenses", theme["danger"])
        self.m_net_lbl = self._create_mini_metric(ms_grid, 2, "Monthly Net Flow", theme["primary"])
        self.m_savings_lbl = self._create_mini_metric(ms_grid, 3, "Savings Rate", theme["text"])

        # 3. Charts Section (2 side-by-side cards)
        self.charts_row = ctk.CTkFrame(self.body, fg_color="transparent")
        self.charts_row.pack(fill="x", padx=8, pady=(0, 14))
        self.charts_row.grid_columnconfigure(0, weight=1, uniform="charts")
        self.charts_row.grid_columnconfigure(1, weight=1, uniform="charts")

        self.expense_chart_card, self.expense_chart_container = self._create_chart_card(
            self.charts_row,
            column=0,
            title="Monthly Expenses",
            subtitle="Spending trend across recent months",
            padx=(0, 7),
        )
        self.compare_chart_card, self.compare_chart_container = self._create_chart_card(
            self.charts_row,
            column=1,
            title="Income vs Expenses",
            subtitle="Monthly cash flow comparison",
            padx=(7, 0),
        )

        # 4. Recent Transactions Card
        self.transaction_frame = ctk.CTkFrame(
            self.body,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        self.transaction_frame.pack(fill="x", padx=8, pady=(0, 10))

        tx_header = ctk.CTkFrame(self.transaction_frame, fg_color="transparent")
        tx_header.pack(fill="x", padx=20, pady=(16, 8))

        tx_title_col = ctk.CTkFrame(tx_header, fg_color="transparent")
        tx_title_col.pack(side="left")

        ctk.CTkLabel(
            tx_title_col,
            text="Recent Transactions",
            font=font(17, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            tx_title_col,
            text="Latest activity recorded in your account",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w")

        if self.on_transactions is not None:
            ctk.CTkButton(
                tx_header,
                text="View All  →",
                width=105,
                height=32,
                corner_radius=8,
                fg_color=theme["primary_soft"],
                hover_color=theme["border"],
                text_color=theme["primary"],
                font=font(12, "bold"),
                command=self.on_transactions,
            ).pack(side="right")

        self.transaction_list = ctk.CTkFrame(
            self.transaction_frame,
            fg_color="transparent",
        )
        self.transaction_list.pack(fill="x", padx=18, pady=(4, 18))

    # =================================
    # CARD & CHART FACTORIES
    # =================================

    def create_card(self, parent, column, title, badge_text, color, badge_bg):
        theme = get_theme()
        padx = (0, 7) if column == 0 else ((7, 7) if column == 1 else (7, 0))

        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
            height=140,
        )
        card.grid(row=0, column=column, sticky="ew", padx=padx)
        card.pack_propagate(False)

        # Top accent stripe
        ctk.CTkFrame(
            card,
            fg_color=color,
            height=4,
            corner_radius=4,
        ).pack(fill="x", padx=18, pady=(14, 10))

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=18)

        ctk.CTkLabel(
            top_row,
            text=title,
            font=font(11, "bold"),
            text_color=theme["muted"],
        ).pack(side="left")

        ctk.CTkLabel(
            top_row,
            text=badge_text,
            font=font(10, "bold"),
            text_color=color,
            fg_color=badge_bg,
            corner_radius=6,
            padx=8,
            pady=2,
        ).pack(side="right")

        value_label = ctk.CTkLabel(
            card,
            text="₹0.00",
            font=font(26, "bold"),
            text_color=color,
            anchor="w",
        )
        value_label.pack(fill="x", padx=18, pady=(8, 2))

        sub_label = ctk.CTkLabel(
            card,
            text="",
            font=font(11),
            text_color=theme["muted"],
            anchor="w",
        )
        sub_label.pack(fill="x", padx=18, pady=(0, 10))

        return value_label, sub_label

    def _create_mini_metric(self, parent, column, label, color):
        theme = get_theme()
        box = ctk.CTkFrame(
            parent,
            fg_color=theme["surface_alt"],
            corner_radius=12,
        )
        box.grid(row=0, column=column, sticky="ew", padx=5)

        ctk.CTkLabel(
            box,
            text=label,
            font=font(11, "bold"),
            text_color=theme["muted"],
        ).pack(anchor="w", padx=14, pady=(10, 2))

        val = ctk.CTkLabel(
            box,
            text="₹0.00",
            font=font(17, "bold"),
            text_color=color,
        )
        val.pack(anchor="w", padx=14, pady=(0, 10))
        return val

    def _create_chart_card(self, parent, column, title, subtitle, padx):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
            height=330,
        )
        card.grid(row=0, column=column, sticky="ew", padx=padx)
        card.pack_propagate(False)

        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(14, 4))

        ctk.CTkLabel(
            head,
            text=title,
            font=font(16, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            head,
            text=subtitle,
            font=font(11),
            text_color=theme["muted"],
        ).pack(anchor="w")

        container = ctk.CTkFrame(card, fg_color=theme["card_bg"])
        container.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        return card, container

    # =================================
    # CHARTS
    # =================================

    def _style_axis(self, axis, figure):
        theme = get_theme()
        figure.patch.set_facecolor(theme["card_bg"])
        axis.set_facecolor(theme["card_bg"])
        axis.grid(axis="y", color=theme["chart_grid"], linestyle="--", alpha=0.8, zorder=0)
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.spines["left"].set_color(theme["chart_grid"])
        axis.spines["bottom"].set_color(theme["chart_grid"])
        axis.tick_params(colors=theme["muted"], labelsize=9)

    def _render_empty_chart(self, container, message):
        theme = get_theme()
        for widget in container.winfo_children():
            widget.destroy()

        empty = ctk.CTkFrame(container, fg_color="transparent")
        empty.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            empty,
            text="◔",
            font=font(28),
            text_color=theme["muted"],
        ).pack()

        ctk.CTkLabel(
            empty,
            text=message,
            font=font(13),
            text_color=theme["muted"],
            justify="center",
        ).pack(pady=(4, 0))

    def update_chart(self, data):
        """Render the Monthly Expenses bar chart."""
        theme = get_theme()
        for widget in self.expense_chart_container.winfo_children():
            widget.destroy()

        expense_rows = [row for row in (data or []) if float(row.get("expense", row.get("total", 0))) > 0]
        if not expense_rows:
            self._render_empty_chart(
                self.expense_chart_container,
                "No expense records yet.\nAdd an expense to see monthly spending.",
            )
            return

        figure = Figure(figsize=(5.2, 2.6), dpi=100)
        axis = figure.add_subplot(111)
        self._style_axis(axis, figure)

        months = [row["month"] for row in expense_rows]
        amounts = [float(row.get("expense", row.get("total", 0))) for row in expense_rows]

        bars = axis.bar(
            months,
            amounts,
            color=theme["primary"],
            width=0.5,
            zorder=3,
        )

        max_amt = max(amounts) if amounts else 0
        axis.set_ylim(0, max_amt * 1.22 if max_amt > 0 else 10)

        for bar, amount in zip(bars, amounts):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + (max_amt * 0.02),
                f"₹{amount:,.0f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color=theme["text"],
            )

        axis.set_ylabel("Amount (₹)", fontsize=9, color=theme["muted"])
        axis.set_xticks(range(len(months)))
        axis.set_xticklabels(months, rotation=15, ha="right")

        figure.tight_layout(pad=1.4)
        canvas = FigureCanvasTkAgg(figure, master=self.expense_chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def update_income_vs_expense_chart(self, data):
        """Render the Income vs Expenses grouped bar chart."""
        theme = get_theme()
        for widget in self.compare_chart_container.winfo_children():
            widget.destroy()

        rows = [
            row for row in (data or [])
            if float(row.get("income", 0)) > 0 or float(row.get("expense", 0)) > 0
        ]
        if not rows:
            self._render_empty_chart(
                self.compare_chart_container,
                "No cash-flow data yet.\nAdd income or expenses to compare.",
            )
            return

        figure = Figure(figsize=(5.2, 2.6), dpi=100)
        axis = figure.add_subplot(111)
        self._style_axis(axis, figure)

        months = [row["month"] for row in rows]
        incomes = [float(row.get("income", 0)) for row in rows]
        expenses = [float(row.get("expense", 0)) for row in rows]

        x_positions = list(range(len(months)))
        bar_width = 0.34

        axis.bar(
            [x - bar_width / 2 for x in x_positions],
            incomes,
            width=bar_width,
            color=theme["success"],
            label="Income",
            zorder=3,
        )
        axis.bar(
            [x + bar_width / 2 for x in x_positions],
            expenses,
            width=bar_width,
            color=theme["danger"],
            label="Expenses",
            zorder=3,
        )

        max_val = max(incomes + expenses) if (incomes or expenses) else 0
        axis.set_ylim(0, max_val * 1.22 if max_val > 0 else 10)
        axis.set_ylabel("Amount (₹)", fontsize=9, color=theme["muted"])
        axis.set_xticks(x_positions)
        axis.set_xticklabels(months, rotation=15, ha="right")
        axis.legend(
            frameon=False,
            fontsize=8.5,
            labelcolor=theme["text"],
            loc="upper right",
        )

        figure.tight_layout(pad=1.4)
        canvas = FigureCanvasTkAgg(figure, master=self.compare_chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # =================================
    # RECENT TRANSACTIONS
    # =================================

    def update_transactions(self, data):
        theme = get_theme()
        for widget in self.transaction_list.winfo_children():
            widget.destroy()

        if not data:
            empty_box = ctk.CTkFrame(
                self.transaction_list,
                fg_color=theme["surface_alt"],
                corner_radius=12,
            )
            empty_box.pack(fill="x", pady=10)

            ctk.CTkLabel(
                empty_box,
                text="No transactions recorded yet",
                font=font(14, "bold"),
                text_color=theme["heading"],
            ).pack(pady=(18, 4))

            ctk.CTkLabel(
                empty_box,
                text="Start adding income or expenses to see your recent financial activity here.",
                font=font(12),
                text_color=theme["muted"],
            ).pack(pady=(0, 12))

            if self.on_transactions is not None:
                ctk.CTkButton(
                    empty_box,
                    text="+  Add Your First Transaction",
                    height=36,
                    corner_radius=10,
                    fg_color=theme["primary"],
                    hover_color=theme["primary_hover"],
                    text_color="#FFFFFF",
                    font=font(12, "bold"),
                    command=self.on_transactions,
                ).pack(pady=(0, 18))
            return

        # Table Header Row
        header_row = ctk.CTkFrame(
            self.transaction_list,
            fg_color=theme["surface_alt"],
            corner_radius=8,
        )
        header_row.pack(fill="x", pady=(4, 6))

        col_weights = [2, 2, 4, 2, 2]
        for col, weight in enumerate(col_weights):
            header_row.grid_columnconfigure(col, weight=weight, uniform="tx_col")

        headers = ["Date", "Category", "Description", "Type", "Amount"]
        for col, heading in enumerate(headers):
            anchor = "e" if col == 4 else "w"
            ctk.CTkLabel(
                header_row,
                text=heading.upper(),
                font=font(11, "bold"),
                text_color=theme["muted"],
                anchor=anchor,
            ).grid(row=0, column=col, padx=12, pady=8, sticky="ew")

        for tx in data:
            row_frame = ctk.CTkFrame(self.transaction_list, fg_color="transparent")
            row_frame.pack(fill="x")
            for col, weight in enumerate(col_weights):
                row_frame.grid_columnconfigure(col, weight=weight, uniform="tx_col")

            is_income = tx["transaction_type"] == "Income"
            amt_color = theme["success"] if is_income else theme["danger"]
            badge_bg = theme["success_soft"] if is_income else theme["danger_soft"]
            sign = "+" if is_income else "-"

            ctk.CTkLabel(
                row_frame,
                text=str(tx["transaction_date"]),
                font=font(12),
                text_color=theme["muted"],
                anchor="w",
            ).grid(row=0, column=0, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(
                row_frame,
                text=tx["category"],
                font=font(12, "bold"),
                text_color=theme["text"],
                anchor="w",
            ).grid(row=0, column=1, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(
                row_frame,
                text=tx["description"] or "—",
                font=font(12),
                text_color=theme["text"],
                anchor="w",
            ).grid(row=0, column=2, padx=12, pady=10, sticky="ew")

            badge_holder = ctk.CTkFrame(row_frame, fg_color="transparent")
            badge_holder.grid(row=0, column=3, padx=12, pady=8, sticky="w")
            ctk.CTkLabel(
                badge_holder,
                text=tx["transaction_type"],
                font=font(11, "bold"),
                text_color=amt_color,
                fg_color=badge_bg,
                corner_radius=6,
                padx=10,
                pady=2,
            ).pack(anchor="w")

            ctk.CTkLabel(
                row_frame,
                text=f"{sign}{format_currency(tx['amount'])}",
                font=font(13, "bold"),
                text_color=amt_color,
                anchor="e",
            ).grid(row=0, column=4, padx=12, pady=10, sticky="ew")

            ctk.CTkFrame(
                self.transaction_list,
                height=1,
                fg_color=theme["border"],
            ).pack(fill="x", padx=8)

    # =================================
    # LOAD DASHBOARD DATA
    # =================================

    def show_db_error(self, message="Unable to load financial data from MySQL."):
        theme = get_theme()
        self.error_label.configure(text=message)
        self.error_banner.pack(fill="x", padx=8, pady=(0, 12))

        self.income_value.configure(text="Unavailable")
        self.expense_value.configure(text="Unavailable")
        self.balance_value.configure(text="Unavailable", text_color=theme["danger"])
        self.income_sub.configure(text="")
        self.expense_sub.configure(text="")
        self.balance_sub.configure(text="")

        self._render_empty_chart(self.expense_chart_container, message)
        self._render_empty_chart(self.compare_chart_container, message)

        for widget in self.transaction_list.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            self.transaction_list,
            text=message,
            text_color=theme["danger"],
            font=font(13),
        ).pack(pady=15)

    def load_dashboard_data(self):
        theme = get_theme()
        self.error_banner.pack_forget()
        self.budget_alert_banner.pack_forget()

        success, payload = get_dashboard_data(self.user["id"])
        if not success:
            self.show_db_error(payload)
            return

        budget_alerts = payload.get("budget_alerts") or []
        if budget_alerts:
            has_exceeded = any(a["status"] == "exceeded" for a in budget_alerts)
            accent = theme["danger"] if has_exceeded else theme["warning"]
            bg_soft = theme["danger_soft"] if has_exceeded else theme["warning_soft"]
            preview = ", ".join(
                f"{a['category']} ({a['usage_pct']:.0f}%)" for a in budget_alerts[:3]
            )
            extra = f" +{len(budget_alerts) - 3} more" if len(budget_alerts) > 3 else ""
            prefix = "Budget Exceeded Alert:" if has_exceeded else "Budget Warning:"
            self.budget_alert_banner.configure(fg_color=bg_soft, border_color=accent)
            self.budget_alert_label.configure(
                text=f"⚠  {prefix} {preview}{extra}",
                text_color=accent,
            )
            self.budget_alert_banner.pack(fill="x", padx=8, pady=(0, 12), before=self.cards_frame)

        summary = payload["summary"]
        ms = payload["monthly_summary"]
        monthly_series = payload["monthly_series"]
        recent_data = payload["recent_transactions"]

        total_income = summary["total_income"]
        total_expenses = summary["total_expenses"]
        balance = summary["balance"]
        total_count = summary["total_count"]

        self.income_value.configure(text=format_currency(total_income))
        self.expense_value.configure(text=format_currency(total_expenses))

        bal_color = theme["primary"] if balance >= 0 else theme["danger"]
        self.balance_value.configure(text=format_currency(balance), text_color=bal_color)

        self.income_sub.configure(text=f"From {total_count} recorded entries")
        if total_income > 0:
            spend_pct = min((total_expenses / total_income) * 100, 999.9)
            self.expense_sub.configure(text=f"{spend_pct:.1f}% of total income")
        else:
            self.expense_sub.configure(text="No income recorded yet")
        self.balance_sub.configure(
            text="Positive cash reserve" if balance >= 0 else "Expenses exceed income"
        )

        # Monthly Summary Strip
        self.monthly_summary_title.configure(text=f"{ms['month_label']} Summary")
        cnt = ms["month_count"]
        self.monthly_badge.configure(
            text=f"{cnt} transaction{'s' if cnt != 1 else ''} this month"
        )
        self.m_income_lbl.configure(text=format_currency(ms["month_income"]))
        self.m_expense_lbl.configure(text=format_currency(ms["month_expenses"]))
        net_color = theme["success"] if ms["month_net"] >= 0 else theme["danger"]
        self.m_net_lbl.configure(text=format_currency(ms["month_net"]), text_color=net_color)

        if ms["month_income"] > 0:
            savings_rate = (ms["month_net"] / ms["month_income"]) * 100
            self.m_savings_lbl.configure(
                text=f"{savings_rate:.1f}%",
                text_color=theme["success"] if savings_rate >= 0 else theme["danger"],
            )
        else:
            self.m_savings_lbl.configure(text="—", text_color=theme["muted"])

        # Charts & Recent Transactions
        self.update_chart(monthly_series)
        self.update_income_vs_expense_chart(monthly_series)
        self.update_transactions(recent_data)
