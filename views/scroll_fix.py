"""Smooth 60fps coalesced Trackpad (<TouchpadScroll> in Tk 9.0) & MouseWheel support."""

import sys
import tkinter
import customtkinter as ctk
from customtkinter.windows.widgets.ctk_scrollbar import CTkScrollbar
from customtkinter.windows.widgets.ctk_slider import CTkSlider
from customtkinter.windows.widgets.ctk_textbox import CTkTextbox

_PATCH_APPLIED = False
_INSTALLED_ROOTS = set()
_FRAME_MS = 16  # ~60 FPS coalescing interval
_EASE_FACTOR = 0.45


def unpack_touchpad_deltas(packed_delta):
    """Unpack Tk 9.0 <TouchpadScroll> packed 32-bit delta into signed (delta_x, delta_y)."""
    raw = int(packed_delta)
    low_x = (raw >> 16) & 0xFFFF
    low_y = raw & 0xFFFF
    delta_x = low_x if low_x < 0x8000 else low_x - 0x10000
    delta_y = low_y if low_y < 0x8000 else low_y - 0x10000
    return delta_x, delta_y


def _resolve_scroll_target(widget_or_root, event):
    """Return the widget currently under the cursor, falling back to event.widget."""
    try:
        if hasattr(event, "x_root") and hasattr(event, "y_root"):
            under_cursor = widget_or_root.winfo_containing(event.x_root, event.y_root)
            if under_cursor is not None:
                return under_cursor
    except Exception:
        pass
    return getattr(event, "widget", None)


def _find_scrollable_frame(target, want_horizontal=False):
    """Walk up from `target` to find the nearest scrollable CTkScrollableFrame."""
    curr = target
    while curr is not None and not isinstance(curr, str):
        if isinstance(curr, (CTkScrollbar, CTkSlider, CTkTextbox)):
            return None

        owner = getattr(curr, "_ef_scrollable_owner", None)
        candidate = owner if owner is not None else (
            curr if isinstance(curr, ctk.CTkScrollableFrame) else None
        )

        if candidate is not None:
            try:
                if candidate.winfo_exists():
                    canvas = candidate._parent_canvas
                    if want_horizontal or candidate._orientation == "horizontal":
                        if canvas.xview() != (0.0, 1.0):
                            return candidate
                    else:
                        if canvas.yview() != (0.0, 1.0):
                            return candidate
            except Exception:
                pass

        curr = getattr(curr, "master", None)
    return None


def _compute_step(pending):
    """Compute a smooth integer pixel step from remaining float scroll distance."""
    if abs(pending) < 0.5:
        return 0
    if abs(pending) <= 1.5:
        return 1 if pending > 0 else -1
    step_float = pending * _EASE_FACTOR
    if abs(step_float) < 1.0:
        return 1 if step_float > 0 else -1
    return int(round(step_float))


def _enqueue_scroll(frame, dx, dy):
    """Coalesce scroll deltas into a single 60fps eased animation loop per frame."""
    try:
        if not frame.winfo_exists():
            return
    except Exception:
        return

    frame._pending_dx = getattr(frame, "_pending_dx", 0.0) + dx
    frame._pending_dy = getattr(frame, "_pending_dy", 0.0) + dy

    if getattr(frame, "_scroll_anim_id", None) is None:
        _step_scroll_animation(frame)


def _step_scroll_animation(frame):
    """Apply one 60fps scroll frame and reschedule while pending distance remains."""
    frame._scroll_anim_id = None
    try:
        if not frame.winfo_exists():
            return
    except Exception:
        return

    canvas = frame._parent_canvas
    pending_x = getattr(frame, "_pending_dx", 0.0)
    pending_y = getattr(frame, "_pending_dy", 0.0)

    # Stop immediately at scroll boundaries to prevent wasted frames
    x_view = canvas.xview()
    if (x_view[0] <= 0.0 and pending_x < 0) or (x_view[1] >= 1.0 and pending_x > 0):
        pending_x = 0.0
    y_view = canvas.yview()
    if (y_view[0] <= 0.0 and pending_y < 0) or (y_view[1] >= 1.0 and pending_y > 0):
        pending_y = 0.0

    step_x = _compute_step(pending_x)
    step_y = _compute_step(pending_y)

    if step_x != 0 and x_view != (0.0, 1.0):
        canvas.xview("scroll", step_x, "units")
        pending_x -= step_x
    elif abs(pending_x) < 0.5:
        pending_x = 0.0

    if step_y != 0 and y_view != (0.0, 1.0):
        canvas.yview("scroll", step_y, "units")
        pending_y -= step_y
    elif abs(pending_y) < 0.5:
        pending_y = 0.0

    frame._pending_dx = pending_x
    frame._pending_dy = pending_y

    if abs(pending_x) >= 0.5 or abs(pending_y) >= 0.5:
        try:
            frame._scroll_anim_id = frame.after(_FRAME_MS, lambda: _step_scroll_animation(frame))
        except Exception:
            frame._scroll_anim_id = None


def _handle_mouse_wheel_event(root, event, specific_frame=None):
    target = _resolve_scroll_target(root, event)
    shift_down = bool(getattr(event, "state", 0) & 0x0001) or (
        specific_frame is not None and getattr(specific_frame, "_shift_pressed", False)
    )
    frame = specific_frame if specific_frame is not None else _find_scrollable_frame(
        target, want_horizontal=shift_down
    )
    if frame is None:
        return
    if specific_frame is not None and not frame._check_if_valid_scroll(target):
        return

    if sys.platform.startswith("win"):
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return
        scroll_amount = -delta / 2.5
        if shift_down or frame._orientation == "horizontal":
            _enqueue_scroll(frame, scroll_amount, 0.0)
        else:
            _enqueue_scroll(frame, 0.0, scroll_amount)
    elif sys.platform == "darwin":
        scroll_amount = -getattr(event, "delta", 0)
        if shift_down or frame._orientation == "horizontal":
            _enqueue_scroll(frame, scroll_amount, 0.0)
        else:
            _enqueue_scroll(frame, 0.0, scroll_amount)
    else:
        step = -30.0 if getattr(event, "num", 0) == 4 else 30.0
        if shift_down or frame._orientation == "horizontal":
            _enqueue_scroll(frame, step, 0.0)
        else:
            _enqueue_scroll(frame, 0.0, step)


