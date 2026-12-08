"""Category Management view for ExpenseFlow."""

import customtkinter as ctk
from tkinter import messagebox

from database.finance_service import (
    get_categories_with_stats,
    create_category,
    update_category,
    delete_category_by_id,
)
from views.theme import get_theme, font


class CategoriesFrame(ctk.CTkFrame):
    """Full Category Management workspace (View, Add, Edit, Protected Delete)."""

    def __init__(self, master, user):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.user = user
        self.editing_category_id = None
        self._search_after_id = None

        self._build_ui()
        self.load_categories()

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
        header.pack(fill="x", padx=24, pady=(20, 14))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", padx=22, pady=16)

        ctk.CTkLabel(
            title_col,
            text="Categories",
            font=font(24, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="Create, rename, and organize transaction categories safely",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 0))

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
            command=self.load_categories,
        ).pack(side="right", padx=18)

        # Two-Column Workspace
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        workspace.grid_columnconfigure(0, weight=0, minsize=330)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_rowconfigure(0, weight=1)

        # Left Column: Add / Edit Category Card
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
            text="Add New Category",
            font=font(18, "bold"),
            text_color=theme["heading"],
        )
        self.form_title.pack(anchor="w")

        self.form_subtitle = ctk.CTkLabel(
            form_inner,
            text="Add a category for your income or expenses",
            font=font(12),
            text_color=theme["muted"],
        )
        self.form_subtitle.pack(anchor="w", pady=(2, 18))

        ctk.CTkLabel(
            form_inner,
            text="Category Name *",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 6))

        self.name_entry = ctk.CTkEntry(
            form_inner,
            placeholder_text="e.g. Subscriptions, Freelance, Rent",
            height=42,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        self.name_entry.pack(fill="x")
        self.name_entry.bind("<Return>", lambda _e: self.save_category())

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
            text="Add Category",
            height=44,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(14, "bold"),
            command=self.save_category,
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

        # Safety Note Card
        note_box = ctk.CTkFrame(
            form_inner,
            fg_color=theme["surface_alt"],
            corner_radius=12,
        )
        note_box.pack(fill="x", side="bottom", pady=(16, 0))

        ctk.CTkLabel(
            note_box,
            text="Deletion Protection",
            font=font(12, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w", padx=14, pady=(12, 3))

        ctk.CTkLabel(
            note_box,
            text=(
                "Categories linked to existing transactions cannot be deleted "
                "to preserve your historical financial reports."
            ),
            font=font(11),
            text_color=theme["muted"],
            wraplength=260,
            justify="left",
        ).pack(anchor="w", padx=14, pady=(0, 12))

        # Right Column: Categories Directory
        list_card = ctk.CTkFrame(
            workspace,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        list_card.grid(row=0, column=1, sticky="nsew")

        toolbar = ctk.CTkFrame(list_card, fg_color="transparent")
        toolbar.pack(fill="x", padx=20, pady=(18, 10))

        self.count_label = ctk.CTkLabel(
            toolbar,
            text="All Categories",
            font=font(16, "bold"),
            text_color=theme["heading"],
        )
        self.count_label.pack(side="left")

        self.search_entry = ctk.CTkEntry(
            toolbar,
            placeholder_text="Search categories...",
            width=230,
            height=36,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(12),
        )
        self.search_entry.pack(side="right")
        self.search_entry.bind("<KeyRelease>", self._on_search_changed)

        # Table Header
        table_header = ctk.CTkFrame(list_card, fg_color=theme["surface_alt"], corner_radius=8)
        table_header.pack(fill="x", padx=18, pady=(0, 6))
        col_weights = [3, 2, 2, 2]
        for idx, weight in enumerate(col_weights):
            table_header.grid_columnconfigure(idx, weight=weight, uniform="cat_col")

        for idx, heading in enumerate(["Category Name", "Your Usage", "Status", "Actions"]):
            anchor = "center" if idx == 3 else "w"
            ctk.CTkLabel(
                table_header,
                text=heading.upper(),
                font=font(11, "bold"),
                text_color=theme["muted"],
                anchor=anchor,
            ).grid(row=0, column=idx, padx=12, pady=8, sticky="ew")

        self.list_scroll = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.list_scroll.pack(fill="both", expand=True, padx=14, pady=(0, 16))

    # =================================
    # DATA & ACTIONS
    # =================================

    def _set_status(self, message, is_error=True):
        theme = get_theme()
        self.status_label.configure(
            text=message,
            text_color=theme["danger"] if is_error else theme["success"],
        )

    def _on_search_changed(self, _event=None):
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
        self._search_after_id = self.after(200, self.load_categories)

    def load_categories(self):
        theme = get_theme()
        for widget in self.list_scroll.winfo_children():
            widget.destroy()

        ok, rows = get_categories_with_stats(
            user_id=self.user["id"],
            search=self.search_entry.get(),
        )
        if not ok:
            self.count_label.configure(text="Categories Unavailable")
            ctk.CTkLabel(
                self.list_scroll,
                text=rows,
                text_color=theme["danger"],
                font=font(13),
            ).pack(pady=24)
            return

        total = len(rows)
        self.count_label.configure(
            text=f"All Categories ({total})"
        )

        if not rows:
            empty = ctk.CTkFrame(
                self.list_scroll,
                fg_color=theme["surface_alt"],
                corner_radius=12,
            )
            empty.pack(fill="x", pady=14, padx=4)
            ctk.CTkLabel(
                empty,
                text="No categories found",
                font=font(14, "bold"),
                text_color=theme["heading"],
            ).pack(pady=(18, 4))
            ctk.CTkLabel(
                empty,
                text="Add a category on the left or clear your search filter.",
                font=font(12),
                text_color=theme["muted"],
            ).pack(pady=(0, 18))
            return

        for cat in rows:
            self._create_category_row(cat)

    def _create_category_row(self, cat):
        theme = get_theme()
        row = ctk.CTkFrame(
            self.list_scroll,
            fg_color=theme["surface_alt"],
            corner_radius=10,
        )
        row.pack(fill="x", pady=4, padx=2)

        col_weights = [3, 2, 2, 2]
        for idx, weight in enumerate(col_weights):
            row.grid_columnconfigure(idx, weight=weight, uniform="cat_col")

        ctk.CTkLabel(
            row,
            text=cat["name"],
            font=font(13, "bold"),
            text_color=theme["heading"],
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=12, sticky="ew")

        cnt = cat["user_tx_count"]
        usage_text = f"{cnt} transaction{'s' if cnt != 1 else ''}" if cnt > 0 else "No entries yet"
        ctk.CTkLabel(
            row,
            text=usage_text,
            font=font(12),
            text_color=theme["muted"],
            anchor="w",
        ).grid(row=0, column=1, padx=12, pady=12, sticky="ew")

        status_holder = ctk.CTkFrame(row, fg_color="transparent")
        status_holder.grid(row=0, column=2, padx=12, pady=8, sticky="w")
        if cat["is_in_use"]:
            badge_text = "In Use"
            badge_fg = theme["primary"]
            badge_bg = theme["primary_soft"]
        else:
            badge_text = "Unused"
            badge_fg = theme["muted"]
            badge_bg = theme["card_bg"]

        ctk.CTkLabel(
            status_holder,
            text=badge_text,
            font=font(11, "bold"),
            text_color=badge_fg,
            fg_color=badge_bg,
            corner_radius=6,
            padx=10,
            pady=2,
        ).pack(anchor="w")

        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.grid(row=0, column=3, padx=8, pady=6)

        ctk.CTkButton(
            actions,
            text="Edit",
            width=54,
            height=30,
            corner_radius=8,
            fg_color=theme["primary_soft"],
            hover_color=theme["border"],
            text_color=theme["primary"],
            font=font(11, "bold"),
            command=lambda c=cat: self.start_edit(c),
        ).pack(side="left", padx=(0, 6))

        del_fg = theme["border"] if cat["is_in_use"] else theme["danger"]
        del_hover = theme["border"] if cat["is_in_use"] else theme["danger_hover"]
        del_text = theme["muted"] if cat["is_in_use"] else "#FFFFFF"

        ctk.CTkButton(
            actions,
            text="Del",
            width=50,
            height=30,
            corner_radius=8,
            fg_color=del_fg,
            hover_color=del_hover,
            text_color=del_text,
            font=font(11, "bold"),
            command=lambda c=cat: self.delete_category(c),
        ).pack(side="left")

    def save_category(self):
        name = self.name_entry.get()
        if self.editing_category_id is None:
            ok, result = create_category(name)
            if ok:
                self.name_entry.delete(0, "end")
                self._set_status(f"Category '{result['name']}' added!", is_error=False)
                self.load_categories()
            else:
                self._set_status(result, is_error=True)
        else:
            ok, result = update_category(self.editing_category_id, name)
            if ok:
                self.cancel_edit(clear_status=False)
                self._set_status(result, is_error=False)
                self.load_categories()
            else:
                self._set_status(result, is_error=True)

    def start_edit(self, cat):
        theme = get_theme()
        self.editing_category_id = cat["id"]
        self.form_card.configure(border_color=theme["primary"], border_width=2)
        self.form_title.configure(text=f"Edit Category #{cat['id']}")
        self.form_subtitle.configure(text="Rename this category across your records")
        self.save_btn.configure(text="Update Category")

        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, cat["name"])
        self._set_status("", is_error=False)
        self.cancel_btn.pack(fill="x", pady=(0, 8))

    def cancel_edit(self, clear_status=True):
        theme = get_theme()
        self.editing_category_id = None
        self.form_card.configure(border_color=theme["border"], border_width=1)
        self.form_title.configure(text="Add New Category")
        self.form_subtitle.configure(text="Add a category for your income or expenses")
        self.save_btn.configure(text="Add Category")
        self.cancel_btn.pack_forget()
        self.name_entry.delete(0, "end")
        if clear_status:
            self._set_status("", is_error=False)

    def delete_category(self, cat):
        if cat["is_in_use"]:
            messagebox.showwarning(
                "Category In Use",
                f"'{cat['name']}' cannot be deleted because it is currently used by existing transactions.",
            )
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete the category '{cat['name']}'?",
        )
        if not confirm:
            return

        ok, message = delete_category_by_id(cat["id"])
        if ok:
            if self.editing_category_id == cat["id"]:
                self.cancel_edit(clear_status=False)
            self._set_status(message, is_error=False)
            self.load_categories()
        else:
            messagebox.showwarning("Cannot Delete Category", message)
            self.load_categories()
