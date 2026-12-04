import tkinter as tk

UI_FONT = "Segoe UI"
MONO_FONT = "Consolas"


def draw_rounded_box(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    r: float = 8,
    fill: str = "",
    outline: str = "",
    width: int = 1,
    tag: str = "shape",
) -> None:
    r = max(1.0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    d = r * 2
    if fill:
        canvas.create_arc(x1, y1, x1 + d, y1 + d, start=90, extent=90, fill=fill, outline="", tags=tag)
        canvas.create_arc(x2 - d, y1, x2, y1 + d, start=0, extent=90, fill=fill, outline="", tags=tag)
        canvas.create_arc(x1, y2 - d, x1 + d, y2, start=180, extent=90, fill=fill, outline="", tags=tag)
        canvas.create_arc(x2 - d, y2 - d, x2, y2, start=270, extent=90, fill=fill, outline="", tags=tag)
        canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="", tags=tag)
        canvas.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline="", tags=tag)

    if outline and width > 0:
        canvas.create_arc(
            x1, y1, x1 + d, y1 + d, start=90, extent=90, style="arc", outline=outline, width=width, tags=tag
        )
        canvas.create_arc(
            x2 - d, y1, x2, y1 + d, start=0, extent=90, style="arc", outline=outline, width=width, tags=tag
        )
        canvas.create_arc(
            x1, y2 - d, x1 + d, y2, start=180, extent=90, style="arc", outline=outline, width=width, tags=tag
        )
        canvas.create_arc(
            x2 - d, y2 - d, x2, y2, start=270, extent=90, style="arc", outline=outline, width=width, tags=tag
        )
        canvas.create_line(x1 + r, y1, x2 - r, y1, fill=outline, width=width, tags=tag)
        canvas.create_line(x1 + r, y2, x2 - r, y2, fill=outline, width=width, tags=tag)
        canvas.create_line(x1, y1 + r, x1, y2 - r, fill=outline, width=width, tags=tag)
        canvas.create_line(x2, y1 + r, x2, y2 - r, fill=outline, width=width, tags=tag)


class RoundedButton(tk.Canvas):
    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command,
        bg_parent: str,
        fill: str,
        hover_fill: str,
        fg: str,
        outline: str = "",
        hover_outline: str = "",
        radius: int = 8,
        width: int = 110,
        height: int = 34,
        font=(UI_FONT, 10, "bold"),
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=bg_parent,
            cursor="hand2",
        )
        self._text = text
        self._default_text = text
        self._command = command
        self._bg_parent = bg_parent
        self._fill = fill
        self._hover_fill = hover_fill
        self._fg = fg
        self._outline = outline or fill
        self._hover_outline = hover_outline or self._outline
        self._radius = radius
        self._width = width
        self._height = height
        self._font = font
        self._hovered = False
        self._after_id: str | None = None

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.redraw()

    def set_command(self, command) -> None:
        self._command = command

    def configure_palette(
        self,
        bg_parent: str,
        fill: str,
        hover_fill: str,
        fg: str,
        outline: str = "",
        hover_outline: str = "",
    ) -> None:
        self._bg_parent = bg_parent
        self._fill = fill
        self._hover_fill = hover_fill
        self._fg = fg
        self._outline = outline or fill
        self._hover_outline = hover_outline or self._outline
        self.configure(bg=bg_parent)
        self.redraw()

    def set_text(self, text: str) -> None:
        self._text = text
        self.redraw()

    def flash_text(self, temp_text: str, delay_ms: int = 1200) -> None:
        if self._after_id:
            self.after_cancel(self._after_id)
        self.set_text(temp_text)
        self._after_id = self.after(delay_ms, lambda: self.set_text(self._default_text))

    def redraw(self) -> None:
        tk.Canvas.delete(self, "all")
        active_fill = self._hover_fill if self._hovered else self._fill
        active_outline = self._hover_outline if self._hovered else self._outline
        draw_rounded_box(
            self,
            1,
            1,
            self._width - 1,
            self._height - 1,
            r=self._radius,
            fill=active_fill,
            outline=active_outline,
            width=1,
        )
        self.create_text(
            self._width / 2,
            self._height / 2,
            text=self._text,
            fill=self._fg,
            font=self._font,
        )

    def _on_enter(self, _event: tk.Event) -> None:
        self._hovered = True
        self.redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hovered = False
        self.redraw()

    def _on_click(self, _event: tk.Event) -> None:
        if callable(self._command):
            self._command()


