"""Unit and widget tests for smooth 60fps trackpad & MouseWheel scrolling."""

import time
import types
import unittest
import customtkinter as ctk

from views.scroll_fix import enable_touchpad_scrolling, unpack_touchpad_deltas


def _pack_deltas(dx, dy):
    return ((dx & 0xFFFF) << 16) | (dy & 0xFFFF)


class TestScrollFix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        enable_touchpad_scrolling()
        cls.root = ctk.CTk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def _drain_scroll_frames(self, max_ms=150):
        deadline = time.monotonic() + (max_ms / 1000.0)
        while time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)

    def test_unpack_touchpad_deltas(self):
        self.assertEqual(unpack_touchpad_deltas(_pack_deltas(0, -18)), (0, -18))
        self.assertEqual(unpack_touchpad_deltas(_pack_deltas(12, 24)), (12, 24))
        self.assertEqual(unpack_touchpad_deltas(_pack_deltas(-7, -3)), (-7, -3))

    def test_touchpad_and_small_mousewheel_scroll_scrollable_frame(self):
        frame = ctk.CTkScrollableFrame(self.root, width=300, height=150)
        frame.pack()
        children = []
        for i in range(30):
            lbl = ctk.CTkLabel(frame, text=f"Row {i}")
            lbl.pack(pady=6)
            children.append(lbl)

        self.root.update_idletasks()
        self.root.update()

        y_start = frame._parent_canvas.yview()[0]
        self.assertEqual(y_start, 0.0)

        # Simulate Tk 9.0 <TouchpadScroll> burst (coalesced + smoothed at 60fps)
        for _ in range(3):
            tp_event = types.SimpleNamespace(widget=children[0], delta=_pack_deltas(0, -20))
            frame._touchpad_scroll_all(tp_event)
        self._drain_scroll_frames(120)

        y_after_tp = frame._parent_canvas.yview()[0]
        self.assertGreater(y_after_tp, y_start)

        # Simulate small sub-notch <MouseWheel> events (delta=-2)
        for _ in range(5):
            mw_event = types.SimpleNamespace(widget=children[1], delta=-2)
            frame._mouse_wheel_all(mw_event)
        self._drain_scroll_frames(120)

        y_after_mw = frame._parent_canvas.yview()[0]
        self.assertGreater(y_after_mw, y_after_tp)

        frame.destroy()


if __name__ == "__main__":
    unittest.main()
