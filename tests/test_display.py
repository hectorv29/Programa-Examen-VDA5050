"""Comprobaciones de geometría y dibujo sin abrir ventanas ni iniciar MQTT."""
import ctypes
import socket
import unittest
from unittest.mock import Mock, patch

import main
from map_view import MapView


class DisplayTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(socket, 'socket', side_effect=AssertionError('Red bloqueada')))

    def test_before_tk(self):
        calls = []
        with patch.object(main.sys, 'platform', 'win32'), patch.object(ctypes, 'windll', create=True), \
                patch.object(main, 'enable_dpi', side_effect=lambda _: calls.append('dpi')), \
                patch.object(main.tk, 'Tk', side_effect=lambda: calls.append('tk')):
            main.create_root()
        self.assertEqual(calls, ['dpi', 'tk'])

    def test_per_monitor_v2(self):
        windows = Mock()
        main.enable_dpi(windows)
        context = windows.user32.SetProcessDpiAwarenessContext.call_args.args[0]
        self.assertEqual(context.value, ctypes.c_void_p(-4).value)
        windows.shcore.SetProcessDpiAwareness.assert_not_called()

    def test_existing_policy_is_respected(self):
        windows = Mock()
        windows.user32.SetProcessDpiAwarenessContext.return_value = 0
        windows.kernel32.GetLastError.return_value = 5
        main.enable_dpi(windows)
        windows.shcore.SetProcessDpiAwareness.assert_not_called()
        windows.user32.SetProcessDPIAware.assert_not_called()

    def test_older_windows(self):
        windows = Mock()
        del windows.user32.SetProcessDpiAwarenessContext
        main.enable_dpi(windows)
        windows.shcore.SetProcessDpiAwareness.assert_called_once_with(1)
        windows.shcore.SetProcessDpiAwareness.side_effect = OSError
        main.enable_dpi(windows)
        windows.user32.SetProcessDPIAware.assert_called_once_with()

    def test_other_platforms(self):
        with patch.object(main.sys, 'platform', 'linux'), patch.object(main, 'enable_dpi') as enable, \
                patch.object(main.tk, 'Tk') as tk:
            self.assertIs(main.create_root(), tk.return_value)
            enable.assert_not_called()

    def test_full_hd_window(self):
        for scale, height, size, minimum in (
                (1, 1032, '1120x735', (910,710)),
                (1.25, 1020, '1400x919', (1138,888)),
                (1.5, 1008, '1680x930', (1365,930))):
            with self.subTest(scale=scale):
                geometry, actual = main.window_layout((0,0,1920,height), scale)
                dimensions, x, y = geometry.split('+')
                w, h = map(int, dimensions.split('x'))
                self.assertEqual(dimensions, size)
                self.assertEqual(actual, minimum)
                self.assertLessEqual(int(x)+w+round(14*scale), 1920)
                self.assertLessEqual(int(y)+h+round(32*scale), height)

    def test_taskbar_and_small_work_area(self):
        geometry, minimum = main.window_layout((48,40,1200,850), 1.25)
        size, x, y = geometry.split('+')
        self.assertEqual(size, '1170x785')
        self.assertGreaterEqual(int(x), 48)
        self.assertGreaterEqual(int(y), 40)
        self.assertEqual(minimum, (1138,785))

    def view(self, scale, mode='2D'):
        view = MapView.__new__(MapView)
        view.center = (0.,0.)
        view.scale, view.dpi_scale, view.mode = 55*scale, scale, mode
        view.winfo_width = lambda: 800
        view.winfo_height = lambda: 500
        view.redraw = Mock()
        return view

    def test_zoom_bounds_scale_once(self):
        for scale in (1,1.25,1.5):
            view = self.view(scale)
            view.zoom(100)
            self.assertEqual(view.scale, 220*scale)
            view.zoom(.001)
            self.assertEqual(view.scale, 12*scale)

    def test_projection_preserves_metres(self):
        for mode in ('2D','3D'):
            for scale in (1,1.25,1.5):
                view = self.view(scale, mode)
                self.assertEqual(view.project(0,0), (400,250))
                x,y = view.project(1,0)
                self.assertAlmostEqual((x-400)/scale, 55 if mode=='2D' else .7071*55)
                self.assertAlmostEqual((250-y)/scale, 0 if mode=='2D' else .46*55)

    def test_robot_native_coordinates(self):
        for mode in ('2D','3D'):
            view = self.view(1.25,mode)
            view.pose = dict(x=0,y=0,theta=.3)
            view.create_polygon, view.create_line, view.create_text = Mock(), Mock(), Mock()
            view.robot()
            self.assertGreaterEqual(view.create_polygon.call_count, 3 if mode=='2D' else 25)
            for draw in (view.create_polygon, view.create_line, view.create_text):
                self.assertTrue(draw.called)
                for call in draw.call_args_list:
                    self.assertTrue(all(isinstance(n,int) for n in call.args))
