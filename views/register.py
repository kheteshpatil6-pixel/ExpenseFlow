"""Modern Registration view for ExpenseFlow."""

import customtkinter as ctk
from auth.authentication import register_user
from views.theme import get_theme, font


class RegisterFrame(ctk.CTkFrame):
    """Split-screen fintech registration screen."""

    def __init__(self, master, on_register_success, on_login):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.on_register_success = on_register_success
        self.on_login = on_login
        self._redirect_after_id = None

        self.create_widgets()

    def create_widgets(self):
        theme = get_theme()

        self.grid_columnconfigure(0, weight=5)
        self.grid_columnconfigure(1, weight=7)
        self.grid_rowconfigure(0, weight=1)

        # Left Brand Panel
        brand_panel = ctk.CTkFrame(
            self,
            fg_color=theme["secondary"],
            corner_radius=0,
        )
        brand_panel.grid(row=0, column=0, sticky="nsew")

        brand_inner = ctk.CTkFrame(brand_panel, fg_color="transparent")
        brand_inner.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78)

        logo_row = ctk.CTkFrame(brand_inner, fg_color="transparent")
        logo_row.pack(anchor="w", pady=(0, 28))

        ctk.CTkLabel(
            logo_row,
            text="EF",
            width=48,
            height=48,
            corner_radius=14,
            fg_color=theme["primary"],
            text_color="#FFFFFF",
            font=font(20, "bold"),
        ).pack(side="left", padx=(0, 14))

        ctk.CTkLabel(
            logo_row,
            text="ExpenseFlow",
            font=font(26, "bold"),
            text_color="#FFFFFF",
        ).pack(side="left")

        ctk.CTkLabel(
            brand_inner,
            text="Start building smarter\nfinancial habits.",
            font=font(28, "bold"),
            text_color="#FFFFFF",
            justify="left",
        ).pack(anchor="w", pady=(0, 14))

        ctk.CTkLabel(
            brand_inner,
            text=(
                "Create your private ExpenseFlow account.\n"
                "Your data stays securely isolated with bcrypt-hashed credentials."
            ),
            font=font(13),
            text_color="#94A3B8",
            justify="left",
        ).pack(anchor="w")

        # Right Registration Card Panel
        right_panel = ctk.CTkFrame(self, fg_color=theme["bg"], corner_radius=0)
        right_panel.grid(row=0, column=1, sticky="nsew")

        card = ctk.CTkFrame(
            right_panel,
            fg_color=theme["card_bg"],
            corner_radius=20,
            border_width=1,
            border_color=theme["border"],
            width=440,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        self.container = ctk.CTkFrame(card, fg_color="transparent", width=368)
        self.container.pack(padx=36, pady=30, fill="both", expand=True)

        ctk.CTkLabel(
            self.container,
            text="Create Account",
            font=font(25, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.container,
            text="Set up your personal finance workspace in seconds",
            font=font(13),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(3, 18))

        self.create_label("Full Name")
        self.name_entry = self.create_entry("Enter your full name")

        self.create_label("Email Address")
        self.email_entry = self.create_entry("you@example.com")

        self.create_label("Password (min. 8 characters)")
        self.password_entry = self.create_entry("Create a strong password", show="*")

        self.create_label("Confirm Password")
        self.confirm_entry = self.create_entry("Re-enter password", show="*")

        for entry in (
            self.name_entry,
            self.email_entry,
            self.password_entry,
            self.confirm_entry,
        ):
            entry.bind("<Return>", lambda event: self.handle_register())

        self.show_password = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.container,
            text="Show passwords",
            variable=self.show_password,
            command=self.toggle_password,
            font=font(12),
            text_color=theme["muted"],
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            checkbox_width=18,
            checkbox_height=18,
        ).pack(anchor="w", pady=(10, 6))

        self.message_label = ctk.CTkLabel(
            self.container,
            text="",
            font=font(12),
            text_color=theme["danger"],
            wraplength=355,
            justify="left",
        )
        self.message_label.pack(anchor="w", pady=(4, 8))

        ctk.CTkButton(
            self.container,
            text="Create Account",
            height=45,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(14, "bold"),
            command=self.handle_register,
        ).pack(fill="x", pady=(0, 12))

        footer = ctk.CTkFrame(self.container, fg_color="transparent")
        footer.pack(fill="x")

        ctk.CTkLabel(
            footer,
            text="Already have an account?",
            font=font(12),
            text_color=theme["muted"],
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="Sign in",
            fg_color="transparent",
            hover_color=theme["primary_soft"],
            text_color=theme["primary"],
            font=font(12, "bold"),
            width=70,
            height=28,
            command=self.go_to_login,
        ).pack(side="left", padx=(4, 0))

    def create_label(self, text):
        theme = get_theme()
        ctk.CTkLabel(
            self.container,
            text=text,
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(8, 4))

    def create_entry(self, placeholder, show=None):
        theme = get_theme()
        entry = ctk.CTkEntry(
            self.container,
            placeholder_text=placeholder,
            width=368,
            height=40,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
            show=show,
        )
        entry.pack(fill="x")
        return entry

    def toggle_password(self):
        show_char = "" if self.show_password.get() else "*"
        self.password_entry.configure(show=show_char)
        self.confirm_entry.configure(show=show_char)

    def handle_register(self):
        theme = get_theme()
        full_name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        confirm_password = self.confirm_entry.get()

        if not all([full_name, email, password, confirm_password]):
            self.show_message("Please fill all fields!", theme["danger"])
            return

        if password != confirm_password:
            self.show_message("Passwords do not match!", theme["danger"])
            return

        success, message = register_user(full_name, email, password)

        if success:
            self.show_message(f"{message} Redirecting to sign in...", theme["success"])
            self.cancel_pending_redirect()
            self._redirect_after_id = self.after(1200, self._complete_registration_redirect)
        else:
            self.show_message(message, theme["danger"])

    def cancel_pending_redirect(self):
        if self._redirect_after_id is not None:
            try:
                self.after_cancel(self._redirect_after_id)
            except Exception:
                pass
            self._redirect_after_id = None

    def _complete_registration_redirect(self):
        self._redirect_after_id = None
        if self.winfo_exists():
            self.on_register_success()

    def go_to_login(self):
        self.cancel_pending_redirect()
        self.on_login()

    def destroy(self):
        self.cancel_pending_redirect()
        super().destroy()

    def show_message(self, message, color):
        self.message_label.configure(text=message, text_color=color)