class RoundedEntry(tk.Canvas):
    def __init__(
        self,
        parent: tk.Misc,
        textvariable: tk.StringVar | None = None,
        bg_parent: str = "#111827",
        field_bg: str = "#162033",
        fg: str = "#F1F5F9",
        border: str = "#26344F",
        focus_color: str = "#6366F1",
        radius: int = 8,
        height: int = 36,
        width: int | None = None,
        font=(UI_FONT, 10),
        show: str = "",
    ) -> None:
        canvas_kwargs = {"height": height, "highlightthickness": 0, "bd": 0, "bg": bg_parent}
        if width is not None:
            canvas_kwargs["width"] = width
        super().__init__(parent, **canvas_kwargs)

        self._bg_parent = bg_parent
        self._field_bg = field_bg
        self._fg = fg
        self._border = border
        self._focus_color = focus_color
        self._radius = radius
        self._height = height
        self._focused = False

        self.entry = tk.Entry(
            self,
            textvariable=textvariable,
            bg=field_bg,
            fg=fg,
            insertbackground=fg,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=font,
            show=show,
        )
        self._win_id = self.create_window(10, height / 2, window=self.entry, anchor="w")

        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Configure>", self._on_configure)
        self.redraw()

    def focus_set(self) -> None:
        self.entry.focus_set()

    def get(self) -> str:
        return self.entry.get()

    def clear_text(self) -> None:
        self.entry.delete(0, "end")

    def configure_entry(self, **kwargs) -> None:
        self.entry.configure(**kwargs)

    def cget_entry(self, key: str):
        return self.entry.cget(key)

    def configure_palette(
        self,
        bg_parent: str,
        field_bg: str,
        fg: str,
        border: str,
        focus_color: str,
    ) -> None:
        self._bg_parent = bg_parent
        self._field_bg = field_bg
        self._fg = fg
        self._border = border
        self._focus_color = focus_color
        self.configure(bg=bg_parent)
        self.entry.configure(bg=field_bg, fg=fg, insertbackground=fg)
        self.redraw()

    def _on_focus_in(self, _event: tk.Event) -> None:
        self._focused = True
        self.redraw()

    def _on_focus_out(self, _event: tk.Event) -> None:
        self._focused = False
        self.redraw()

    def _on_configure(self, event: tk.Event) -> None:
        inner_w = max(20, event.width - 20)
        self.entry.configure(width=1)
        self.coords(self._win_id, 10, self._height / 2)
        self.itemconfigure(self._win_id, width=inner_w)
        self.redraw(width=event.width)

    def redraw(self, width: int | None = None) -> None:
        tk.Canvas.delete(self, "box")
        w = width if width is not None else max(40, self.winfo_width())
        outline = self._focus_color if self._focused else self._border
        draw_rounded_box(
            self,
            1,
            1,
            w - 1,
            self._height - 1,
            r=self._radius,
            fill=self._field_bg,
            outline=outline,
            width=1,
            tag="box",
        )
        self.tag_lower("box")