def _handle_touchpad_scroll_event(root, event, specific_frame=None):
    target = _resolve_scroll_target(root, event)
    dx, dy = unpack_touchpad_deltas(getattr(event, "delta", 0))
    if dx == 0 and dy == 0:
        return

    shift_down = bool(getattr(event, "state", 0) & 0x0001) or (
        specific_frame is not None and getattr(specific_frame, "_shift_pressed", False)
    )
    want_h = shift_down or (dy == 0 and dx != 0)
    frame = specific_frame if specific_frame is not None else _find_scrollable_frame(
        target, want_horizontal=want_h
    )
    if frame is None:
        return
    if specific_frame is not None and not frame._check_if_valid_scroll(target):
        return

    scale = 1.35
    if frame._orientation == "horizontal":
        primary = dx if dx != 0 else dy
        _enqueue_scroll(frame, -primary * scale, 0.0)
    elif shift_down:
        primary = dx if dx != 0 else dy
        _enqueue_scroll(frame, -primary * scale, 0.0)
    else:
        _enqueue_scroll(frame, -dx * scale, -dy * scale)


def _install_root_dispatcher(widget):
    try:
        root = widget.winfo_toplevel()
    except Exception:
        return
    root_id = str(root)
    if root_id in _INSTALLED_ROOTS:
        return
    _INSTALLED_ROOTS.add(root_id)

    if "linux" in sys.platform:
        root.bind_all("<Button-4>", lambda e, r=root: _handle_mouse_wheel_event(r, e), add=True)
        root.bind_all("<Button-5>", lambda e, r=root: _handle_mouse_wheel_event(r, e), add=True)
    else:
        root.bind_all("<MouseWheel>", lambda e, r=root: _handle_mouse_wheel_event(r, e), add=True)
        try:
            root.bind_all("<TouchpadScroll>", lambda e, r=root: _handle_touchpad_scroll_event(r, e), add=True)
        except tkinter.TclError:
            pass


def _check_if_valid_scroll(self, widget):
    """Determine whether a scroll event over `widget` belongs to this CTkScrollableFrame."""
    if widget is None or isinstance(widget, str):
        return False

    if widget == self._parent_canvas or widget == self._parent_frame:
        return True
    if isinstance(widget, (CTkScrollbar, CTkSlider, CTkTextbox)):
        return False
    if isinstance(widget, ctk.CTkScrollableFrame):
        if widget._parent_canvas == self._parent_canvas:
            return True
        can_scroll_inner = (
            widget._parent_canvas.xview() != (0.0, 1.0)
            if widget._orientation == "horizontal"
            else widget._parent_canvas.yview() != (0.0, 1.0)
        )
        if can_scroll_inner:
            return False

    master = getattr(widget, "master", None)
    if master is not None:
        return self._check_if_valid_scroll(master)
    return False


def _mouse_wheel_all(self, event):
    _handle_mouse_wheel_event(self, event, specific_frame=self)


def _touchpad_scroll_all(self, event):
    _handle_touchpad_scroll_event(self, event, specific_frame=self)


def enable_touchpad_scrolling():
    """Patch CTkScrollableFrame once for smooth 60fps <TouchpadScroll> & <MouseWheel>."""
    global _PATCH_APPLIED
    if _PATCH_APPLIED:
        return
    _PATCH_APPLIED = True

    orig_init = ctk.CTkScrollableFrame.__init__
    orig_destroy = ctk.CTkScrollableFrame.destroy

    def patched_init(self, *args, **kwargs):
        # Prevent CTkScrollableFrame.__init__ from leaking per-instance bind_all wheel callbacks
        # across page switches; a single root-level dispatcher handles all frames cleanly.
        orig_bind_all = tkinter.Misc.bind_all

        def filtered_bind_all(widget_self, sequence=None, func=None, add=None):
            if widget_self is self and sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                return ""
            return orig_bind_all(widget_self, sequence, func, add)

        tkinter.Misc.bind_all = filtered_bind_all
        try:
            orig_init(self, *args, **kwargs)
        finally:
            tkinter.Misc.bind_all = orig_bind_all

        self._pending_dx = 0.0
        self._pending_dy = 0.0
        self._scroll_anim_id = None
        self._parent_frame._ef_scrollable_owner = self
        self._parent_canvas._ef_scrollable_owner = self
        _install_root_dispatcher(self)

    def patched_destroy(self):
        anim_id = getattr(self, "_scroll_anim_id", None)
        if anim_id is not None:
            try:
                self.after_cancel(anim_id)
            except Exception:
                pass
            self._scroll_anim_id = None
        orig_destroy(self)

    ctk.CTkScrollableFrame.__init__ = patched_init
    ctk.CTkScrollableFrame.destroy = patched_destroy
    ctk.CTkScrollableFrame._check_if_valid_scroll = _check_if_valid_scroll
    ctk.CTkScrollableFrame._mouse_wheel_all = _mouse_wheel_all
    ctk.CTkScrollableFrame._touchpad_scroll_all = _touchpad_scroll_all
