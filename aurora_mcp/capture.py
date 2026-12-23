"""Pictures of one window through Windows' own capture feature: no redraw, so no flicker, and it works when covered."""
import ctypes
import time
from ctypes import wintypes

from PIL import Image
from winrt.windows.graphics.capture import Direct3D11CaptureFramePool
from winrt.windows.graphics.capture.interop import create_for_window
from winrt.windows.graphics.directx import DirectXPixelFormat
from winrt.windows.graphics.directx.direct3d11.interop import create_direct3d11_device_from_dxgi_device
from winrt.windows.graphics.imaging import BitmapBufferAccessMode, SoftwareBitmap


class Guid(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]


DXGI_DEVICE = Guid(0x54EC77FA, 0x1377, 0x44E6, (ctypes.c_ubyte * 8)(0x8C, 0x32, 0x88, 0xFD, 0x5F, 0x44, 0xC8, 0x4C))


class Camera:
    def __init__(self):
        device, dxgi = ctypes.c_void_p(), ctypes.c_void_p()
        if ctypes.windll.d3d11.D3D11CreateDevice(None, 1, None, 0x20, None, 0, 7, ctypes.byref(device), None, None) < 0:
            raise RuntimeError("No graphics device for pictures")
        methods = ctypes.cast(ctypes.cast(device, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        query = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(methods[0])
        if query(device, ctypes.byref(DXGI_DEVICE), ctypes.byref(dxgi)) < 0:
            raise RuntimeError("No graphics device for pictures")
        self.device = create_direct3d11_device_from_dxgi_device(dxgi.value)

    def picture(self, hwnd, patience=1.0):
        """-> (picture, its top left corner on the screen)"""
        item = create_for_window(hwnd)
        pool = Direct3D11CaptureFramePool.create_free_threaded(
            self.device, DirectXPixelFormat.B8_G8_R8_A8_UINT_NORMALIZED, 1, item.size)
        session = pool.create_capture_session(item)
        try:
            for option in ("is_border_required", "is_cursor_capture_enabled"):
                try:
                    setattr(session, option, False)
                except (AttributeError, OSError):
                    pass  # older Windows: a thin border may show for a moment
            session.start_capture()
            deadline = time.time() + patience
            while not (frame := pool.try_get_next_frame()):
                if time.time() > deadline:
                    raise RuntimeError("Windows gave no picture of the window")
                time.sleep(0.004)
            bitmap = SoftwareBitmap.create_copy_from_surface_async(frame.surface).get()
            with_lock = bitmap.lock_buffer(BitmapBufferAccessMode.READ)
            plane, memory = with_lock.get_plane_description(0), with_lock.create_reference()
            image = Image.frombuffer("RGB", (plane.width, plane.height), bytes(memoryview(memory)), "raw", "BGRX",
                                     plane.stride, 1)
        finally:
            session.close()
            pool.close()
        edge = wintypes.RECT()  # the visible frame, without the invisible border around it
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(edge), ctypes.sizeof(edge))
        return image, (edge.left, edge.top)
