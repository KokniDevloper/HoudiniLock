from __future__ import annotations

from collections.abc import Callable, Iterable
import tkinter as tk
from tkinter import ttk
from datetime import date
from pathlib import Path
import sys
import webbrowser

from core.generator import GeneratorConfig, generate_password, has_selected_character_set
from ui.widgets import (
    MONO_FONT,
    UI_FONT,
    ModernSlider,
    RoundedButton,
    RoundedCard,
    RoundedEntry,
    draw_rounded_box,
)

GITHUB_REPO_URL = "https://github.com/KokniDevloper/HoudiniLock"

PALETTE = {
    "dark": {
        "bg": "#090D16",
        "header": "#0E1422",
        "panel": "#111827",
        "card": "#162033",
        "elevated": "#1E2B45",
        "border": "#26344F",
        "focus": "#6366F1",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "primary": "#6366F1",
        "primary_hover": "#4F46E5",
        "on_primary": "#FFFFFF",
        "error": "#F87171",
        "error_hover": "#3A161B",
        "scroll_trough": "#0E1422",
        "scroll_thumb": "#2A3957",
        "scroll_thumb_hover": "#3B4F78",
    },
    "light": {
        "bg": "#F8FAFC",
        "header": "#FFFFFF",
        "panel": "#FFFFFF",
        "card": "#F1F5F9",
        "elevated": "#E2E8F0",
        "border": "#CBD5E1",
        "focus": "#4F46E5",
        "text": "#0F172A",
        "muted": "#475569",
        "primary": "#4F46E5",
        "primary_hover": "#4338CA",
        "on_primary": "#FFFFFF",
        "error": "#DC2626",
        "error_hover": "#FEE2E2",
        "scroll_trough": "#F1F5F9",
        "scroll_thumb": "#CBD5E1",
        "scroll_thumb_hover": "#94A3B8",
    },
}

VaultRecord = dict[str, str]
OnGenerateCallback = Callable[[GeneratorConfig], str]
OnSaveCallback = Callable[[VaultRecord], VaultRecord]
OnDeleteCallback = Callable[[list[VaultRecord]], None]
OnCopyCallback = Callable[[VaultRecord], str]


def _normalize_record(raw: dict) -> dict:
    return {
        "id": str(raw.get("id", "")).strip(),
        "website": str(raw.get("website", "")).strip(),
        "username": str(raw.get("username", "")).strip(),
        "password": str(raw.get("password", "")),
        "updated": str(raw.get("updated", "")).strip(),
        "selected": tk.BooleanVar(value=False),
    }


def _to_record_dict(row: dict) -> VaultRecord:
    return {
        "id": str(row.get("id", "")),
        "website": str(row.get("website", "")),
        "username": str(row.get("username", "")),
        "password": str(row.get("password", "")),
        "updated": str(row.get("updated", "")),
    }


