"""Screenshot als PNG über Windows-GDI und Python-Standardbibliothek."""
import ctypes
import os
try:  # unter Linux (Root-Server) gibt es diese Windows-Typen nicht vollständig
    from ctypes import wintypes
except (ImportError, ValueError):
    wintypes = None
import struct
import zlib


def capture():
    if os.name != 'nt':
        raise ValueError('Bildschirmaufnahme benötigt Windows.')
    user, gdi = ctypes.windll.user32, ctypes.windll.gdi32
    user.GetDC.argtypes=[wintypes.HWND]; user.GetDC.restype=wintypes.HDC
    user.ReleaseDC.argtypes=[wintypes.HWND,wintypes.HDC]
    gdi.CreateCompatibleDC.argtypes=[wintypes.HDC];gdi.CreateCompatibleDC.restype=wintypes.HDC
    gdi.CreateCompatibleBitmap.argtypes=[wintypes.HDC,ctypes.c_int,ctypes.c_int];gdi.CreateCompatibleBitmap.restype=wintypes.HANDLE
    gdi.SelectObject.argtypes=[wintypes.HDC,wintypes.HANDLE];gdi.SelectObject.restype=wintypes.HANDLE
    gdi.DeleteObject.argtypes=[wintypes.HANDLE];gdi.DeleteDC.argtypes=[wintypes.HDC]
    gdi.StretchBlt.argtypes=[wintypes.HDC,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.HDC,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.DWORD]
    gdi.GetDIBits.argtypes=[wintypes.HDC,wintypes.HANDLE,wintypes.UINT,wintypes.UINT,ctypes.c_void_p,ctypes.c_void_p,wintypes.UINT]
    original=(user.GetSystemMetrics(0),user.GetSystemMetrics(1))
    if min(original)<=0:
        raise ValueError('Kein aktiver Bildschirm vorhanden.')
    scale=min(1,1600/max(original));width,height=max(1,int(original[0]*scale)),max(1,int(original[1]*scale))
    source=user.GetDC(None);destination=None;bitmap=None;previous=None
    try:
        destination=gdi.CreateCompatibleDC(source)
        bitmap=gdi.CreateCompatibleBitmap(source,width,height)
        if not source or not destination or not bitmap:
            raise ValueError('Windows konnte keine Bildschirmaufnahme erstellen.')
        previous=gdi.SelectObject(destination,bitmap)
        if not gdi.StretchBlt(destination,0,0,width,height,source,0,0,*original,0x00CC0020):
            raise ValueError('Windows-Bildschirmaufnahme fehlgeschlagen.')
        gdi.SelectObject(destination,previous);previous=None
        header=ctypes.create_string_buffer(struct.pack('<IiiHHIIiiII',40,width,-height,1,32,0,width*height*4,0,0,0,0))
        data=ctypes.create_string_buffer(width*height*4)
        if gdi.GetDIBits(destination,bitmap,0,height,data,header,0)!=height:
            raise ValueError('Bildschirmpixel konnten nicht gelesen werden.')
        raw=data.raw
        rows=bytearray()
        for y in range(height):
            rows.append(0)
            row=raw[y*width*4:(y+1)*width*4]
            rgb=bytearray(width*3)
            rgb[0::3]=row[2::4];rgb[1::3]=row[1::4];rgb[2::3]=row[0::4]
            rows.extend(rgb)
        def chunk(kind,body):
            return struct.pack('!I',len(body))+kind+body+struct.pack('!I',zlib.crc32(kind+body)&0xffffffff)
        png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows,3))+chunk(b'IEND',b'')
        return png, original
    finally:
        if previous and destination:gdi.SelectObject(destination,previous)
        if bitmap:gdi.DeleteObject(bitmap)
        if destination:gdi.DeleteDC(destination)
        if source:user.ReleaseDC(None,source)