class ModernSlider(tk.Canvas):
    def __init__(
        self,
        parent: tk.Misc,
        from_: int = 8,
        to: int = 64,
        value: int = 16,
        command=None,
        bg: str = "#111827",
        track_bg: str = "#26344F",
        fill_color: str = "#6366F1",
        thumb_color: str = "#F1F5F9",
        height: int = 24,
    ) -> None:
        super().__init__(
            parent,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=bg,
            cursor="hand2",
        )
        self._min = from_
        self._max = to
        self._value = max(from_, min(to, value))
        self._command = command
        self._track_bg = track_bg
        self._fill_color = fill_color
        self._thumb_color = thumb_color
        self._height = height

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Button-1>", self._update_from_event)
        self.bind("<B1-Motion>", self._update_from_event)
        self.redraw()

    def get(self) -> int:
        return self._value

    def configure_palette(
        self,
        bg: str,
        track_bg: str,
        fill_color: str,
        thumb_color: str,
    ) -> None:
        self._track_bg = track_bg
        self._fill_color = fill_color
        self._thumb_color = thumb_color
        self.configure(bg=bg)
        self.redraw()

    def _update_from_event(self, event: tk.Event) -> None:
        w = max(1, self.winfo_width())
        margin = 10
        usable = max(1, w - 2 * margin)
        ratio = max(0.0, min(1.0, (event.x - margin) / usable))
        new_val = int(round(self._min + ratio * (self._max - self._min)))
        if new_val != self._value:
            self._value = new_val
            self.redraw()
            if callable(self._command):
                self._command(self._value)

    def redraw(self) -> None:
        tk.Canvas.delete(self, "all")
        w = max(40, self.winfo_width())
        margin = 10
        usable = max(1, w - 2 * margin)
        cy = self._height / 2
        bar_h = 6

        ratio = (self._value - self._min) / max(1, (self._max - self._min))
        thumb_x = margin + ratio * usable

        draw_rounded_box(
            self,
            margin,
            cy - bar_h / 2,
            w - margin,
            cy + bar_h / 2,
            r=3,
            fill=self._track_bg,
            outline="",
        )
        if thumb_x > margin:
            draw_rounded_box(
                self,
                margin,
                cy - bar_h / 2,
                thumb_x,
                cy + bar_h / 2,
                r=3,
                fill=self._fill_color,
                outline="",
            )
        r = 7
        self.create_oval(
            thumb_x - r,
            cy - r,
            thumb_x + r,
            cy + r,
            fill=self._thumb_color,
            outline=self._fill_color,
            width=2,
        )


class RoundedCard(tk.Canvas):
    def __init__(
        self,
        parent: tk.Misc,
        bg_parent: str,
        fill: str,
        outline: str,
        radius: int = 12,
        padding: tuple[int, int] = (18, 18),
    ) -> None:
        super().__init__(
            parent,
            highlightthickness=0,
            bd=0,
            bg=bg_parent,
        )
        self._bg_parent = bg_parent
        self._fill = fill
        self._outline = outline
        self._radius = radius
        self._padding = padding

        self.body = tk.Frame(self, bg=fill)
        self._win_id = self.create_window(
            padding[0], padding[1], window=self.body, anchor="nw"
        )

        self.body.bind("<Configure>", self._on_body_configure)
        self.bind("<Configure>", self._on_canvas_configure)

    def configure_palette(self, bg_parent: str, fill: str, outline: str) -> None:
        self._bg_parent = bg_parent
        self._fill = fill
        self._outline = outline
        self.configure(bg=bg_parent)
        self.body.configure(bg=fill)
        self.redraw()

    def _on_body_configure(self, _event: tk.Event) -> None:
        req_w = self.body.winfo_reqwidth() + self._padding[0] * 2
        req_h = self.body.winfo_reqheight() + self._padding[1] * 2
        self.configure(height=max(40, req_h))
        self.redraw(width=max(self.winfo_width(), req_w), height=max(40, req_h))

    def _on_canvas_configure(self, event: tk.Event) -> None:
        inner_w = max(10, event.width - self._padding[0] * 2)
        self.itemconfigure(self._win_id, width=inner_w)
        self.redraw(width=event.width, height=event.height)

    def redraw(self, width: int | None = None, height: int | None = None) -> None:
        tk.Canvas.delete(self, "card_bg")
        w = width if width is not None else self.winfo_width()
        h = height if height is not None else self.winfo_height()
        if w <= 2 or h <= 2:
            return
        draw_rounded_box(
            self,
            1,
            1,
            w - 1,
            h - 1,
            r=self._radius,
            fill=self._fill,
            outline=self._outline,
            width=1,
            tag="card_bg",
        )
        self.tag_lower("card_bg")