class HoudiniLockApp(tk.Tk):
    def __init__(
        self,
        auth_status: str = "Authenticated with Windows Hello.",
        saved_entries: Iterable[dict] | None = None,
        on_generate: OnGenerateCallback | None = None,
        on_save: OnSaveCallback | None = None,
        on_delete: OnDeleteCallback | None = None,
        on_copy: OnCopyCallback | None = None,
    ) -> None:
        super().__init__()
        resource_root = Path(
            getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)
        )
        try:
            self.iconbitmap(
                default=str(resource_root / "assets" / "houdinilock.ico")
            )
        except (OSError, tk.TclError):
            pass

        self._clipboard_clear_after_id: str | None = None
        self._last_copied_secret: str | None = None
        self.auth_status = auth_status
        self.on_generate = on_generate
        self.on_save = on_save
        self.on_delete = on_delete
        self.on_copy = on_copy
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.mode = "dark"
        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        self.entries: list[dict] = [
            _normalize_record(item) for item in (saved_entries or ())
        ]

        self.title("HoudiniLock — Password Generator & Vault")
        self.minsize(960, 660)
        self.state("zoomed")

        self._build_layout()
        self._apply_theme()
        self._render_vault_rows()
        self._bind_mousewheel()
        self.after(50, self.pw_entry.focus_set)

    def _c(self, key: str) -> str:
        return PALETTE[self.mode][key]

    def _set_status(self, message: str) -> None:
        self.status_label.configure(text=message)

    def _on_close(self) -> None:
        if self._clipboard_clear_after_id is not None:
            self.after_cancel(self._clipboard_clear_after_id)
            self._clipboard_clear_after_id = None
        self._last_copied_secret = None
        self.destroy()

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_sticky_header()
        self._build_scrollable_page()
        self._build_status_bar()

    def _build_sticky_header(self) -> None:
        header = ttk.Frame(self, style="Header.TFrame", padding=(18, 10))
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        ttk.Label(header, text="HoudiniLock", style="Brand.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            header,
            text=f"•  {self.auth_status}",
            style="HeaderMuted.TLabel",
        ).grid(row=0, column=1, padx=12, sticky="w")

        self.theme_btn = RoundedButton(
            header,
            text="☀ Light",
            command=self._toggle_theme,
            bg_parent=self._c("header"),
            fill=self._c("elevated"),
            hover_fill=self._c("card"),
            fg=self._c("text"),
            outline=self._c("border"),
            radius=8,
            width=92,
            height=32,
        )
        self.theme_btn.grid(row=0, column=3, padx=(8, 0), sticky="e")

        self.github_button = tk.Canvas(
            header,
            width=92,
            height=32,
            highlightthickness=0,
            bd=0,
            bg=self._c("header"),
            cursor="hand2",
        )
        self.github_button.grid(row=0, column=2, sticky="e")
        self.github_button.bind("<Enter>", lambda *_: self._draw_github_button(True))
        self.github_button.bind("<Leave>", lambda *_: self._draw_github_button(False))
        self.github_button.bind(
            "<Button-1>", lambda *_: self._open_github_repository()
        )
        self._draw_github_button()

    def _draw_github_button(self, hovered: bool = False) -> None:
        canvas = self.github_button
        canvas.delete("all")
        fill = self._c("card") if hovered else self._c("elevated")
        draw_rounded_box(
            canvas,
            1,
            1,
            91,
            31,
            r=7,
            fill=fill,
            outline=self._c("focus") if hovered else self._c("border"),
            width=1,
        )
        icon_color = self._c("text")
        canvas.create_polygon(
            10, 11, 12, 6, 15, 8, 18, 8, 21, 6, 23, 11,
            25, 13, 24, 17, 22, 19, 22, 21, 24, 23, 24, 25,
            20, 25, 20, 22, 16, 22, 16, 25, 12, 25, 12, 23,
            14, 21, 14, 19, 11, 17, 10, 14,
            fill=icon_color,
            outline=icon_color,
        )
        canvas.create_oval(14, 12, 15, 13, fill=fill, outline=fill)
        canvas.create_oval(19, 12, 20, 13, fill=fill, outline=fill)
        canvas.create_text(
            57,
            16,
            text="GitHub",
            fill=self._c("text"),
            font=(UI_FONT, 9, "bold"),
        )

    def _open_github_repository(self) -> None:
        url = GITHUB_REPO_URL.strip()
        if not url or url == "PASTE_GITHUB_REPO_URL_HERE":
            self._set_status("Add the GitHub repository URL in ui/app.py first.")
            return

        try:
            opened = webbrowser.open_new_tab(url)
        except (OSError, webbrowser.Error) as exc:
            self._set_status(f"Could not open the GitHub repository: {exc}")
            return

        if opened:
            self._set_status("Opened the GitHub repository in your browser.")
        else:
            self._set_status("Could not open the GitHub repository in your browser.")

    def _build_scrollable_page(self) -> None:
        shell = ttk.Frame(self, style="App.TFrame")
        shell.grid(row=1, column=0, sticky="nsew")
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self.page_canvas = tk.Canvas(shell, highlightthickness=0, bd=0)
        self.page_scrollbar = ttk.Scrollbar(
            shell,
            orient="vertical",
            style="Slim.Vertical.TScrollbar",
            command=self.page_canvas.yview,
        )
        self.page_content = ttk.Frame(self.page_canvas, style="App.TFrame", padding=18)
        self.page_content.grid_columnconfigure(0, weight=1)

        self.page_content.bind(
            "<Configure>",
            lambda *_: self.page_canvas.configure(scrollregion=self.page_canvas.bbox("all")),
        )
        self.page_window = self.page_canvas.create_window(
            (0, 0), window=self.page_content, anchor="nw"
        )
        self.page_canvas.bind(
            "<Configure>",
            lambda e: self.page_canvas.itemconfigure(self.page_window, width=e.width),
        )
        self.page_canvas.configure(yscrollcommand=self.page_scrollbar.set)

        self.page_canvas.grid(row=0, column=0, sticky="nsew")
        self.page_scrollbar.grid(row=0, column=1, sticky="ns")

        self._build_generator_section(self.page_content)
        self._build_vault_section(self.page_content)

    def _build_generator_section(self, parent: ttk.Frame) -> None:
        self.gen_card = RoundedCard(
            parent,
            bg_parent=self._c("bg"),
            fill=self._c("panel"),
            outline=self._c("border"),
            radius=12,
            padding=(18, 18),
        )
        self.gen_card.grid(row=0, column=0, pady=(0, 18), sticky="ew")
        self.gen_card.body.grid_columnconfigure(0, weight=7)
        self.gen_card.body.grid_columnconfigure(1, weight=5)

        left = ttk.Frame(self.gen_card.body, style="Card.TFrame")
        left.grid(row=0, column=0, padx=(0, 18), sticky="nsew")
        left.grid_columnconfigure(0, weight=1)

        self.pw_subcard = RoundedCard(
            left,
            bg_parent=self._c("panel"),
            fill=self._c("card"),
            outline=self._c("border"),
            radius=10,
            padding=(12, 12),
        )
        self.pw_subcard.grid(row=0, column=0, pady=(0, 14), sticky="ew")
        self.pw_subcard.body.grid_columnconfigure(0, weight=1)

        ttk.Label(self.pw_subcard.body, text="Password", style="FieldLabel.TLabel").grid(
            row=0, column=0, columnspan=4, pady=(0, 6), sticky="w"
        )

        self.pw_var = tk.StringVar(value="")
        self.pw_entry = RoundedEntry(
            self.pw_subcard.body,
            textvariable=self.pw_var,
            bg_parent=self._c("card"),
            field_bg=self._c("panel"),
            fg=self._c("text"),
            border=self._c("border"),
            focus_color=self._c("focus"),
            radius=8,
            height=36,
            font=(MONO_FONT, 11),
        )
        self.pw_entry.grid(row=1, column=0, padx=(0, 8), sticky="ew")

        self.btn_toggle_mask = RoundedButton(
            self.pw_subcard.body,
            text="Hide",
            command=self._toggle_password_mask,
            bg_parent=self._c("card"),
            fill=self._c("elevated"),
            hover_fill=self._c("panel"),
            fg=self._c("text"),
            outline=self._c("border"),
            radius=8,
            width=66,
            height=36,
        )
        self.btn_toggle_mask.grid(row=1, column=1, padx=(0, 6))

        self.btn_copy_pw = RoundedButton(
            self.pw_subcard.body,
            text="Copy",
            command=lambda: self._copy_text(self.pw_var.get(), self.btn_copy_pw),
            bg_parent=self._c("card"),
            fill=self._c("elevated"),
            hover_fill=self._c("panel"),
            fg=self._c("text"),
            outline=self._c("border"),
            radius=8,
            width=70,
            height=36,
        )
        self.btn_copy_pw.grid(row=1, column=2, padx=(0, 6))

        self.btn_generate = RoundedButton(
            self.pw_subcard.body,
            text="Generate Password",
            command=self._generate_password,
            bg_parent=self._c("card"),
            fill=self._c("primary"),
            hover_fill=self._c("primary_hover"),
            fg=self._c("on_primary"),
            outline=self._c("primary"),
            radius=8,
            width=148,
            height=36,
        )
        self.btn_generate.grid(row=1, column=3)

        slider_header = ttk.Frame(left, style="Card.TFrame")
        slider_header.grid(row=1, column=0, pady=(0, 4), sticky="ew")
        slider_header.grid_columnconfigure(0, weight=1)

        ttk.Label(slider_header, text="Password Length", style="FieldLabel.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        self.length_readout = ttk.Label(
            slider_header,
            text="16 characters",
            style="PrimaryMono.TLabel",
        )
        self.length_readout.grid(row=0, column=1, sticky="e")

        self.length_slider = ModernSlider(
            left,
            from_=8,
            to=64,
            value=16,
            command=self._on_length_change,
            bg=self._c("panel"),
            track_bg=self._c("border"),
            fill_color=self._c("primary"),
            thumb_color=self._c("text"),
            height=24,
        )
        self.length_slider.grid(row=2, column=0, pady=(0, 12), sticky="ew")

        ttk.Label(left, text="Character Options", style="FieldLabel.TLabel").grid(
            row=3, column=0, pady=(0, 6), sticky="w"
        )

        opts = ttk.Frame(left, style="Card.TFrame")
        opts.grid(row=4, column=0, sticky="ew")

        self.var_upper = tk.BooleanVar(value=True)
        self.var_lower = tk.BooleanVar(value=True)
        self.var_numbers = tk.BooleanVar(value=True)
        self.var_symbols = tk.BooleanVar(value=True)

        for col, (text, var) in enumerate(
            [
                ("Uppercase (A-Z)", self.var_upper),
                ("Lowercase (a-z)", self.var_lower),
                ("Numbers (0-9)", self.var_numbers),
                ("Symbols (!@#$)", self.var_symbols),
            ]
        ):
            ttk.Checkbutton(
                opts,
                text=text,
                variable=var,
                style="Option.TCheckbutton",
            ).grid(row=0, column=col, padx=(0, 14), sticky="w")

        right = ttk.Frame(self.gen_card.body, style="Card.TFrame")
        right.grid(row=0, column=1, padx=(18, 0), sticky="nsew")
        right.grid_columnconfigure(0, weight=1)

        ttk.Label(right, text="Account / Website", style="FieldLabel.TLabel").grid(
            row=0, column=0, pady=(0, 4), sticky="w"
        )
        self.acc_entry = RoundedEntry(
            right,
            bg_parent=self._c("panel"),
            field_bg=self._c("card"),
            fg=self._c("text"),
            border=self._c("border"),
            focus_color=self._c("focus"),
            radius=8,
            height=36,
        )
        self.acc_entry.grid(row=1, column=0, pady=(0, 12), sticky="ew")

        ttk.Label(right, text="Username / Email", style="FieldLabel.TLabel").grid(
            row=2, column=0, pady=(0, 4), sticky="w"
        )
        self.user_entry = RoundedEntry(
            right,
            bg_parent=self._c("panel"),
            field_bg=self._c("card"),
            fg=self._c("text"),
            border=self._c("border"),
            focus_color=self._c("focus"),
            radius=8,
            height=36,
        )
        self.user_entry.grid(row=3, column=0, pady=(0, 16), sticky="ew")

        self.btn_save = RoundedButton(
            right,
            text="Save Password",
            command=self._save_password,
            bg_parent=self._c("panel"),
            fill=self._c("elevated"),
            hover_fill=self._c("card"),
            fg=self._c("text"),
            outline=self._c("border"),
            radius=8,
            width=140,
            height=36,
            font=(UI_FONT, 10, "bold"),
        )
        self.btn_save.grid(row=4, column=0, sticky="e")

    def _build_vault_section(self, parent: ttk.Frame) -> None:
        self.vault_card = RoundedCard(
            parent,
            bg_parent=self._c("bg"),
            fill=self._c("panel"),
            outline=self._c("border"),
            radius=12,
            padding=(18, 18),
        )
        self.vault_card.grid(row=1, column=0, sticky="ew")
        self.vault_card.body.grid_columnconfigure(0, weight=1)

        toolbar = ttk.Frame(self.vault_card.body, style="Card.TFrame")
        toolbar.grid(row=0, column=0, pady=(0, 14), sticky="ew")
        toolbar.grid_columnconfigure(1, weight=1)

        ttk.Label(toolbar, text="Saved Passwords Vault", style="Heading.TLabel").grid(
            row=0, column=0, sticky="w"
        )

        search_group = ttk.Frame(toolbar, style="Card.TFrame")
        search_group.grid(row=0, column=1, padx=(12, 10), sticky="e")

        ttk.Label(search_group, text="Search:", style="Muted.TLabel").grid(
            row=0, column=0, padx=(0, 6), sticky="w"
        )
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._on_search_change())
        self.search_entry = RoundedEntry(
            search_group,
            textvariable=self.search_var,
            bg_parent=self._c("panel"),
            field_bg=self._c("card"),
            fg=self._c("text"),
            border=self._c("border"),
            focus_color=self._c("focus"),
            radius=8,
            height=34,
            width=240,
        )
        self.search_entry.grid(row=0, column=1, sticky="e")

        self.btn_delete = RoundedButton(
            toolbar,
            text="Delete Selected",
            command=self._delete_selected,
            bg_parent=self._c("panel"),
            fill=self._c("card"),
            hover_fill=self._c("error_hover"),
            fg=self._c("error"),
            outline=self._c("error"),
            radius=8,
            width=136,
            height=34,
        )
        self.btn_delete.grid(row=0, column=2, sticky="e")

        self.rows_frame = ttk.Frame(self.vault_card.body, style="TableBox.TFrame", padding=(8, 6))
        self.rows_frame.grid(row=1, column=0, sticky="ew")
        for col, weight in enumerate([0, 2, 3, 2, 1, 1]):
            self.rows_frame.grid_columnconfigure(col, weight=weight)

    def _build_status_bar(self) -> None:
        bar = ttk.Frame(self, style="Header.TFrame", padding=(18, 7))
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)

        self.status_label = ttk.Label(bar, text="", style="HeaderBody.TLabel")
        self.status_label.grid(row=0, column=0, sticky="w")

        ttk.Label(bar, text="Encrypted Vault", style="HeaderMutedMono.TLabel").grid(
            row=0, column=1, sticky="e"
        )

    def _bind_mousewheel(self) -> None:
        self.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event: tk.Event) -> None:
        if event.delta:
            self.page_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _toggle_theme(self) -> None:
        self.mode = "light" if self.mode == "dark" else "dark"
        self.theme_btn.set_text("☾ Dark" if self.mode == "light" else "☀ Light")
        self._apply_theme()
        self._render_vault_rows()

    def _apply_theme(self) -> None:
        c = PALETTE[self.mode]
        self.configure(bg=c["bg"])
        self.page_canvas.configure(bg=c["bg"])

        self.gen_card.configure_palette(c["bg"], c["panel"], c["border"])
        self.pw_subcard.configure_palette(c["panel"], c["card"], c["border"])
        self.vault_card.configure_palette(c["bg"], c["panel"], c["border"])

        for entry in (self.pw_entry, self.acc_entry, self.user_entry, self.search_entry):
            parent_bg = c["card"] if entry is self.pw_entry else c["panel"]
            field_bg = c["panel"] if entry is self.pw_entry else c["card"]
            entry.configure_palette(
                bg_parent=parent_bg,
                field_bg=field_bg,
                fg=c["text"],
                border=c["border"],
                focus_color=c["focus"],
            )

        self.theme_btn.configure_palette(
            bg_parent=c["header"],
            fill=c["elevated"],
            hover_fill=c["card"],
            fg=c["text"],
            outline=c["border"],
        )
        self.github_button.configure(bg=c["header"])
        self._draw_github_button()
        for btn in (self.btn_toggle_mask, self.btn_copy_pw):
            btn.configure_palette(
                bg_parent=c["card"],
                fill=c["elevated"],
                hover_fill=c["panel"],
                fg=c["text"],
                outline=c["border"],
            )
        self.btn_generate.configure_palette(
            bg_parent=c["card"],
            fill=c["primary"],
            hover_fill=c["primary_hover"],
            fg=c["on_primary"],
            outline=c["primary"],
        )
        self.btn_save.configure_palette(
            bg_parent=c["panel"],
            fill=c["elevated"],
            hover_fill=c["card"],
            fg=c["text"],
            outline=c["border"],
        )
        self.btn_delete.configure_palette(
            bg_parent=c["panel"],
            fill=c["card"],
            hover_fill=c["error_hover"],
            fg=c["error"],
            outline=c["error"],
        )

        self.length_slider.configure_palette(
            bg=c["panel"],
            track_bg=c["border"],
            fill_color=c["primary"],
            thumb_color=c["text"],
        )

        self.style.configure("App.TFrame", background=c["bg"])
        self.style.configure("Header.TFrame", background=c["header"])
        self.style.configure("Card.TFrame", background=c["panel"])
        self.style.configure("TableBox.TFrame", background=c["card"])

        self.style.configure(
            "Brand.TLabel",
            background=c["header"],
            foreground=c["text"],
            font=(UI_FONT, 12, "bold"),
        )
        self.style.configure(
            "HeaderMuted.TLabel",
            background=c["header"],
            foreground=c["muted"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "HeaderBody.TLabel",
            background=c["header"],
            foreground=c["text"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "HeaderMutedMono.TLabel",
            background=c["header"],
            foreground=c["muted"],
            font=(MONO_FONT, 10),
        )
        self.style.configure(
            "Heading.TLabel",
            background=c["panel"],
            foreground=c["text"],
            font=(UI_FONT, 11, "bold"),
        )
        self.style.configure(
            "FieldLabel.TLabel",
            background=c["panel"],
            foreground=c["text"],
            font=(UI_FONT, 10, "bold"),
        )
        self.style.configure(
            "Muted.TLabel",
            background=c["panel"],
            foreground=c["muted"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "EmptyState.TLabel",
            background=c["card"],
            foreground=c["muted"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "PrimaryMono.TLabel",
            background=c["panel"],
            foreground=c["primary"],
            font=(MONO_FONT, 10, "bold"),
        )
        self.style.configure(
            "TableHeader.TLabel",
            background=c["card"],
            foreground=c["muted"],
            font=(UI_FONT, 10, "bold"),
        )
        self.style.configure(
            "RowBold.TLabel",
            background=c["card"],
            foreground=c["text"],
            font=(UI_FONT, 10, "bold"),
        )
        self.style.configure(
            "RowText.TLabel",
            background=c["card"],
            foreground=c["text"],
            font=(UI_FONT, 10),
        )
        self.style.configure(
            "RowMono.TLabel",
            background=c["card"],
            foreground=c["muted"],
            font=(MONO_FONT, 10),
        )

        for style_name, bg in [("Option.TCheckbutton", c["panel"]), ("Row.TCheckbutton", c["card"])]:
            self.style.configure(
                style_name,
                background=bg,
                foreground=c["text"],
                font=(UI_FONT, 10),
            )
            self.style.map(
                style_name,
                background=[("active", bg), ("focus", bg)],
                indicatorbackground=[
                    ("active", c["elevated"]),
                    ("selected", c["primary"]),
                ],
                indicatorforeground=[("selected", c["on_primary"])],
            )

        self.style.configure(
            "Slim.Vertical.TScrollbar",
            troughcolor=c["scroll_trough"],
            background=c["scroll_thumb"],
            bordercolor=c["scroll_trough"],
            lightcolor=c["scroll_trough"],
            darkcolor=c["scroll_trough"],
            arrowcolor=c["muted"],
            gripcount=0,
            width=8,
        )
        self.style.map(
            "Slim.Vertical.TScrollbar",
            background=[("active", c["scroll_thumb_hover"])],
        )

        self._update_status_count()

    def _toggle_password_mask(self) -> None:
        is_hidden = self.pw_entry.cget_entry("show") == "*"
        self.pw_entry.configure_entry(show="" if is_hidden else "*")
        self.btn_toggle_mask.set_text("Hide" if is_hidden else "Show")

    def _on_length_change(self, value: int) -> None:
        self.length_readout.configure(text=f"{value} characters")

    def _current_generator_config(self) -> GeneratorConfig:
        return GeneratorConfig(
            length=int(self.length_slider.get()),
            use_uppercase=bool(self.var_upper.get()),
            use_lowercase=bool(self.var_lower.get()),
            use_digits=bool(self.var_numbers.get()),
            use_symbols=bool(self.var_symbols.get()),
        )

    def _generate_password(self) -> None:
        config = self._current_generator_config()
        if not has_selected_character_set(config):
            self._set_status("Select at least one character option to generate a password.")
            return

        try:
            password = (
                self.on_generate(config)
                if callable(self.on_generate)
                else generate_password(config)
            )
        except ValueError as exc:
            self._set_status(str(exc))
            return

        self.pw_var.set(password)
        self._update_status_count()
        self.pw_entry.focus_set()

    def _copy_text(self, value: str, button: RoundedButton) -> None:
        if not value:
            self._set_status("There is no password to copy.")
            return

        try:
            self.clipboard_clear()
            self.clipboard_append(value)
        except tk.TclError as exc:
            self._set_status(f"Could not copy password: {exc}")
            return

        if self._clipboard_clear_after_id is not None:
            self.after_cancel(self._clipboard_clear_after_id)
        self._last_copied_secret = value
        self._clipboard_clear_after_id = self.after(
            20000, self._clear_clipboard_if_unchanged, value
        )
        button.flash_text("Copied")
        self._set_status("Password copied. Clipboard will clear in 20 seconds.")

    def _clear_clipboard_if_unchanged(self, copied_secret: str) -> None:
        self._clipboard_clear_after_id = None
        if self._last_copied_secret != copied_secret:
            return
        self._last_copied_secret = None

        try:
            clipboard_contents = self.clipboard_get()
        except tk.TclError as exc:
            self._set_status(f"Could not verify clipboard contents: {exc}")
            return

        if clipboard_contents != copied_secret:
            return

        try:
            self.clipboard_clear()
        except tk.TclError as exc:
            self._set_status(f"Could not clear the clipboard: {exc}")
            return
        self._set_status("Clipboard cleared after 20 seconds.")

    def _copy_entry_password(self, row: dict, button: RoundedButton) -> None:
        record = _to_record_dict(row)
        secret = record["password"]
        if callable(self.on_copy):
            try:
                resolved = self.on_copy(record)
            except Exception as exc:
                self._set_status(f"Could not retrieve password: {exc}")
                return
            if not isinstance(resolved, str) or not resolved:
                self._set_status("Could not retrieve password: no password was returned.")
                return
            secret = resolved
        self._copy_text(secret, button)

    def _save_password(self) -> None:
        website = self.acc_entry.get().strip()
        username = self.user_entry.get().strip()
        secret = self.pw_var.get().strip()
        if not website or not username or not secret:
            self._set_status("Enter website, username, and password before saving.")
            return

        draft: VaultRecord = {
            "id": "",
            "website": website,
            "username": username,
            "password": secret,
            "updated": date.today().isoformat(),
        }
        if not callable(self.on_save):
            self._set_status("Password saving is unavailable.")
            return

        try:
            persisted = self.on_save(draft)
        except Exception as exc:
            self._set_status(f"Could not save password: {exc}")
            return

        if not isinstance(persisted, dict) or not str(persisted.get("id", "")).strip():
            self._set_status("Could not save password: storage returned no entry ID.")
            return

        self.entries.insert(0, _normalize_record(persisted))
        self.acc_entry.clear_text()
        self.user_entry.clear_text()
        self._render_vault_rows()
        self.btn_save.flash_text("Saved")

    def _delete_selected(self) -> None:
        selected_rows = [row for row in self.entries if row["selected"].get()]
        if not selected_rows:
            return

        if not callable(self.on_delete):
            self._set_status("Password deletion is unavailable.")
            return

        removed_records = [_to_record_dict(row) for row in selected_rows]
        try:
            self.on_delete(removed_records)
        except Exception as exc:
            self._set_status(f"Could not delete passwords: {exc}")
            return

        removed_row_ids = {id(row) for row in selected_rows}
        self.entries = [row for row in self.entries if id(row) not in removed_row_ids]
        self._render_vault_rows()
        noun = "password" if len(removed_records) == 1 else "passwords"
        self._set_status(f"Deleted {len(removed_records)} {noun}.")

    def _on_search_change(self) -> None:
        query = self.search_var.get().strip().lower()
        if query:
            for row in self.entries:
                if (
                    query not in row["website"].lower()
                    and query not in row["username"].lower()
                ):
                    row["selected"].set(False)
        self._render_vault_rows()

    def _render_vault_rows(self) -> None:
        for child in self.rows_frame.winfo_children():
            child.destroy()

        headers = ["", "Website / App", "Username", "Password", "Last Updated", "Action"]
        for col, text in enumerate(headers):
            ttk.Label(self.rows_frame, text=text, style="TableHeader.TLabel").grid(
                row=0, column=col, padx=12, pady=(10, 8), sticky="w" if col < 5 else "e"
            )

        query = self.search_var.get().strip().lower()
        filtered = [
            row
            for row in self.entries
            if not query
            or query in row["website"].lower()
            or query in row["username"].lower()
        ]

        if not filtered:
            msg = (
                "No matching passwords found."
                if query
                else "No saved passwords yet. Add an entry above to populate your vault."
            )
            ttk.Label(self.rows_frame, text=msg, style="EmptyState.TLabel").grid(
                row=1, column=0, columnspan=6, padx=12, pady=24
            )
            self._update_status_count()
            return

        c = PALETTE[self.mode]
        for idx, row in enumerate(filtered, start=1):
            ttk.Checkbutton(
                self.rows_frame,
                variable=row["selected"],
                style="Row.TCheckbutton",
            ).grid(row=idx, column=0, padx=(12, 6), pady=8, sticky="w")

            ttk.Label(self.rows_frame, text=row["website"], style="RowBold.TLabel").grid(
                row=idx, column=1, padx=12, pady=8, sticky="w"
            )
            ttk.Label(self.rows_frame, text=row["username"], style="RowText.TLabel").grid(
                row=idx, column=2, padx=12, pady=8, sticky="w"
            )
            ttk.Label(
                self.rows_frame,
                text="••••••••",
                style="RowMono.TLabel",
            ).grid(row=idx, column=3, padx=12, pady=8, sticky="w")
            ttk.Label(self.rows_frame, text=row["updated"], style="RowMono.TLabel").grid(
                row=idx, column=4, padx=12, pady=8, sticky="w"
            )

            copy_btn = RoundedButton(
                self.rows_frame,
                text="Copy Password",
                command=None,
                bg_parent=c["card"],
                fill=c["elevated"],
                hover_fill=c["panel"],
                fg=c["text"],
                outline=c["border"],
                radius=7,
                width=116,
                height=28,
            )
            copy_btn.set_command(
                lambda r=row, b=copy_btn: self._copy_entry_password(r, b)
            )
            copy_btn.grid(row=idx, column=5, padx=12, pady=8, sticky="e")

        self._update_status_count()

    def _update_status_count(self) -> None:
        total = len(self.entries)
        noun = "entry" if total == 1 else "entries"
        self._set_status(f"Vault Unlocked • {total} {noun} saved")


def launch_app(
    auth_status: str = "Authenticated with Windows Hello.",
    saved_entries: Iterable[dict] | None = None,
    on_generate: OnGenerateCallback | None = None,
    on_save: OnSaveCallback | None = None,
    on_delete: OnDeleteCallback | None = None,
    on_copy: OnCopyCallback | None = None,
) -> None:
    app = HoudiniLockApp(
        auth_status=auth_status,
        saved_entries=saved_entries,
        on_generate=on_generate,
        on_save=on_save,
        on_delete=on_delete,
        on_copy=on_copy,
    )
    app.mainloop()