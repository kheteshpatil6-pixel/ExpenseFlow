"""Main application window and navigation shell for ExpenseFlow."""

import os
import tkinter as tk
import customtkinter as ctk

from config import APP_NAME
from views.scroll_fix import enable_touchpad_scrolling
from views.theme import (
    get_theme,
    set_theme_mode,
    load_saved_theme,
    save_theme_preference,
    font,
    get_initials,
)
from views.login import LoginFrame
from views.register import RegisterFrame
from views.dashboard import DashboardFrame
from views.transactions import TransactionsFrame
from views.reports import ReportsFrame
from views.categories import CategoriesFrame
from views.budgets import BudgetsFrame
from views.settings import SettingsFrame


# Default / Saved Application Theme & Trackpad Scroll Support
enable_touchpad_scrolling()
set_theme_mode(load_saved_theme())
ctk.set_default_color_theme("blue")


class ExpenseFlowApp(ctk.CTk):
    """Root desktop window managing authentication and workspace navigation."""

    def __init__(self):
        super().__init__()

        theme = get_theme()
        self.title(f"{APP_NAME} - Personal Finance Management")
        self.geometry("1280x820")
        self.minsize(1040, 700)
        self.configure(fg_color=theme["bg"])
        self._set_window_icon()

        self.current_user = None
        self.active_route = None
        self.nav_buttons = {}

        # Root container switches cleanly between Auth shell and Workspace shell
        self.root_container = ctk.CTkFrame(self, fg_color="transparent")
        self.root_container.pack(fill="both", expand=True)

        self.sidebar = None
        self.content = None
        self.profile_initials_label = None
        self.profile_name_label = None
        self.profile_email_label = None

        self.show_login()

    # =================================
    # SHELL MANAGEMENT
    # =================================

    def _set_window_icon(self):
        assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        ico_path = os.path.join(assets_dir, "icon.ico")
        png_path = os.path.join(assets_dir, "icon.png")
        try:
            if os.path.exists(ico_path):
                self.iconbitmap(ico_path)
        except Exception:
            pass
        try:
            if os.path.exists(png_path):
                self._icon_photo = tk.PhotoImage(file=png_path)
                self.iconphoto(True, self._icon_photo)
        except Exception:
            pass

    def _clear_root(self):
        for widget in self.root_container.winfo_children():
            widget.destroy()
        self.sidebar = None
        self.content = None
        self.nav_buttons = {}
        self.profile_initials_label = None
        self.profile_name_label = None
        self.profile_email_label = None

    def _ensure_workspace_shell(self):
        """Build the authenticated sidebar + content shell if not already active."""
        if self.sidebar is not None and self.content is not None:
            return

        self._clear_root()
        theme = get_theme()
        self.configure(fg_color=theme["bg"])

        workspace = ctk.CTkFrame(self.root_container, fg_color=theme["bg"], corner_radius=0)
        workspace.pack(fill="both", expand=True)

        self.sidebar = ctk.CTkFrame(
            workspace,
            width=255,
            corner_radius=0,
            fg_color=theme["sidebar_bg"],
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.content = ctk.CTkFrame(
            workspace,
            corner_radius=0,
            fg_color=theme["bg"],
        )
        self.content.pack(side="right", fill="both", expand=True)

        self.create_sidebar()

    def clear_content(self):
        if self.content is not None:
            for widget in self.content.winfo_children():
                widget.destroy()

    # =================================
    # SIDEBAR
    # =================================

    def create_sidebar(self):
        theme = get_theme()

        # 1. ExpenseFlow Logo
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=20, pady=(26, 24))

        ctk.CTkLabel(
            logo_frame,
            text="EF",
            width=42,
            height=42,
            corner_radius=12,
            fg_color=theme["primary"],
            text_color="#FFFFFF",
            font=font(17, "bold"),
        ).pack(side="left", padx=(0, 12))

        brand_text = ctk.CTkFrame(logo_frame, fg_color="transparent")
        brand_text.pack(side="left", fill="x")

        ctk.CTkLabel(
            brand_text,
            text="ExpenseFlow",
            font=font(18, "bold"),
            text_color="#FFFFFF",
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand_text,
            text="Personal Finance",
            font=font(11),
            text_color=theme["sidebar_muted"],
        ).pack(anchor="w")

        # Main Menu Heading
        ctk.CTkLabel(
            self.sidebar,
            text="MAIN MENU",
            font=font(10, "bold"),
            text_color=theme["sidebar_muted"],
        ).pack(anchor="w", padx=22, pady=(4, 8))

        menu_items = [
            ("dashboard", "◈", "Dashboard", self.open_sidebar_dashboard),
            ("transactions", "⇄", "Transactions", self.open_sidebar_transactions),
            ("budgets", "◎", "Budgets & Alerts", self.open_sidebar_budgets),
            ("reports", "◔", "Reports & Analytics", self.open_sidebar_reports),
            ("categories", "⊞", "Categories", self.open_sidebar_categories),
        ]

        for route, icon, label, command in menu_items:
            self._add_nav_button(route, icon, label, command)

        # Preferences Heading
        ctk.CTkLabel(
            self.sidebar,
            text="PREFERENCES",
            font=font(10, "bold"),
            text_color=theme["sidebar_muted"],
        ).pack(anchor="w", padx=22, pady=(20, 8))

        self._add_nav_button("settings", "⚙", "Settings", self.open_sidebar_settings)

        # Bottom Profile + Logout Area
        bottom_area = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom_area.pack(side="bottom", fill="x", padx=14, pady=(10, 18))

        ctk.CTkFrame(
            bottom_area,
            height=1,
            fg_color=theme["sidebar_border"],
        ).pack(fill="x", padx=6, pady=(0, 12))

        # 7. User Profile Card (clickable -> Settings / Profile)
        profile_card = ctk.CTkFrame(
            bottom_area,
            fg_color=theme["sidebar_card"],
            corner_radius=12,
            cursor="hand2",
        )
        profile_card.pack(fill="x", pady=(0, 10))
        profile_card.bind("<Button-1>", lambda _e: self.open_sidebar_settings())

        user_name = (self.current_user or {}).get("full_name", "User")
        user_email = (self.current_user or {}).get("email", "")

        self.profile_initials_label = ctk.CTkLabel(
            profile_card,
            text=get_initials(user_name),
            width=38,
            height=38,
            corner_radius=19,
            fg_color=theme["primary"],
            text_color="#FFFFFF",
            font=font(13, "bold"),
        )
        self.profile_initials_label.pack(side="left", padx=(12, 10), pady=10)
        self.profile_initials_label.bind("<Button-1>", lambda _e: self.open_sidebar_settings())

        profile_meta = ctk.CTkFrame(profile_card, fg_color="transparent")
        profile_meta.pack(side="left", fill="x", expand=True, padx=(0, 10), pady=10)
        profile_meta.bind("<Button-1>", lambda _e: self.open_sidebar_settings())

        self.profile_name_label = ctk.CTkLabel(
            profile_meta,
            text=user_name,
            font=font(13, "bold"),
            text_color="#FFFFFF",
            anchor="w",
        )
        self.profile_name_label.pack(fill="x")
        self.profile_name_label.bind("<Button-1>", lambda _e: self.open_sidebar_settings())

        self.profile_email_label = ctk.CTkLabel(
            profile_meta,
            text=user_email,
            font=font(11),
            text_color=theme["sidebar_muted"],
            anchor="w",
        )
        self.profile_email_label.pack(fill="x")
        self.profile_email_label.bind("<Button-1>", lambda _e: self.open_sidebar_settings())

        # 8. Logout Button
        ctk.CTkButton(
            bottom_area,
            text="  ⎋   Logout",
            height=42,
            corner_radius=10,
            anchor="w",
            fg_color="transparent",
            hover_color="#7F1D1D",
            text_color="#FCA5A5",
            font=font(13, "bold"),
            command=self.logout,
        ).pack(fill="x")

        self._refresh_profile_widget()

    def _add_nav_button(self, route, icon, label, command):
        theme = get_theme()
        btn = ctk.CTkButton(
            self.sidebar,
            text=f"  {icon}   {label}",
            height=44,
            corner_radius=10,
            anchor="w",
            fg_color="transparent",
            hover_color=theme["sidebar_hover"],
            text_color=theme["sidebar_text"],
            font=font(13),
            command=command,
        )
        btn.pack(fill="x", padx=14, pady=3)
        self.nav_buttons[route] = btn

    def set_active_nav(self, route):
        self.active_route = route
        theme = get_theme()
        for key, btn in self.nav_buttons.items():
            if key == route:
                btn.configure(
                    fg_color=theme["sidebar_active"],
                    hover_color=theme["sidebar_active_hover"],
                    text_color="#FFFFFF",
                    font=font(13, "bold"),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    hover_color=theme["sidebar_hover"],
                    text_color=theme["sidebar_text"],
                    font=font(13),
                )

    def _refresh_profile_widget(self):
        if not self.current_user:
            return
        name = self.current_user.get("full_name", "User")
        email = self.current_user.get("email", "")
        if self.profile_initials_label:
            self.profile_initials_label.configure(text=get_initials(name))
        if self.profile_name_label:
            self.profile_name_label.configure(text=name)
        if self.profile_email_label:
            self.profile_email_label.configure(text=email)

    # =================================
    # AUTH ROUTES
    # =================================

    def show_login(self):
        self.current_user = None
        self.active_route = None
        self._clear_root()
        theme = get_theme()
        self.configure(fg_color=theme["bg"])

        login_frame = LoginFrame(
            self.root_container,
            on_login_success=self.show_dashboard,
            on_register=self.show_register,
        )
        login_frame.pack(fill="both", expand=True)

    def show_register(self):
        self.current_user = None
        self.active_route = None
        self._clear_root()
        theme = get_theme()
        self.configure(fg_color=theme["bg"])

        register_frame = RegisterFrame(
            self.root_container,
            on_register_success=self.show_login,
            on_login=self.show_login,
        )
        register_frame.pack(fill="both", expand=True)

    def logout(self):
        self.show_login()

    # =================================
    # WORKSPACE ROUTES
    # =================================

    def show_dashboard(self, user):
        self.current_user = user
        self._ensure_workspace_shell()
        self._refresh_profile_widget()
        self.clear_content()
        self.set_active_nav("dashboard")

        dashboard = DashboardFrame(
            master=self.content,
            user=user,
            on_logout=self.logout,
            on_transactions=lambda: self.show_transactions(user),
            on_budgets=lambda: self.show_budgets(user),
        )
        dashboard.pack(fill="both", expand=True)

    def show_transactions(self, user):
        self.current_user = user
        self._ensure_workspace_shell()
        self._refresh_profile_widget()
        self.clear_content()
        self.set_active_nav("transactions")

        transactions = TransactionsFrame(
            master=self.content,
            user=user,
            on_back=None,
        )
        transactions.pack(fill="both", expand=True)

    def show_reports(self, user):
        self.current_user = user
        self._ensure_workspace_shell()
        self._refresh_profile_widget()
        self.clear_content()
        self.set_active_nav("reports")

        reports = ReportsFrame(master=self.content, user=user)
        reports.pack(fill="both", expand=True)

    def show_categories(self, user):
        self.current_user = user
        self._ensure_workspace_shell()
        self._refresh_profile_widget()
        self.clear_content()
        self.set_active_nav("categories")

        categories = CategoriesFrame(master=self.content, user=user)
        categories.pack(fill="both", expand=True)

    def show_budgets(self, user):
        self.current_user = user
        self._ensure_workspace_shell()
        self._refresh_profile_widget()
        self.clear_content()
        self.set_active_nav("budgets")

        budgets = BudgetsFrame(master=self.content, user=user)
        budgets.pack(fill="both", expand=True)

    def show_settings(self, user):
        self.current_user = user
        self._ensure_workspace_shell()
        self._refresh_profile_widget()
        self.clear_content()
        self.set_active_nav("settings")

        settings = SettingsFrame(
            master=self.content,
            user=user,
            on_theme_change=self.apply_theme,
            on_profile_updated=self.update_current_user_name,
        )
        settings.pack(fill="both", expand=True)

    def update_current_user_name(self, new_name):
        if self.current_user:
            self.current_user["full_name"] = new_name
            self._refresh_profile_widget()

    def apply_theme(self, mode):
        save_theme_preference(mode)
        set_theme_mode(mode)
        if self.current_user:
            route = self.active_route or "settings"
            self._clear_root()
            self._ensure_workspace_shell()
            route_map = {
                "dashboard": self.show_dashboard,
                "transactions": self.show_transactions,
                "budgets": self.show_budgets,
                "reports": self.show_reports,
                "categories": self.show_categories,
                "settings": self.show_settings,
            }
            route_map.get(route, self.show_dashboard)(self.current_user)
        else:
            self.show_login()

    # =================================
    # SIDEBAR HANDLERS
    # =================================

    def open_sidebar_dashboard(self):
        if self.current_user:
            self.show_dashboard(self.current_user)
        else:
            self.show_login()

    def open_sidebar_transactions(self):
        if self.current_user:
            self.show_transactions(self.current_user)
        else:
            self.show_login()

    def open_sidebar_reports(self):
        if self.current_user:
            self.show_reports(self.current_user)
        else:
            self.show_login()

    def open_sidebar_categories(self):
        if self.current_user:
            self.show_categories(self.current_user)
        else:
            self.show_login()

    def open_sidebar_budgets(self):
        if self.current_user:
            self.show_budgets(self.current_user)
        else:
            self.show_login()

    def open_sidebar_settings(self):
        if self.current_user:
            self.show_settings(self.current_user)
        else:
            self.show_login()


# =================================
# APPLICATION START
# =================================

if __name__ == "__main__":
    app = ExpenseFlowApp()
    app.mainloop()
