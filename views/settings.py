"""Settings, User Profile, Password Security, and Theme view for ExpenseFlow."""

import customtkinter as ctk

from config import APP_NAME, APP_VERSION
from auth.authentication import (
    get_user_profile,
    update_user_profile,
    change_user_password,
)
from views.theme import get_theme, get_theme_mode, font, get_initials


class SettingsFrame(ctk.CTkFrame):
    """Settings workspace for profile, password security, theme mode, and app info."""

    def __init__(self, master, user, on_theme_change=None, on_profile_updated=None):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.user = user
        self.on_theme_change = on_theme_change
        self.on_profile_updated = on_profile_updated
        self.profile_data = None

        self._build_ui()
        self._load_profile()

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
        header.pack(fill="x", padx=24, pady=(20, 14))

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", padx=22, pady=16)

        ctk.CTkLabel(
            title_col,
            text="Settings & Profile",
            font=font(24, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="Manage your account details, password security, and theme preferences",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 0))

        # Scrollable 2-Column Body
        body = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        grid_wrap = ctk.CTkFrame(body, fg_color="transparent")
        grid_wrap.pack(fill="x", padx=8)
        grid_wrap.grid_columnconfigure(0, weight=1, uniform="set_col")
        grid_wrap.grid_columnconfigure(1, weight=1, uniform="set_col")

        self._build_profile_card(grid_wrap)
        self._build_password_card(grid_wrap)
        self._build_theme_card(grid_wrap)
        self._build_about_card(grid_wrap)

    def _build_profile_card(self, parent):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 14))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            inner,
            text="User Profile",
            font=font(18, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner,
            text="Your personal ExpenseFlow account information",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 16))

        # Avatar & Summary Banner
        banner = ctk.CTkFrame(inner, fg_color=theme["surface_alt"], corner_radius=12)
        banner.pack(fill="x", pady=(0, 16))

        self.avatar_label = ctk.CTkLabel(
            banner,
            text=get_initials(self.user.get("full_name", "U")),
            width=52,
            height=52,
            corner_radius=26,
            fg_color=theme["primary"],
            text_color="#FFFFFF",
            font=font(18, "bold"),
        )
        self.avatar_label.pack(side="left", padx=(14, 14), pady=14)

        meta = ctk.CTkFrame(banner, fg_color="transparent")
        meta.pack(side="left", fill="x", expand=True, padx=(0, 14), pady=12)

        self.banner_name_label = ctk.CTkLabel(
            meta,
            text=self.user.get("full_name", "User"),
            font=font(16, "bold"),
            text_color=theme["heading"],
            anchor="w",
        )
        self.banner_name_label.pack(fill="x")

        self.banner_email_label = ctk.CTkLabel(
            meta,
            text=self.user.get("email", ""),
            font=font(12),
            text_color=theme["muted"],
            anchor="w",
        )
        self.banner_email_label.pack(fill="x")

        self.member_since_label = ctk.CTkLabel(
            meta,
            text="",
            font=font(11),
            text_color=theme["primary"],
            anchor="w",
        )
        self.member_since_label.pack(fill="x", pady=(2, 0))

        # Editable Full Name
        ctk.CTkLabel(
            inner,
            text="Full Name",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 5))

        self.full_name_entry = ctk.CTkEntry(
            inner,
            height=40,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        self.full_name_entry.insert(0, self.user.get("full_name", ""))
        self.full_name_entry.pack(fill="x", pady=(0, 12))
        self.full_name_entry.bind("<Return>", lambda _e: self.save_profile())

        # Read-only Email display
        ctk.CTkLabel(
            inner,
            text="Email Address",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 5))

        email_display = ctk.CTkEntry(
            inner,
            height=40,
            corner_radius=10,
            border_width=1,
            border_color=theme["border"],
            fg_color=theme["surface_alt"],
            text_color=theme["muted"],
            font=font(13),
        )
        email_display.insert(0, self.user.get("email", ""))
        email_display.configure(state="disabled")
        email_display.pack(fill="x", pady=(0, 10))

        self.profile_status_label = ctk.CTkLabel(
            inner,
            text="",
            font=font(12),
            text_color=theme["danger"],
            wraplength=360,
            justify="left",
        )
        self.profile_status_label.pack(anchor="w", pady=(2, 8))

        ctk.CTkButton(
            inner,
            text="Save Profile",
            height=42,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(13, "bold"),
            command=self.save_profile,
        ).pack(fill="x")

    def _build_password_card(self, parent):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 14))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            inner,
            text="Change Password",
            font=font(18, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner,
            text="Passwords are encrypted with bcrypt before storage",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 14))

        self.current_pw_entry = self._create_pw_field(inner, "Current Password", "Enter current password")
        self.new_pw_entry = self._create_pw_field(inner, "New Password (min. 8 characters)", "Enter new password")
        self.confirm_pw_entry = self._create_pw_field(inner, "Confirm New Password", "Re-enter new password")

        for entry in (self.current_pw_entry, self.new_pw_entry, self.confirm_pw_entry):
            entry.bind("<Return>", lambda _e: self.handle_change_password())

        self.show_pw_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            inner,
            text="Show passwords",
            variable=self.show_pw_var,
            command=self._toggle_passwords,
            font=font(12),
            text_color=theme["muted"],
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            checkbox_width=18,
            checkbox_height=18,
        ).pack(anchor="w", pady=(4, 6))

        self.pw_status_label = ctk.CTkLabel(
            inner,
            text="",
            font=font(12),
            text_color=theme["danger"],
            wraplength=360,
            justify="left",
        )
        self.pw_status_label.pack(anchor="w", pady=(2, 8))

        ctk.CTkButton(
            inner,
            text="Update Password",
            height=42,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(13, "bold"),
            command=self.handle_change_password,
        ).pack(fill="x")

    def _create_pw_field(self, parent, label_text, placeholder):
        theme = get_theme()
        ctk.CTkLabel(
            parent,
            text=label_text,
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(6, 4))

        entry = ctk.CTkEntry(
            parent,
            placeholder_text=placeholder,
            height=38,
            show="*",
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        entry.pack(fill="x", pady=(0, 4))
        return entry

    def _build_theme_card(self, parent):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            inner,
            text="Application Theme",
            font=font(18, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner,
            text="Choose between Light Mode and Dark Mode across all screens and charts",
            font=font(12),
            text_color=theme["muted"],
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(2, 16))

        self.theme_selector = ctk.CTkSegmentedButton(
            inner,
            values=["Light", "Dark"],
            height=42,
            corner_radius=10,
            fg_color=theme["surface_alt"],
            selected_color=theme["primary"],
            selected_hover_color=theme["primary_hover"],
            unselected_color="#64748B",
            unselected_hover_color="#475569",
            text_color="#FFFFFF",
            font=font(13, "bold"),
            command=self._on_select_theme,
        )
        self.theme_selector.set(get_theme_mode())
        self.theme_selector.pack(fill="x", pady=(0, 12))

        mode_hint = (
            "Light Mode is active — crisp high-contrast fintech palette."
            if get_theme_mode() == "Light"
            else "Dark Mode is active — low-glare slate surfaces for comfortable viewing."
        )
        ctk.CTkLabel(
            inner,
            text=mode_hint,
            font=font(12),
            text_color=theme["muted"],
            fg_color=theme["surface_alt"],
            corner_radius=10,
            padx=14,
            pady=12,
            anchor="w",
            justify="left",
        ).pack(fill="x")

    def _build_about_card(self, parent):
        theme = get_theme()
        card = ctk.CTkFrame(
            parent,
            fg_color=theme["card_bg"],
            corner_radius=16,
            border_width=1,
            border_color=theme["border"],
        )
        card.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 8))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            inner,
            text="Application Information",
            font=font(18, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner,
            text="System details and security overview",
            font=font(12),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(2, 14))

        info_rows = [
            ("Application", APP_NAME),
            ("Version", f"v{APP_VERSION}"),
            ("Technology Stack", "Python • CustomTkinter • Matplotlib • MySQL"),
            ("Password Security", "bcrypt salted hashing"),
            ("Data Isolation", "User-scoped parameterized SQL queries"),
        ]
        for label, value in info_rows:
            row = ctk.CTkFrame(inner, fg_color=theme["surface_alt"], corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(
                row,
                text=label,
                font=font(12, "bold"),
                text_color=theme["muted"],
            ).pack(side="left", padx=12, pady=7)
            ctk.CTkLabel(
                row,
                text=value,
                font=font(12, "bold"),
                text_color=theme["text"],
            ).pack(side="right", padx=12, pady=7)

    # =================================
    # HANDLERS
    # =================================

    def _load_profile(self):
        ok, data = get_user_profile(self.user["id"])
        if not ok:
            return
        self.profile_data = data
        created = data.get("created_at")
        if created:
            created_str = created.strftime("%b %Y") if hasattr(created, "strftime") else str(created)[:10]
            self.member_since_label.configure(text=f"Member since {created_str}")

    def _toggle_passwords(self):
        show_char = "" if self.show_pw_var.get() else "*"
        self.current_pw_entry.configure(show=show_char)
        self.new_pw_entry.configure(show=show_char)
        self.confirm_pw_entry.configure(show=show_char)

    def _on_select_theme(self, mode):
        if self.on_theme_change is not None and mode != get_theme_mode():
            self.on_theme_change(mode)

    def save_profile(self):
        theme = get_theme()
        new_name = self.full_name_entry.get()
        ok, result = update_user_profile(self.user["id"], new_name)
        if not ok:
            self.profile_status_label.configure(text=result, text_color=theme["danger"])
            return

        self.user["full_name"] = result
        self.avatar_label.configure(text=get_initials(result))
        self.banner_name_label.configure(text=result)
        self.full_name_entry.delete(0, "end")
        self.full_name_entry.insert(0, result)
        self.profile_status_label.configure(
            text="Profile updated successfully!",
            text_color=theme["success"],
        )

        if self.on_profile_updated is not None:
            self.on_profile_updated(result)

    def handle_change_password(self):
        theme = get_theme()
        current_pw = self.current_pw_entry.get()
        new_pw = self.new_pw_entry.get()
        confirm_pw = self.confirm_pw_entry.get()

        if not current_pw or not new_pw or not confirm_pw:
            self.pw_status_label.configure(
                text="Please fill in all password fields.",
                text_color=theme["danger"],
            )
            return

        if new_pw != confirm_pw:
            self.pw_status_label.configure(
                text="New password and confirmation do not match.",
                text_color=theme["danger"],
            )
            return

        ok, message = change_user_password(self.user["id"], current_pw, new_pw)
        if ok:
            self.current_pw_entry.delete(0, "end")
            self.new_pw_entry.delete(0, "end")
            self.confirm_pw_entry.delete(0, "end")
            self.pw_status_label.configure(text=message, text_color=theme["success"])
        else:
            self.pw_status_label.configure(text=message, text_color=theme["danger"])
