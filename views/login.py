"""Modern Login view for ExpenseFlow."""

import customtkinter as ctk
from auth.authentication import login_user
from views.theme import get_theme, font


class LoginFrame(ctk.CTkFrame):
    """Split-screen fintech login screen."""

    def __init__(self, master, on_login_success, on_register):
        theme = get_theme()
        super().__init__(master, fg_color=theme["bg"], corner_radius=0)

        self.on_login_success = on_login_success
        self.on_register = on_register

        self.create_widgets()

    def create_widgets(self):
        theme = get_theme()

        self.grid_columnconfigure(0, weight=5)
        self.grid_columnconfigure(1, weight=7)
        self.grid_rowconfigure(0, weight=1)

        # Left Brand Hero Panel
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
            text="Take complete control\nof your finances.",
            font=font(28, "bold"),
            text_color="#FFFFFF",
            justify="left",
        ).pack(anchor="w", pady=(0, 14))

        ctk.CTkLabel(
            brand_inner,
            text=(
                "Track income, monitor expenses, analyze spending trends,\n"
                "and manage your personal cash flow in one unified desktop suite."
            ),
            font=font(13),
            text_color="#94A3B8",
            justify="left",
        ).pack(anchor="w", pady=(0, 28))

        highlights = [
            ("◈", "Real-time balance & monthly cash-flow insights"),
            ("⇄", "Fast transaction entry, search, and filtering"),
            ("◔", "Visual analytics & export-ready financial reports"),
        ]
        for icon, desc in highlights:
            item = ctk.CTkFrame(
                brand_inner,
                fg_color="#1E293B",
                corner_radius=12,
            )
            item.pack(fill="x", pady=5)

            ctk.CTkLabel(
                item,
                text=icon,
                font=font(15, "bold"),
                text_color="#818CF8",
                width=28,
            ).pack(side="left", padx=(14, 8), pady=12)

            ctk.CTkLabel(
                item,
                text=desc,
                font=font(12),
                text_color="#E2E8F0",
                anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=(0, 12), pady=12)

        # Right Auth Card Panel
        right_panel = ctk.CTkFrame(self, fg_color=theme["bg"], corner_radius=0)
        right_panel.grid(row=0, column=1, sticky="nsew")

        card = ctk.CTkFrame(
            right_panel,
            fg_color=theme["card_bg"],
            corner_radius=20,
            border_width=1,
            border_color=theme["border"],
            width=430,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        self.container = ctk.CTkFrame(card, fg_color="transparent", width=360)
        self.container.pack(padx=38, pady=36, fill="both", expand=True)

        ctk.CTkLabel(
            self.container,
            text="Welcome back",
            font=font(26, "bold"),
            text_color=theme["heading"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.container,
            text="Sign in to access your ExpenseFlow workspace",
            font=font(13),
            text_color=theme["muted"],
        ).pack(anchor="w", pady=(4, 24))

        # Email
        ctk.CTkLabel(
            self.container,
            text="Email Address",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 6))

        self.email_entry = ctk.CTkEntry(
            self.container,
            placeholder_text="you@example.com",
            width=360,
            height=44,
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        self.email_entry.pack(fill="x", pady=(0, 16))

        # Password
        ctk.CTkLabel(
            self.container,
            text="Password",
            font=font(12, "bold"),
            text_color=theme["text"],
        ).pack(anchor="w", pady=(0, 6))

        self.password_entry = ctk.CTkEntry(
            self.container,
            placeholder_text="Enter your password",
            width=360,
            height=44,
            show="*",
            corner_radius=10,
            border_width=1,
            border_color=theme["input_border"],
            fg_color=theme["input_bg"],
            text_color=theme["text"],
            font=font(13),
        )
        self.password_entry.pack(fill="x")

        self.email_entry.bind("<Return>", lambda event: self.handle_login())
        self.password_entry.bind("<Return>", lambda event: self.handle_login())

        # Show Password
        self.show_password = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.container,
            text="Show password",
            variable=self.show_password,
            command=self.toggle_password,
            font=font(12),
            text_color=theme["muted"],
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            checkbox_width=18,
            checkbox_height=18,
        ).pack(anchor="w", pady=(12, 8))

        # Message Label
        self.message_label = ctk.CTkLabel(
            self.container,
            text="",
            text_color=theme["danger"],
            font=font(12),
            wraplength=350,
            justify="left",
        )
        self.message_label.pack(anchor="w", pady=(4, 10))

        # Login Button
        ctk.CTkButton(
            self.container,
            text="Sign In",
            height=46,
            corner_radius=10,
            fg_color=theme["primary"],
            hover_color=theme["primary_hover"],
            text_color="#FFFFFF",
            font=font(14, "bold"),
            command=self.handle_login,
        ).pack(fill="x", pady=(0, 16))

        # Divider + Register link
        footer = ctk.CTkFrame(self.container, fg_color="transparent")
        footer.pack(fill="x")

        ctk.CTkLabel(
            footer,
            text="New to ExpenseFlow?",
            font=font(12),
            text_color=theme["muted"],
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="Create an account",
            fg_color="transparent",
            hover_color=theme["primary_soft"],
            text_color=theme["primary"],
            font=font(12, "bold"),
            width=120,
            height=28,
            command=self.on_register,
        ).pack(side="left", padx=(4, 0))

    def toggle_password(self):
        if self.show_password.get():
            self.password_entry.configure(show="")
        else:
            self.password_entry.configure(show="*")

    def handle_login(self):
        theme = get_theme()
        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        if not email or not password:
            self.message_label.configure(
                text="Please enter both email and password.",
                text_color=theme["danger"],
            )
            return

        success, result = login_user(email, password)

        if success:
            self.message_label.configure(
                text="Login successful!",
                text_color=theme["success"],
            )
            self.on_login_success(result)
        else:
            self.message_label.configure(
                text=result,
                text_color=theme["danger"],
            )
