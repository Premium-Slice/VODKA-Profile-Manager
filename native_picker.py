"""Native Windows IFileOpenDialog with a 'Select this folder' button.
Uses the standard Shell dialog, not a custom filesystem browser. No extra package.
"""
import ctypes as C
import os
from pathlib import Path
import uuid


def pick(hwnd, initial, mod=False):
    if os.name != 'nt':
        raise RuntimeError('The unified Shell picker requires Windows.')
    from ctypes import wintypes as W
    HR=C.c_long; PTR=C.c_void_p; UINT=C.c_uint32
    F=C.WINFUNCTYPE
    class GUID(C.Structure):
        _fields_=[('bytes',C.c_ubyte*16)]
    def guid(s):return GUID((C.c_ubyte*16).from_buffer_copy(uuid.UUID(s).bytes_le))
    clsid=guid('DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7')
    iid=guid('D57C7288-D4AD-4768-BE02-9D969532D960')
    custom_iid=guid('E6FDD21A-163F-4975-9C8C-A69F1BA37034')
    shell_iid=guid('43826D1E-E718-42EE-BC55-A1E261C37BFE')
    unk=guid('00000000-0000-0000-C000-000000000046')
    events_iid=guid('973510DB-7D7F-452B-8975-74A85828D354')
    controls_iid=guid('36116642-D713-4B97-9B83-7484A9D00433')
    ole=C.windll.ole32;shell=C.windll.shell32
    ole.CoInitializeEx.argtypes=[PTR,W.DWORD];ole.CoInitializeEx.restype=HR
    ole.CoCreateInstance.argtypes=[C.POINTER(GUID),PTR,W.DWORD,C.POINTER(GUID),C.POINTER(PTR)];ole.CoCreateInstance.restype=HR
    ole.CoTaskMemFree.argtypes=[PTR];ole.CoTaskMemFree.restype=None
    shell.SHCreateItemFromParsingName.argtypes=[W.LPCWSTR,PTR,C.POINTER(GUID),C.POINTER(PTR)];shell.SHCreateItemFromParsingName.restype=HR
    def check(hr):
        if hr<0:raise OSError(f'Windows file dialog error (0x{hr & 0xffffffff:08X}).')
    def call(obj,index,restype,argtypes,*args):
        tbl=C.cast(obj,C.POINTER(C.POINTER(PTR))).contents
        return F(restype,PTR,*argtypes)(tbl[index])(obj,*args)
    def release(obj):
        if obj and obj.value:call(obj,2,UINT,[])
    def shell_path(item):
        value=PTR()
        check(call(item,5,HR,[UINT,C.POINTER(PTR)],0x80058000,C.byref(value))) # SIGDN_FILESYSPATH
        try:return C.wstring_at(value)
        finally:ole.CoTaskMemFree(value)
    hr=ole.CoInitializeEx(None,2|4) # apartment-threaded; disable obsolete OLE1 DDE
    if hr<0:check(hr)
    dialog=PTR();custom=PTR();cookie=W.DWORD();advised=False
    selected=[];callbacks=[];vtables=[];objects=[];refs=[1]
    def cb(restype,*args):
        def wrap(fn):
            wrapped=F(restype,PTR,*args)(fn);callbacks.append(wrapped);return C.cast(wrapped,PTR).value
        return wrap
    @cb(HR,C.POINTER(GUID),C.POINTER(PTR))
    def qi(this,requested,out):
        raw=bytes(requested.contents.bytes)
        for key,idx in ((unk,0),(events_iid,0),(controls_iid,1)):
            if raw==bytes(key.bytes):out[0]=C.addressof(objects[idx]);refs[0]+=1;return 0
        out[0]=None;return -2147467262 # E_NOINTERFACE
    @cb(UINT)
    def addref(this):refs[0]+=1;return refs[0]
    @cb(UINT)
    def dropref(this):refs[0]=max(0,refs[0]-1);return refs[0]
    @cb(HR,PTR)
    def noop(this,d):return 0
    @cb(HR,PTR,PTR)
    def noop_item(this,d,item):return 0
    @cb(HR,PTR,PTR,C.POINTER(UINT))
    def noop_response(this,d,item,response):response[0]=0;return 0
    @cb(HR,PTR,UINT,UINT)
    def noop_two(this,d,a,b):return 0
    @cb(HR,PTR,UINT,W.BOOL)
    def noop_check(this,d,a,b):return 0
    @cb(HR,PTR,UINT)
    def noop_control(this,d,a):return 0
    @cb(HR,PTR,UINT)
    def button(this,control,cid):
        if cid!=9001:return 0
        # A selected directory wins; otherwise choose the currently open folder.
        for index in (14,13): # GetCurrentSelection / GetFolder
            item=PTR()
            try:
                if call(dialog,index,HR,[C.POINTER(PTR)],C.byref(item))>=0 and item.value:
                    path=shell_path(item)
                    if Path(path).is_dir():
                        selected.append(path)
                        if call(dialog,23,HR,[HR],0)<0:selected.clear()
                        return 0
            except Exception:pass
            finally:release(item)
        return 0
    class Interface(C.Structure):_fields_=[('lpVtbl',C.POINTER(PTR))]
    def interface(entries):
        table=(PTR*len(entries))(*entries);vtables.append(table);obj=Interface(table);objects.append(obj);return C.cast(C.pointer(obj),PTR)
    try:
        check(ole.CoCreateInstance(C.byref(clsid),None,1,C.byref(iid),C.byref(dialog)))
        opts=UINT();check(call(dialog,10,HR,[C.POINTER(UINT)],C.byref(opts)))
        check(call(dialog,9,HR,[UINT],opts.value|0x40|0x800|0x1000|0x02000000)) # filesystem, existing path/file, don't add to recent
        check(call(dialog,17,HR,[W.LPCWSTR],'Choose a mod file or folder' if mod else 'Choose a save archive or folder'))
        initial_item=PTR()
        if shell.SHCreateItemFromParsingName(str(initial),None,C.byref(shell_iid),C.byref(initial_item))>=0:
            try:call(dialog,12,HR,[PTR],initial_item)
            finally:release(initial_item)
        check(call(dialog,0,HR,[C.POINTER(GUID),C.POINTER(PTR)],C.byref(custom_iid),C.byref(custom)))
        check(call(custom,5,HR,[UINT,W.LPCWSTR],9001,'Select this folder'))
        evt=interface([qi,addref,dropref,noop,noop_item,noop,noop,noop_response,noop,noop_response])
        interface([qi,addref,dropref,noop_two,button,noop_check,noop_control])
        check(call(dialog,7,HR,[PTR,C.POINTER(W.DWORD)],evt,C.byref(cookie)));advised=True
        user=C.windll.user32;user.GetAncestor.argtypes=[W.HWND,UINT];user.GetAncestor.restype=W.HWND
        hr=call(dialog,3,HR,[W.HWND],user.GetAncestor(hwnd,2) or hwnd)
        if selected:return selected[0]
        if hr & 0xffffffff==0x800704c7:return None # ERROR_CANCELLED
        check(hr);item=PTR()
        check(call(dialog,20,HR,[C.POINTER(PTR)],C.byref(item)))
        try:return shell_path(item)
        finally:release(item)
    finally:
        if advised:call(dialog,8,HR,[W.DWORD],cookie.value)
        release(custom);release(dialog);ole.CoUninitialize()
