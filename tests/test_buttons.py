"""Comportamiento visual de botones V3, sin sockets ni comandos reales."""
import socket
import time
import unittest
from unittest.mock import Mock, patch

from main import App, Config, V3Button, blend


class ButtonTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(socket, 'socket', side_effect=AssertionError('Red bloqueada')))
        self.root = AppRoot()
        self.addCleanup(self.root.destroy)

    def test_blend(self):
        self.assertEqual(blend('#000000','#ffffff',.5),'#808080')

    def test_mouse_release_and_double_click_invoke_once_each(self):
        command = Mock()
        button = V3Button(self.root, 'Probar', command)
        button.pack()
        self.root.update()
        button.event_generate('<Enter>')
        self.settle()
        self.assertEqual(button['background'],button.hover)
        geometry = (button.winfo_reqwidth(),button.winfo_reqheight())
        for _ in range(2):
            button.event_generate('<ButtonPress-1>',x=8,y=8)
            self.root.update()
            self.assertEqual(button['relief'],'sunken')
            self.assertEqual(button['state'],'active')
            button.event_generate('<ButtonRelease-1>',x=8,y=8)
            self.root.update()
        self.root.update()
        self.assertEqual(command.call_count,2)
        self.assertEqual((button.winfo_reqwidth(),button.winfo_reqheight()),geometry)
        button.event_generate('<Leave>')
        self.settle()
        self.assertEqual(button['background'],button.normal)

    def test_release_outside_cancels_and_disabled_stays_disabled(self):
        command = Mock()
        button = V3Button(self.root,'Probar',command)
        button.pack()
        self.root.update()
        button.event_generate('<Enter>')
        button.event_generate('<ButtonPress-1>',x=8,y=8)
        button.event_generate('<Leave>')
        button.event_generate('<ButtonRelease-1>',x=-2,y=-2)
        self.root.update()
        self.assertEqual(command.call_count,0)
        button.set_enabled(False)
        self.assertEqual(button['background'],button.blocked)
        button.event_generate('<Enter>')
        button.event_generate('<ButtonPress-1>',x=8,y=8)
        button.event_generate('<ButtonRelease-1>',x=8,y=8)
        self.assertEqual(command.call_count,0)
        self.assertEqual(button['background'],button.blocked)

    def test_keyboard_repeats_focus_loss_and_lock(self):
        command = Mock()
        button = V3Button(self.root,'Probar',command)
        button.pack()
        self.root.update()
        button.focus_force()
        for _ in range(3):
            button.event_generate('<KeyPress-space>')
            self.root.update()
            self.assertEqual(button['relief'],'sunken')
            button.event_generate('<KeyRelease-space>')
            self.root.update()
        self.root.update()
        self.assertEqual(command.call_count,3)
        button.event_generate('<KeyPress-space>')
        button.set_enabled(False)
        button.event_generate('<KeyRelease-space>')
        self.root.update()
        self.assertEqual(command.call_count,4)
        self.assertEqual(button['state'],'disabled')
        self.assertEqual(button['background'],button.blocked)

    def test_hover_cancelled_by_lock_and_destroy(self):
        button = V3Button(self.root,'Probar',lambda:None)
        button.pack()
        self.root.update()
        button.event_generate('<Enter>')
        self.assertIsNotNone(button.timer)
        button.set_enabled(False)
        self.assertIsNone(button.timer)
        self.assertEqual(button['background'],button.blocked)
        button.destroy()
        self.root.update()

    def settle(self):
        end = time.monotonic()+.14
        while time.monotonic()<end:
            self.root.update()
            time.sleep(.005)


def AppRoot():
    import tkinter as tk
    root = tk.Tk()
    return root

