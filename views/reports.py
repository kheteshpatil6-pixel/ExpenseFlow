"""Reports & Analytics view for ExpenseFlow."""

import csv
from datetime import datetime
import customtkinter as ctk
from tkinter import filedialog, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends.backend_pdf import PdfPages

from database.finance_service import get_reports_data, format_currency
from views.theme import get_theme, font


CHART_PALETTE = [
    "#4F46E5",
    "#0EA5E9",
    "#16A34A",
    "#F59E0B",
    "#EC4899",
    "#8B5CF6",
    "#14B8A6",
    "#64748B",
]


class ReportsFrame(ctk.CTkFrame):
    """Comprehensive financial analytics, Matplotlib charts, and CSV export view."""

    def __init__(self, master, user):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.user = user
        self.report_data = None

        self._build_ui()
        self.load_reports()

    def _build_ui(self):
        theme = get_theme()

        # Header Card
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
            text="Reports & Analytics",
            font=font(24, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="Monthly income, expense trends, category insights, and CSV export",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 0))

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right", padx=18)

        self.period_menu = ctk.CTkOptionMenu(
            controls,
            values=["All Time", "This Year", "Last 6 Months", "This Month"],
            width=140,
            height=36,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            button_color=theme["primary"],
            button_hover_color=theme["primary_hover"],
            text_color=theme["text"],
            font=font(12, "bold"),
            command=lambda _v: self.load_reports(),
        )
        self.period_menu.set("All Time")
        self.period_menu.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            controls,
            text="↻  Refresh",
            width=102,
            height=36,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            hover_color=theme["border"],
            text_color=theme["text"],
            font=font(12, "bold"),
            command=self.load_reports,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            controls,
            text="⬇  Export CSV",
            width=116,
            height=36,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(12, "bold"),
            command=self.export_csv,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            controls,
            text="⬇  Export PDF",
            width=116,
            height=36,
            corner_radius=10,
            fg_color=theme["secondary"],
            hover_color=theme["sidebar_hover"],
            text_color="#FFFFFF",
            font=font(12, "bold"),
            command=self.export_pdf,
        ).pack(side="left")

        # Scrollable Content Body
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        self.body.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        # Error Banner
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

        # 1. Financial Summary KPI Strip (4 columns)
        summary_row = ctk.CTkFrame(self.body, fg_color="transparent")
        summary_row.pack(fill="x", padx=8, pady=(4, 14))
        for col in range(4):
            summary_row.grid_columnconfigure(col, weight=1, uniform="rep_kpi")

        self.kpi_income_val, self.kpi_income_sub = self._create_kpi_card(
            summary_row, 0, "MONTHLY INCOME REPORT", theme["success"], (0, 6)
        )
        self.kpi_expense_val, self.kpi_expense_sub = self._create_kpi_card(
            summary_row, 1, "MONTHLY EXPENSE REPORT", theme["danger"], (6, 6)
        )
        self.kpi_net_val, self.kpi_net_sub = self._create_kpi_card(
            summary_row, 2, "NET SAVINGS", theme["primary"], (6, 6)
        )
        self.kpi_top_val, self.kpi_top_sub = self._create_kpi_card(
            summary_row, 3, "TOP SPENDING CATEGORY", theme["warning"], (6, 0)
        )

        # 2. Charts Row 1: Income vs Expense Comparison + Monthly Spending Trends
        row1 = ctk.CTkFrame(self.body, fg_color="transparent")
        row1.pack(fill="x", padx=8, pady=(0, 14))
        row1.grid_columnconfigure(0, weight=1, uniform="rep_c1")
        row1.grid_columnconfigure(1, weight=1, uniform="rep_c1")

        self.compare_chart_box = self._create_panel(
            row1,
            0,
            "Income vs Expense Comparison",
            "Side-by-side monthly financial performance",
            (0, 7),
            height=330,
        )
        self.trend_chart_box = self._create_panel(
            row1,
            1,
            "Monthly Spending Trends",
            "Expense trajectory with period average baseline",
            (7, 0),
            height=330,
        )

        # 3. Charts Row 2: Category-wise Expense Donut + Highest Spending Categories
        row2 = ctk.CTkFrame(self.body, fg_color="transparent")
        row2.pack(fill="x", padx=8, pady=(0, 14))
        row2.grid_columnconfigure(0, weight=1, uniform="rep_c2")
        row2.grid_columnconfigure(1, weight=1, uniform="rep_c2")

        self.category_chart_box = self._create_panel(
            row2,
            0,
            "Category-wise Expense Analysis",
            "Share of expenses distributed by category",
            (0, 7),
            height=330,
        )
        self.top_categories_box = self._create_panel(
            row2,
            1,
            "Highest Spending Categories",
            "Ranked expense categories by total outflow",
            (7, 0),
            height=330,
        )

        # 4. Monthly Income & Expense Breakdown Table
        monthly_card = ctk.CTkFrame(
            self.body,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        monthly_card.pack(fill="x", padx=8, pady=(0, 12))

        m_head = ctk.CTkFrame(monthly_card, fg_color="transparent")
        m_head.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            m_head,
            text="Monthly Income & Expense Summary",
            font=font(17, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            m_head,
            text="Detailed month-by-month breakdown of inflows, outflows, and net savings",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w")

        self.monthly_table = ctk.CTkFrame(monthly_card, fg_color="transparent")
        self.monthly_table.pack(fill="x", padx=18, pady=(4, 18))

    def _create_kpi_card(self, parent, col, title, color, padx):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
            height=132,
        )
        card.grid(row=0, column=col, sticky="ew", padx=padx)
        card.pack_propagate(False)

        ctk.CTkFrame(card, fg_color=color, height=4, corner_radius=4).pack(
            fill="x", padx=16, pady=(12, 8)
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
            font=font(21, "bold"),
            text_color=color,
            anchor="w",
        )
        val.pack(fill="x", padx=16, pady=(6, 2))

        sub = ctk.CTkLabel(
            card,
            text="",
            font=font(11),
            text_color=theme["muted"],
            anchor="w",
        )
        sub.pack(fill="x", padx=16, pady=(0, 10))
        return val, sub

    def _create_panel(self, parent, col, title, subtitle, padx, height=330):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
            height=height,
        )
        card.grid(row=0, column=col, sticky="ew", padx=padx)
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
        return container

    # =================================
    # DATA LOADING
    # =================================

    def load_reports(self):
        theme = get_theme()
        self.error_banner.pack_forget()
        period = self.period_menu.get()

        ok, payload = get_reports_data(self.user["id"], period=period)
        if not ok:
            self.report_data = None
            self.error_label.configure(text=payload)
            self.error_banner.pack(fill="x", padx=8, pady=(0, 12))
            self._render_empty(self.compare_chart_box, payload)
            self._render_empty(self.trend_chart_box, payload)
            self._render_empty(self.category_chart_box, payload)
            self._render_empty(self.top_categories_box, payload)
            return

        self.report_data = payload
        summary = payload["summary"]
        monthly = payload["monthly_breakdown"]
        categories = payload["category_expenses"]

        # Update KPI Summary Cards
        self.kpi_income_val.configure(text=format_currency(summary["total_income"]))
        self.kpi_income_sub.configure(
            text=f"Avg {format_currency(summary['avg_monthly_income'])}/mo  •  {summary['income_count']} entries"
        )

        self.kpi_expense_val.configure(text=format_currency(summary["total_expenses"]))
        self.kpi_expense_sub.configure(
            text=f"Avg {format_currency(summary['avg_monthly_expense'])}/mo  •  {summary['expense_count']} entries"
        )

        net = summary["net_savings"]
        net_color = theme["primary"] if net >= 0 else theme["danger"]
        self.kpi_net_val.configure(text=format_currency(net), text_color=net_color)
        self.kpi_net_sub.configure(
            text=f"Savings rate: {summary['savings_rate']:.1f}% ({summary['tx_count']} total)"
        )

        top_cat = summary["top_category"]
        if top_cat:
            self.kpi_top_val.configure(text=top_cat["category"])
            self.kpi_top_sub.configure(
                text=f"{format_currency(top_cat['total'])} ({top_cat['share_pct']:.1f}% of spending)"
            )
        else:
            self.kpi_top_val.configure(text="—")
            self.kpi_top_sub.configure(text="No expenses in selected period")

        # Render Charts & Breakdowns
        self._render_income_vs_expense_chart(monthly)
        self._render_spending_trend_chart(monthly)
        self._render_category_chart(categories)
        self._render_top_categories_list(categories)
        self._render_monthly_table(monthly)

    # =================================
    # MATPLOTLIB CHARTS & PANELS
    # =================================

    def _clear_box(self, container):
        for widget in container.winfo_children():
            widget.destroy()

    def _render_empty(self, container, message):
        theme = get_theme()
        self._clear_box(container)
        box = ctk.CTkFrame(container, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(box, text="◔", font=font(28), text_color=theme["muted"]).pack()
        ctk.CTkLabel(
            box,
            text=message,
            font=font(12),
            text_color=theme["muted"],
            justify="center",
        ).pack(pady=(4, 0))

    def _style_axis(self, axis, figure):
        theme = get_theme()
        figure.patch.set_facecolor(theme["card_bg"])
        axis.set_facecolor(theme["card_bg"])
        axis.grid(axis="y", color=theme["chart_grid"], linestyle="--", alpha=0.8, zorder=0)
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.spines["left"].set_color(theme["chart_grid"])
        axis.spines["bottom"].set_color(theme["chart_grid"])
        axis.tick_params(colors=theme["muted"], labelsize=8.5)

    def _render_income_vs_expense_chart(self, monthly):
        theme = get_theme()
        self._clear_box(self.compare_chart_box)
        if not monthly:
            self._render_empty(self.compare_chart_box, "No transactions in this period.")
            return

        figure = Figure(figsize=(5.2, 2.5), dpi=100)
        axis = figure.add_subplot(111)
        self._style_axis(axis, figure)

        months = [m["month"] for m in monthly]
        incomes = [m["income"] for m in monthly]
        expenses = [m["expense"] for m in monthly]
        x = list(range(len(months)))
        width = 0.34

        axis.bar(
            [i - width / 2 for i in x],
            incomes,
            width=width,
            color=theme["success"],
            label="Income",
            zorder=3,
        )
        axis.bar(
            [i + width / 2 for i in x],
            expenses,
            width=width,
            color=theme["danger"],
            label="Expenses",
            zorder=3,
        )

        max_val = max(incomes + expenses) if (incomes or expenses) else 0
        axis.set_ylim(0, max_val * 1.22 if max_val > 0 else 10)
        axis.set_ylabel("Amount (₹)", fontsize=9, color=theme["muted"])
        axis.set_xticks(x)
        axis.set_xticklabels(months, rotation=15, ha="right")
        axis.legend(frameon=False, fontsize=8.5, labelcolor=theme["text"], loc="upper right")

        figure.tight_layout(pad=1.3)
        canvas = FigureCanvasTkAgg(figure, master=self.compare_chart_box)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _render_spending_trend_chart(self, monthly):
        theme = get_theme()
        self._clear_box(self.trend_chart_box)
        if not monthly:
            self._render_empty(self.trend_chart_box, "No spending data to plot trends.")
            return

        figure = Figure(figsize=(5.2, 2.5), dpi=100)
        axis = figure.add_subplot(111)
        self._style_axis(axis, figure)

        months = [m["month"] for m in monthly]
        expenses = [m["expense"] for m in monthly]
        x = list(range(len(months)))

        axis.plot(
            x,
            expenses,
            color=theme["primary"],
            linewidth=2.4,
            marker="o",
            markersize=6,
            zorder=4,
            label="Monthly Expense",
        )
        axis.fill_between(x, expenses, color=theme["primary"], alpha=0.14, zorder=2)

        avg_exp = sum(expenses) / len(expenses) if expenses else 0
        if avg_exp > 0:
            axis.axhline(
                avg_exp,
                color=theme["warning"],
                linestyle=":",
                linewidth=1.6,
                label=f"Avg (₹{avg_exp:,.0f})",
                zorder=3,
            )

        max_val = max(expenses) if expenses else 0
        axis.set_ylim(0, max_val * 1.25 if max_val > 0 else 10)
        for xi, val in zip(x, expenses):
            axis.text(
                xi,
                val + (max_val * 0.03),
                f"₹{val:,.0f}",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color=theme["text"],
            )

        axis.set_ylabel("Expenses (₹)", fontsize=9, color=theme["muted"])
        axis.set_xticks(x)
        axis.set_xticklabels(months, rotation=15, ha="right")
        axis.legend(frameon=False, fontsize=8.5, labelcolor=theme["text"], loc="upper right")

        figure.tight_layout(pad=1.3)
        canvas = FigureCanvasTkAgg(figure, master=self.trend_chart_box)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _render_category_chart(self, categories):
        theme = get_theme()
        self._clear_box(self.category_chart_box)
        if not categories:
            self._render_empty(self.category_chart_box, "No expense categories recorded yet.")
            return

        # Group minor tail categories beyond top 6 for visual clarity
        if len(categories) > 6:
            top_items = categories[:6]
            other_total = sum(c["total"] for c in categories[6:])
            labels = [c["category"] for c in top_items] + ["Other"]
            values = [c["total"] for c in top_items] + [other_total]
        else:
            labels = [c["category"] for c in categories]
            values = [c["total"] for c in categories]

        figure = Figure(figsize=(5.2, 2.5), dpi=100)
        figure.patch.set_facecolor(theme["card_bg"])
        axis = figure.add_subplot(111)
        axis.set_facecolor(theme["card_bg"])

        colors = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(labels))]
        wedges, _texts, autotexts = axis.pie(
            values,
            colors=colors,
            autopct="%1.1f%%",
            pctdistance=0.76,
            startangle=90,
            wedgeprops={"width": 0.42, "edgecolor": theme["card_bg"], "linewidth": 2},
            textprops={"color": "#FFFFFF", "fontsize": 8, "fontweight": "bold"},
        )
        for autotext in autotexts:
            autotext.set_color("#FFFFFF")

        axis.legend(
            wedges,
            [f"{lbl} (₹{val:,.0f})" for lbl, val in zip(labels, values)],
            loc="center left",
            bbox_to_anchor=(0.95, 0.5),
            frameon=False,
            fontsize=8.2,
            labelcolor=theme["text"],
        )
        axis.axis("equal")

        figure.tight_layout(pad=1.0)
        canvas = FigureCanvasTkAgg(figure, master=self.category_chart_box)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _render_top_categories_list(self, categories):
        theme = get_theme()
        self._clear_box(self.top_categories_box)
        if not categories:
            self._render_empty(self.top_categories_box, "No expense categories to rank yet.")
            return

        scroll = ctk.CTkScrollableFrame(self.top_categories_box, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        for idx, cat in enumerate(categories):
            color = CHART_PALETTE[idx % len(CHART_PALETTE)]
            item = ctk.CTkFrame(scroll, fg_color=theme["surface_alt"], corner_radius=10)
            item.pack(fill="x", pady=4, padx=4)

            top_line = ctk.CTkFrame(item, fg_color="transparent")
            top_line.pack(fill="x", padx=12, pady=(8, 4))

            ctk.CTkLabel(
                top_line,
                text=f"#{idx + 1}  {cat['category']}",
                font=font(12, "bold"),
                text_color=theme["heading"],
            ).pack(side="left")

            ctk.CTkLabel(
                top_line,
                text=f"{format_currency(cat['total'])}  ({cat['share_pct']:.1f}%)",
                font=font(12, "bold"),
                text_color=color,
            ).pack(side="right")

            bar = ctk.CTkProgressBar(
                item,
                height=7,
                corner_radius=4,
                fg_color=theme["border"],
                progress_color=color,
            )
            bar.set(max(0.0, min(1.0, cat["share_pct"] / 100.0)))
            bar.pack(fill="x", padx=12, pady=(0, 4))

            ctk.CTkLabel(
                item,
                text=f"{cat['tx_count']} expense transaction{'s' if cat['tx_count'] != 1 else ''}",
                font=font(10),
                text_color=theme["muted"],
            ).pack(anchor="w", padx=12, pady=(0, 8))

    def _render_monthly_table(self, monthly):
        theme = get_theme()
        self._clear_box(self.monthly_table)

        if not monthly:
            ctk.CTkLabel(
                self.monthly_table,
                text="No monthly records available for the selected period.",
                font=font(13),
                text_color=theme["muted"],
            ).pack(pady=18)
            return

        header = ctk.CTkFrame(self.monthly_table, fg_color=theme["surface_alt"], corner_radius=8)
        header.pack(fill="x", pady=(4, 6))

        weights = [2, 2, 2, 2, 1]
        for col, w in enumerate(weights):
            header.grid_columnconfigure(col, weight=w, uniform="m_rep_col")

        titles = ["Month", "Monthly Income", "Monthly Expenses", "Net Savings", "Entries"]
        for col, title in enumerate(titles):
            anchor = "e" if col in (1, 2, 3, 4) else "w"
            ctk.CTkLabel(
                header,
                text=title.upper(),
                font=font(11, "bold"),
                text_color=theme["muted"],
                anchor=anchor,
            ).grid(row=0, column=col, padx=12, pady=8, sticky="ew")

        for row_data in reversed(monthly):
            row = ctk.CTkFrame(self.monthly_table, fg_color="transparent")
            row.pack(fill="x")
            for col, w in enumerate(weights):
                row.grid_columnconfigure(col, weight=w, uniform="m_rep_col")

            net_color = theme["success"] if row_data["net"] >= 0 else theme["danger"]

            ctk.CTkLabel(
                row,
                text=row_data["month"],
                font=font(12, "bold"),
                text_color=theme["text"],
                anchor="w",
            ).grid(row=0, column=0, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(
                row,
                text=format_currency(row_data["income"]),
                font=font(12, "bold"),
                text_color=theme["success"],
                anchor="e",
            ).grid(row=0, column=1, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(
                row,
                text=format_currency(row_data["expense"]),
                font=font(12, "bold"),
                text_color=theme["danger"],
                anchor="e",
            ).grid(row=0, column=2, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(
                row,
                text=format_currency(row_data["net"]),
                font=font(12, "bold"),
                text_color=net_color,
                anchor="e",
            ).grid(row=0, column=3, padx=12, pady=10, sticky="ew")

            ctk.CTkLabel(
                row,
                text=str(row_data["tx_count"]),
                font=font(12),
                text_color=theme["muted"],
                anchor="e",
            ).grid(row=0, column=4, padx=12, pady=10, sticky="ew")

            ctk.CTkFrame(self.monthly_table, height=1, fg_color=theme["border"]).pack(
                fill="x", padx=8
            )

    # =================================
    # CSV EXPORT
    # =================================

    def export_csv(self):
        if not self.report_data or not self.report_data.get("export_rows"):
            messagebox.showinfo(
                "No Data to Export",
                "There are no transactions in the selected period to export.",
            )
            return

        period_slug = self.period_menu.get().lower().replace(" ", "_")
        default_name = f"expenseflow_report_{period_slug}_{datetime.now().strftime('%Y%m%d')}.csv"

        file_path = filedialog.asksaveasfilename(
            title="Export Financial Report to CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not file_path:
            return

        try:
            self.write_csv_file(file_path, self.report_data)
            messagebox.showinfo(
                "Export Successful",
                f"Report exported successfully to:\n{file_path}",
            )
        except Exception as e:
            messagebox.showerror("Export Failed", f"Unable to export CSV file:\n{e}")

    @staticmethod
    def write_csv_file(file_path, report_data):
        """Write transactions and summary metrics to a UTF-8 BOM CSV file."""
        summary = report_data["summary"]
        rows = report_data["export_rows"]

        with open(file_path, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Type", "Category", "Amount (INR)", "Description"])
            for row in rows:
                writer.writerow([
                    str(row["transaction_date"]),
                    row["transaction_type"],
                    row["category"],
                    f"{float(row['amount']):.2f}",
                    row["description"],
                ])

            writer.writerow([])
            writer.writerow(["Financial Summary", "Value"])
            writer.writerow(["Total Income (INR)", f"{summary['total_income']:.2f}"])
            writer.writerow(["Total Expenses (INR)", f"{summary['total_expenses']:.2f}"])
            writer.writerow(["Net Savings (INR)", f"{summary['net_savings']:.2f}"])
            writer.writerow(["Savings Rate (%)", f"{summary['savings_rate']:.1f}%"])

    # =================================
    # PDF EXPORT
    # =================================

    def export_pdf(self):
        if not self.report_data or not self.report_data.get("export_rows"):
            messagebox.showinfo(
                "No Data to Export",
                "There are no transactions in the selected period to export.",
            )
            return

        period = self.period_menu.get()
        period_slug = period.lower().replace(" ", "_")
        default_name = f"expenseflow_report_{period_slug}_{datetime.now().strftime('%Y%m%d')}.pdf"

        file_path = filedialog.asksaveasfilename(
            title="Export Financial Report to PDF",
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        if not file_path:
            return

        try:
            self.write_pdf_file(
                file_path,
                self.report_data,
                period=period,
                user_name=self.user.get("full_name", ""),
            )
            messagebox.showinfo(
                "Export Successful",
                f"PDF report exported successfully to:\n{file_path}",
            )
        except Exception as e:
            messagebox.showerror("Export Failed", f"Unable to export PDF file:\n{e}")

    @staticmethod
    def write_pdf_file(file_path, report_data, period="All Time", user_name=""):
        """Generate a clean multi-section PDF financial report using Matplotlib PdfPages."""
        summary = report_data["summary"]
        monthly = report_data.get("monthly_breakdown") or []
        categories = report_data.get("category_expenses") or []

        with PdfPages(file_path) as pdf:
            # Page 1: Executive Summary + Visual Charts
            fig = Figure(figsize=(8.27, 11.69), dpi=150)  # A4 Portrait
            fig.patch.set_facecolor("#FFFFFF")

            # Header Title & Metadata
            fig.text(
                0.07,
                0.95,
                "ExpenseFlow Financial Report",
                fontsize=20,
                fontweight="bold",
                color="#0F172A",
            )
            meta_parts = [f"Period: {period}", f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}"]
            if user_name:
                meta_parts.insert(0, f"Account: {user_name}")
            fig.text(0.07, 0.925, "  •  ".join(meta_parts), fontsize=9.5, color="#64748B")

            # Summary KPI strip
            kpi_text = (
                f"Total Income: INR {summary['total_income']:,.2f}    |    "
                f"Total Expenses: INR {summary['total_expenses']:,.2f}    |    "
                f"Net Savings: INR {summary['net_savings']:,.2f} ({summary['savings_rate']:.1f}%)"
            )
            fig.text(
                0.07,
                0.892,
                kpi_text,
                fontsize=10,
                fontweight="bold",
                color="#1E293B",
                bbox={"boxstyle": "round,pad=0.6", "facecolor": "#F1F5F9", "edgecolor": "#CBD5E1"},
            )

            # Chart 1: Monthly Income vs Expense
            ax1 = fig.add_axes([0.09, 0.57, 0.84, 0.26])
            if monthly:
                months = [m["month"] for m in monthly]
                incomes = [m["income"] for m in monthly]
                expenses = [m["expense"] for m in monthly]
                x = list(range(len(months)))
                w = 0.35
                ax1.bar([i - w / 2 for i in x], incomes, width=w, color="#16A34A", label="Income")
                ax1.bar([i + w / 2 for i in x], expenses, width=w, color="#DC2626", label="Expenses")
                ax1.set_xticks(x)
                ax1.set_xticklabels(months, rotation=20, ha="right", fontsize=8)
                ax1.legend(frameon=False, fontsize=8.5, loc="upper right")
            else:
                ax1.text(0.5, 0.5, "No monthly data available", ha="center", va="center", color="#64748B")
            ax1.set_title("Monthly Income vs Expenses", fontsize=11, fontweight="bold", color="#0F172A", loc="left")
            ax1.grid(axis="y", linestyle="--", alpha=0.5)
            ax1.spines["top"].set_visible(False)
            ax1.spines["right"].set_visible(False)

            # Chart 2: Category Expense Breakdown
            ax2 = fig.add_axes([0.09, 0.14, 0.84, 0.34])
            if categories:
                top_cats = categories[:8]
                labels = [c["category"] for c in top_cats][::-1]
                totals = [c["total"] for c in top_cats][::-1]
                bars = ax2.barh(labels, totals, color="#4F46E5", height=0.55)
                max_t = max(totals) if totals else 1
                ax2.set_xlim(0, max_t * 1.22)
                for bar, val in zip(bars, totals):
                    ax2.text(
                        bar.get_width() + max_t * 0.02,
                        bar.get_y() + bar.get_height() / 2,
                        f"INR {val:,.0f}",
                        va="center",
                        fontsize=8,
                        color="#1E293B",
                    )
            else:
                ax2.text(0.5, 0.5, "No category expenses available", ha="center", va="center", color="#64748B")
            ax2.set_title("Top Spending Categories", fontsize=11, fontweight="bold", color="#0F172A", loc="left")
            ax2.grid(axis="x", linestyle="--", alpha=0.5)
            ax2.spines["top"].set_visible(False)
            ax2.spines["right"].set_visible(False)

            pdf.savefig(fig)

            # Page 2: Monthly Summary Table (if monthly rows exist)
            if monthly:
                fig2 = Figure(figsize=(8.27, 11.69), dpi=150)
                fig2.patch.set_facecolor("#FFFFFF")
                fig2.text(
                    0.07,
                    0.94,
                    "Monthly Income & Expense Breakdown",
                    fontsize=16,
                    fontweight="bold",
                    color="#0F172A",
                )
                ax_tbl = fig2.add_axes([0.07, 0.12, 0.86, 0.78])
                ax_tbl.axis("off")

                col_labels = ["Month", "Income (INR)", "Expenses (INR)", "Net Savings (INR)", "Entries"]
                table_rows = [
                    [
                        m["month"],
                        f"{m['income']:,.2f}",
                        f"{m['expense']:,.2f}",
                        f"{m['net']:,.2f}",
                        str(m["tx_count"]),
                    ]
                    for m in reversed(monthly[:28])
                ]
                tbl = ax_tbl.table(
                    cellText=table_rows,
                    colLabels=col_labels,
                    loc="upper center",
                    cellLoc="right",
                )
                tbl.auto_set_font_size(False)
                tbl.set_fontsize(9)
                tbl.scale(1.0, 1.5)
                for (r_idx, c_idx), cell in tbl.get_celld().items():
                    cell.set_edgecolor("#CBD5E1")
                    if r_idx == 0:
                        cell.set_facecolor("#0F172A")
                        cell.set_text_props(color="#FFFFFF", fontweight="bold")
                    elif r_idx % 2 == 0:
                        cell.set_facecolor("#F8FAFC")
                    if c_idx == 0 and r_idx > 0:
                        cell.set_text_props(ha="left")

                pdf.savefig(fig2)
