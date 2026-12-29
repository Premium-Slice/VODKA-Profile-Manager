import ctypes, os, subprocess, sys, time, tkinter as tk, traceback, webbrowser, threading, queue
import sixm, kerosene, mod_updates, native_drop, reliability, native_picker, starter, hardening, win_runtime, manager_update
from tkinter import ttk, filedialog, messagebox, simpledialog, font as tkfont
from pathlib import Path
from datetime import datetime
from core import Store, STORY, MULTI, PINNED, DEFAULTS, keyname, slots, save_fingerprint
from discovery import installations, guess, data_candidates, configured_data, verify_launcher_paths, verify_launcher_mods

ROOT=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'VodkaProfileManager'
ICONS={'book-open':'▤','flame':'♨','users':'♟','gamepad-2':'✥','flask-conical':'⚗','car':'▣','camera':'◉','shield':'⬟','zap':'ϟ','globe':'◎','star':'★','skull':'☠','rocket':'▲','wrench':'⚒','map':'◇'}
BG='#15181d'; CARD='#20252c'; EDGE='#343c48'; FG='#edf0f5'; MUT='#a5afbe'; ACC='#79c9b4'; BLUE='#344c60'

def processes():
    return win_runtime.process_names()

GAME_PROCESSES={'vodka.exe','vodka-launcher.exe','game_scarlett_master.exe','sixm.exe','sixm-launcher.exe','vimp.exe','vimp-launcher.exe','vimp launcher.exe','sixm launcher.exe'}

def display_name(n):return 'Vanilla' if n==STORY else 'Vanilla (custom profile)' if isinstance(n,str) and n.casefold()=='vanilla' else n

def assert_closed():
    if processes() & GAME_PROCESSES: raise ValueError('Close VODKA and any multiplayer launcher before changing live files or copying live saves.')

def openfolder(p):
    if os.name=='nt': os.startfile(str(p))
    else: subprocess.Popen(['xdg-open',str(p)])

class App:
    def __init__(self,win,store):
        self.w=win; self.s=store; self.selected=None; self.saveid=None; self.more=False; self.modopen=False; self.confirm=None; self.drag=None; self.targets=[]; self.sig=None; self.timer=None; self.editing=0; self.change_handle=None; self.images={}; self.cards={}; self.layout_key=None; self.save_widgets={}; self.setup_busy=False; self.ready=False; self.six_busy=False; self.drag_state=None; self.drag_ghost=None; self.drag_job=None; self.gap_widget=None; self.gap_goal=0; self.gap_value=0; self.warned=set(); self.six_detected=False; self.story_notice=None; self.recovery_items=[]; self.game_state='checking' if os.name=='nt' else 'closed';self.process_queue=queue.Queue();self.process_busy=False;self.process_job=None;self.launch_grace=0;self.process_epoch=0;self.exit_candidate=False;self.session_seen=False;self.file_busy=False;self.sync_pending=False;self.sync_job=None;self.native_icons=[];self.mod_clipboard=None;self.update_check_busy=False
        win.title('VODKA Profile Manager'); self.app_icon=tk.PhotoImage(master=win,file=str(Path(__file__).parent/'icons'/'app-icon.png'));win.iconphoto(True,self.app_icon);
        if os.name=='nt':
            try:win.iconbitmap(str(Path(__file__).parent/'icons'/'app.ico'));win.iconbitmap(default=str(Path(__file__).parent/'icons'/'app.ico'))
            except tk.TclError:pass
            win.after(150,lambda:self.apply_native_icon(win))
        try:win.tk.call('tk','scaling',float(win.tk.call('tk','scaling'))*self.s.cfg['ui_scale']/125)
        except (ValueError,TypeError,tk.TclError):pass
        win.configure(bg=BG); win.minsize(575,650); geometry=self.s.cfg.get('geometry','510x680');
        if not self.s.cfg.get('ui_v03'):
            import re
            m=re.match(r'(\d+)x(\d+)',geometry); geometry=f'{min(round(int(m[1])*1.25),win.winfo_screenwidth()-50)}x{min(round(int(m[2])*1.25),win.winfo_screenheight()-90)}' if m else '638x850'; self.s.cfg['ui_v03']=True; self.s.cfg['geometry']=geometry; self.s.save()
        win.geometry(geometry); win.option_add('*Font',('Segoe UI',12)); win.option_add('*Menu.font',('Segoe UI',12))
        win.protocol('WM_DELETE_WINDOW',self.close); win.bind('<Escape>',lambda e:self.cancel())
        style=ttk.Style(); style.theme_use('clam'); style.configure('TCombobox',padding=8,font=('Segoe UI',12)); win.option_add('*TCombobox*Listbox.font',('Segoe UI',12)); style.configure('VPM.Vertical.TScrollbar',background=EDGE,troughcolor=BG,bordercolor=BG,arrowcolor=MUT)
        head=tk.Frame(win,bg=BG); head.pack(fill='x',padx=20,pady=(20,14)); self.label(head,'PROFILES',size=11,bold=True).pack(side='left'); self.btn(head,'⚙',self.settings_home,tip='Settings').pack(side='right');self.btn(head,'',self.recovery_manager,tip='Backups & recovery',ico='copy',icon_only=True).pack(side='right',padx=4); self.btn(head,'↻',self.refresh,tip='Refresh folders').pack(side='right',padx=4)
        self.story=tk.Frame(win,bg=BG); self.story.pack(fill='x',padx=17)
        self.footer=tk.Frame(win,bg=BG); self.footer.pack(side='bottom',fill='x',padx=17,pady=17)
        active_row=tk.Frame(self.footer,bg=BG);active_row.pack(fill='x',pady=(0,4));self.active_status=self.label(active_row,'',size=9,bold=True,wrap=330);self.active_status.pack(side='left',fill='x',expand=True);self.deploy_button=self.btn(active_row,'Deploy',self.deploy,tip='Apply selected profile without starting the game');self.status=self.label(self.footer,'',size=9,mut=True,wrap=410); self.status.pack(fill='x',pady=(0,5)); self.start=self.btn(self.footer,'Start VODKA',self.launch,primary=True); self.start.pack(fill='x',ipady=9); self.recover_button=self.btn(self.footer,'Recover transaction',self.recover_transaction); self.summary=self.label(self.footer,'',mut=True,size=9); self.summary.pack(pady=(8,0))
        self.body=tk.Frame(win,bg=BG); self.body.pack(fill='both',expand=True,padx=17,pady=(12,0)); self.canvas=tk.Canvas(self.body,bg=BG,highlightthickness=0); self.canvas.pack(side='left',fill='both',expand=True)
        self.scroll=ttk.Scrollbar(self.body,orient='vertical',command=self.canvas.yview,style='VPM.Vertical.TScrollbar'); self.canvas.configure(yscrollcommand=self.scroll.set)
        self.list=tk.Frame(self.canvas,bg=BG); self.cw=self.canvas.create_window((0,0),window=self.list,anchor='nw'); self.bind_scroll(self.canvas,self.list,self.cw,self.scroll); win.bind_all('<MouseWheel>',self.wheel); win.bind_all('<Button-4>',self.wheel); win.bind_all('<Button-5>',self.wheel)
        self.render(); self.init_watch(); self.watch(); win.after(120,self.startup);self.process_tick();
        if os.name=='nt' and getattr(sys,'frozen',False):win.after(2500,self.auto_update_check)
        if (self.s.root/'transaction.json').exists(): self.status.config(text='Interrupted switch detected. Use Settings → Recover transaction.')
    def center(self,d):
        d.update_idletasks(); import re
        m=re.match(r'(\d+)x(\d+)',d.geometry());w=max(d.winfo_width(),d.winfo_reqwidth(),int(m[1]) if m else 1);h=max(d.winfo_height(),d.winfo_reqheight(),int(m[2]) if m else 1);w=min(w,d.winfo_screenwidth()-50);h=min(h,d.winfo_screenheight()-70);d.geometry(f'{w}x{h}+{max(0,(d.winfo_screenwidth()-w)//2)}+{max(0,(d.winfo_screenheight()-h)//2)}')
    def dialog(self,title,parent=None):
        parent=parent or self.w; previous=self.w.grab_current();d=tk.Toplevel(parent); d.withdraw(); d.title(title);d.iconphoto(False,self.app_icon);d.configure(bg=CARD);d.transient(parent);d.grab_set()
        if previous is not None and previous!=d:
            def restore_grab(event):
                if event.widget==d and previous.winfo_exists():
                    try:previous.grab_set()
                    except tk.TclError:pass
            d.bind('<Destroy>',restore_grab,add='+')
        return d
    def show_dialog(self,d):
        self.center(d);d.deiconify();d.lift();d.focus_set()
        if os.name=='nt':self.apply_native_icon(d)
    def apply_native_icon(self,window):
        # Tk uses a wrapper HWND on Windows. Set both small and large icons there.
        if os.name!='nt':return
        try:
            from ctypes import wintypes
            u=ctypes.windll.user32;u.GetParent.argtypes=[wintypes.HWND];u.GetParent.restype=wintypes.HWND
            u.LoadImageW.argtypes=[wintypes.HINSTANCE,wintypes.LPCWSTR,wintypes.UINT,ctypes.c_int,ctypes.c_int,wintypes.UINT];u.LoadImageW.restype=wintypes.HANDLE
            u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM];u.SendMessageW.restype=ctypes.c_ssize_t
            hwnd=u.GetParent(window.winfo_id()) or window.winfo_id();path=str(Path(__file__).resolve().parent/'icons'/'app.ico')
            if not self.native_icons:
                for sm in (True,False):
                    w=u.GetSystemMetrics(49 if sm else 11);h=u.GetSystemMetrics(50 if sm else 12);handle=u.LoadImageW(None,path,1,w,h,0x10)
                    self.native_icons.append(handle)
            for kind,handle in enumerate(self.native_icons):
                if handle:u.SendMessageW(hwnd,0x80,kind,handle)
        except (AttributeError,OSError,tk.TclError,TypeError):pass
    def iconimg(self,key):
        if key not in self.images:
            scale=1.25*self.w.winfo_fpixels('1i')/96; variant=min([(1,''),(1.25,'@125'),(1.5,'@150'),(1.75,'@175'),(2,'@2x'),(2.5,'@250'),(3,'@3x')],key=lambda x:abs(x[0]-scale))[1]; path=Path(__file__).parent/'icons'/(key+variant+'.png'); path=path if path.exists() else Path(__file__).parent/'icons'/(key+'.png')
            if path.exists():self.images[key]=tk.PhotoImage(master=self.w,file=str(path))
        return self.images.get(key)
    def label(self,p,text,size=10,bold=False,mut=False,wrap=None,bg=None):
        return tk.Label(p,text=text,font=('Segoe UI',round(size*1.25),'bold' if bold else 'normal'),fg=MUT if mut else FG,bg=bg or p.cget('bg'),anchor='w',justify='left',wraplength=round(wrap*1.25) if wrap else 0)
    def btn(self,p,text,cmd,primary=False,tip=None,ico=None,icon_only=False):
        b=tk.Button(p,text=text,command=cmd,bg=ACC if primary else EDGE,fg=BG if primary else FG,activebackground='#9ce0ce' if primary else BLUE,activeforeground=BG if primary else FG,disabledforeground=MUT,relief='flat',bd=0,highlightthickness=1,highlightbackground=ACC if primary else p.cget('bg'),highlightcolor=ACC,font=('Segoe UI',13,'bold' if primary else 'normal'),padx=14,pady=9,cursor='hand2',takefocus=True)
        ico=ico or {'⚙':'settings','↻':'refresh','⌃':'chevron-up','⌄':'chevron-down','×':'trash','⇩':'download','⧉':'copy','▱':'folder-open','●':'radio-on','○':'radio-off'}.get(text)
        if ico and self.iconimg(ico):
            image=self.iconimg(ico); only=icon_only or text in ('⚙','↻','⌃','⌄','×','⇩','⧉','▱','●','○')
            b.config(image=image,compound='none' if only else 'left',text='' if only else '  '+text,padx=12,pady=9)
            if only:
                # Image-only Tk buttons use pixel dimensions; explicitly reserve a hit area.
                b.config(width=image.width()+18,height=image.height()+14,padx=0,pady=0)

        if tip:
            b.tooltip=tip
            def enter(e):
                def show():
                    b._after=None
                    if not b.winfo_exists():return
                    t=tk.Toplevel(b); t.wm_overrideredirect(True); t.wm_geometry(f'+{b.winfo_rootx()}+{b.winfo_rooty()+b.winfo_height()+3}'); self.label(tipframe:=tk.Frame(t,bg=EDGE),tip,size=9).pack(padx=7,pady=4); tipframe.pack(); b._tip=t
                b._after=self.w.after(650,show)
            def leave(e):
                if getattr(b,'_after',None):
                    try:self.w.after_cancel(b._after)
                    except tk.TclError:pass
                    b._after=None
                if hasattr(b,'_tip') and b._tip.winfo_exists():b._tip.destroy()
            b.bind('<Enter>',enter); b.bind('<Leave>',leave); b.bind('<Destroy>',leave)
        return b
    def entry(self,p,value,commit):
        v=tk.StringVar(value=value); e=tk.Entry(p,textvariable=v,bg='#171b21',fg=FG,insertbackground=FG,relief='flat',highlightthickness=1,highlightbackground=EDGE,highlightcolor=ACC,font=('Segoe UI',13))
        original=[value]
        def done(ev=None):
            if v.get().strip() and v.get()!=original[0]:
                try:commit(v.get()); original[0]=v.get()
                except Exception as ex: self.error(ex); v.set(original[0])
            elif not v.get().strip():v.set(original[0])
        def set_value(value):
            if v.get()!=value:v.set(value)
            original[0]=value
        e.set_value=set_value
        e.bind('<FocusOut>',done); e.bind('<Return>',lambda ev:(done(),self.w.focus_set())); e.bind('<Escape>',lambda ev:(v.set(original[0]),self.w.focus_set(),'break'))
        return e
    def guard(self,fn,render=True):
        try:
            self.w.config(cursor='watch'); fn();
            if not self.status.cget('text').startswith(('Launcher opened','VODKA launcher opened','VIMP launcher opened')):self.status.config(text='Ready · automatic backups enabled')
        except Exception as e:self.error(e)
        finally:
            self.w.config(cursor='');
            if render:self.render()
    def run_job(self,title,work,on_success=None,parent=None):
        """Serialize storage work; the modal remains responsive; no Tk calls in worker."""
        if self.file_busy or self.six_busy:return False
        parent=parent or self.w; self.file_busy=True; self.update_footer()
        d=self.dialog(title,parent);f=tk.Frame(d,bg=CARD);f.pack(fill='both',expand=True,padx=24,pady=24)
        self.label(f,title,size=16,bold=True).pack(fill='x');self.label(f,'Please keep the game closed while files are being processed.',mut=True,wrap=350).pack(fill='x',pady=12)
        bar=ttk.Progressbar(f,mode='indeterminate',length=340);bar.pack(fill='x',pady=10);bar.start(12)
        self.label(f,'File operations cannot be interrupted safely.',size=9,mut=True).pack(fill='x');d.protocol('WM_DELETE_WINDOW',lambda:None);d.bind('<Escape>',lambda e:'break');self.show_dialog(d)
        events=queue.Queue()
        def worker():
            try:events.put((True,work()))
            except Exception as ex:events.put((False,ex))
        def poll():
            try:ok,result=events.get_nowait()
            except queue.Empty:d.after(40,poll);return
            bar.stop();d.destroy();self.file_busy=False
            if parent!=self.w and parent.winfo_exists():parent.grab_set()
            try:hardening.log(self.s,title+(' completed' if ok else ' failed: '+type(result).__name__))
            except OSError:pass
            try:
                if ok:
                    if on_success:on_success(result)
                    else:self.status.config(text='Completed · Automatic backups enabled')
                else:messagebox.showerror(title,str(result),parent=parent if parent.winfo_exists() else self.w)
            except Exception as ex:self.error(ex)
            finally:self.render()
        threading.Thread(target=worker,daemon=True).start();d.after(40,poll);return True
    def error(self,e): messagebox.showerror('VODKA Profile Manager',str(e),parent=self.w)
    def cancel(self):
        if self.file_busy:return
        self.finish_drag(); self.confirm=None; self.w.focus_set(); self.render()
    def close(self):
        if self.six_busy or self.file_busy:
            self.status.config(text='Finish the current file operation before closing.');return
        self.s.cfg['geometry']=self.w.geometry(); self.s.save();
        if self.process_job is not None:self.w.after_cancel(self.process_job);self.process_job=None
        if self.change_handle: ctypes.windll.kernel32.FindCloseChangeNotification(self.change_handle)
        self.w.destroy()
    def bind_scroll(self,canvas,content,window,bar,max_height=None):
        # Reserve a narrow gutter so showing the scrollbar cannot change text wrapping.
        canvas.pack_configure(padx=(0,bar.winfo_reqwidth()+3))
        # Measure real content, not yview fractions (which may reflect an old layout).
        def sync():
            canvas._scroll_job=None
            if not canvas.winfo_exists():return
            needed=content.winfo_reqheight()
            if max_height is not None:
                height=max(1,min(max_height(),needed))
                if int(canvas.cget('height'))!=height:canvas.configure(height=height)
                overflow=needed>height
            else:overflow=needed>canvas.winfo_height()
            if overflow:
                if not bar.winfo_manager():bar.place(relx=1,rely=0,relheight=1,anchor='ne')
            else:
                if bar.winfo_manager():bar.place_forget()
            canvas._overflow=overflow
            region=(0,0,canvas.winfo_width(),max(needed,canvas.winfo_height()))
            if getattr(canvas,'_region',None)!=region:
                canvas._region=region;canvas.configure(scrollregion=region)
            if not overflow and canvas.yview()[0]!=0:canvas.yview_moveto(0)
        def schedule(ev=None):
            if getattr(canvas,'_scroll_job',None) is None:canvas._scroll_job=self.w.after_idle(sync)
        def resize(ev):
            if int(float(canvas.itemcget(window,'width')))!=ev.width:canvas.itemconfigure(window,width=ev.width)
            schedule()
        def cleanup(ev):
            if ev.widget is canvas and getattr(canvas,'_scroll_job',None) is not None:
                self.w.after_cancel(canvas._scroll_job);canvas._scroll_job=None
        canvas._overflow=False;canvas._scroll_job=None
        content.bind('<Configure>',schedule);canvas.bind('<Configure>',resize);canvas.bind('<Destroy>',cleanup,add='+');schedule()
    def wheel(self,e):
        if self.w.grab_current() is not None:return
        if getattr(e,'num',None) in (4,5):steps=-3 if e.num==4 else 3
        else:
            delta=getattr(e,'delta',0)
            steps=(-1 if delta>0 else 1)*max(1,round(abs(delta)/120))*3 if delta else 0
        for c in (getattr(self,'story_canvas',None),self.canvas):
            if c is None or not c.winfo_exists():continue
            if c.winfo_rootx()<=e.x_root<c.winfo_rootx()+c.winfo_width() and c.winfo_rooty()<=e.y_root<c.winfo_rooty()+c.winfo_height():
                if getattr(c,'_overflow',False) and steps:c.yview_scroll(steps,'units')
                elif c.yview()[0]!=0:c.yview_moveto(0)
                return 'break'
    def refresh(self):self.guard(lambda:(self.s.discover(),self.detect_sixm(),self.scan_story_notice()))
    def fingerprint(self):
        # Shallow directory metadata only; actual save payload is read on expansion/refresh.
        result=[]
        for p in self.s.profiles.iterdir():
            if p.is_dir():
                for q in (p,p/'mods',p/'snapshots',p/'data'/'saves'):
                    if q.exists(): result.append((str(q),q.stat().st_mtime_ns))
        return tuple(sorted(result))
    def init_watch(self):
        if os.name=='nt':
            k=ctypes.windll.kernel32; k.FindFirstChangeNotificationW.restype=ctypes.c_void_p; k.FindNextChangeNotification.argtypes=[ctypes.c_void_p]; k.FindCloseChangeNotification.argtypes=[ctypes.c_void_p]; k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
            h=k.FindFirstChangeNotificationW(str(self.s.profiles),True,3)
            if h and h!=ctypes.c_void_p(-1).value:self.change_handle=h
    def watch(self):
        # No directory or mod inventory work in the background during a game session.
        if self.game_state!='closed' or self.sync_pending:
            self.w.after(win_runtime.GAME_POLL_MS,self.watch);return
        try:
            if self.file_busy or self.setup_busy or self.w.grab_current() is not None:
                self.w.after(1000,self.watch);return
            if self.change_handle:
                if ctypes.windll.kernel32.WaitForSingleObject(self.change_handle,0)!=0:
                    self.w.after(1000,self.watch);return
                if isinstance(self.w.focus_get(),tk.Entry) or self.drag is not None:
                    self.w.after(1000,self.watch);return
                ctypes.windll.kernel32.FindNextChangeNotification(self.change_handle)
                self.s.discover();self.render();self.w.after(1000,self.watch);return
            sig=self.fingerprint()
            if self.sig is not None and sig!=self.sig and not isinstance(self.w.focus_get(),tk.Entry) and self.drag is None:
                self.s.discover(); self.render(); sig=self.fingerprint()
            self.sig=sig
        except Exception as e:self.status.config(text='Folder refresh: '+str(e))
        self.w.after(1600,self.watch)
    def select(self,n):
        self.w.focus_set(); self.selected=None if self.selected==n else n; self.saveid=None; self.more=False; self.modopen=False; self.confirm=None; self.render()
        if self.selected==n and self.mod_warning(n):self.w.after(80,lambda:self.prompt_missing(n) if self.selected==n else None)
    def render(self):
        if self.file_busy:return
        import json
        y=self.canvas.yview()[0]
        if self.selected not in self.s.available_profiles():self.selected=None
        layout=json.dumps(self.s.cfg['layout'],sort_keys=True)
        if self.layout_key!=layout:
            items=self.s.cfg['layout'];previous=json.loads(self.layout_key) if self.layout_key else []
            # Flat-list additions, removals and reordering don't require remounting cards.
            if all(isinstance(i,str) for i in items+previous):
                for n in list(self.cards):
                    if n not in PINNED and n not in items:self.cards.pop(n)[0].destroy()
                for n in items:
                    if n not in self.cards:self.profile(self.list,n)
                if not getattr(self,'_add_profile',None) or not self._add_profile.winfo_exists():
                    self._add_profile=self.btn(self.list,'Add profile',self.newprofile,ico='plus');self._add_profile.pack(fill='x',pady=(3,8))
                desired=[self.cards[n][0] for n in items]+[self._add_profile]
                if self.list.pack_slaves()!=desired:
                    self.order_packed(desired)
            else:
                # A group move changes widget parents; rebuild that structural layout only.
                for c in self.list.winfo_children():c.destroy()
                self.cards={k:v for k,v in self.cards.items() if k in PINNED};self.targets=[]
                for item in items:
                    if isinstance(item,str):self.profile(self.list,item)
                    else:self.group(self.list,item)
                self._add_profile=self.btn(self.list,'Add profile',self.newprofile,ico='plus');self._add_profile.pack(fill='x',pady=(3,8))
            self.layout_key=layout
        if STORY not in self.cards:self.profile(self.story,STORY,True)
        if MULTI not in self.cards:self.profile(self.story,MULTI,True)
        for n,(border,card,header,parent,old) in list(self.cards.items()):
            sig=self.card_signature(n)
            if old!=sig or (n==self.selected and card._detail and card._detail._panel._selected_id!=self.saveid):
                self.update_profile(border,card,header,parent,n,sig)
        self.targets=[(i,h,p) for i,h,p in self.targets if h.winfo_exists()]
        self.update_footer()
        if abs(self.canvas.yview()[0]-y)>0.000001:self.canvas.yview_moveto(y)
    def card_signature(self,n):
        meta=self.s.cfg['profiles'][n];sel=n==self.selected
        entries=self.s.entries(n) if sel else []
        if sel and not any(e['id']==self.saveid for e in entries):self.saveid=entries[0]['id'] if entries else None
        mods=self.s.mods(n) if sel and n not in PINNED else []
        missing=self.missing(n)
        installed=(not missing or bool(self.s.required_mod(n,include_disabled=True))) if n=='Sandbox' else False
        return (meta['icon'],meta['caption'],sel,self.confirm==('remove',n),self.more if sel else False,self.modopen if sel else False,tuple((e['id'],e['name'],e['folder'],e['time']) for e in entries),tuple((q.name,q.name not in meta['disabled']) for q in mods),self.s.cfg.get('sixm','') if n=='Multiplayer' else '',self.mod_warning(n),self.warning_text(n) if self.mod_warning(n) else '',self.story_notice if n==STORY else None,installed,tuple(meta.get('hidden',())))
    def process_tick(self):
        # One native snapshot per interval. The worker never touches Tk.
        self.process_job=None
        if os.name!='nt':return
        if self.file_busy:
            self.process_job=self.w.after(win_runtime.IDLE_POLL_MS,self.process_tick);return
        if self.process_busy:
            try:epoch,result=self.process_queue.get_nowait()
            except queue.Empty:
                self.process_job=self.w.after(win_runtime.RESULT_POLL_MS,self.process_tick);return
            self.process_busy=False
            if epoch==self.process_epoch:
                self.accept_process_sample(result)
            delay=win_runtime.EXIT_CONFIRM_MS if self.exit_candidate else (win_runtime.GAME_POLL_MS if self.game_state=='running' else win_runtime.IDLE_POLL_MS)
            self.process_job=self.w.after(delay,self.process_tick);return
        self.process_busy=True
        epoch=self.process_epoch
        names=set(GAME_PROCESSES)
        if self.s.cfg.get('sixm'):names.add(Path(self.s.cfg['sixm']).name.lower())
        def work():
            try:result='running' if processes() & names else 'closed'
            except Exception:result='unknown'
            self.process_queue.put((epoch,result))
        threading.Thread(target=work,daemon=True).start()
        self.process_job=self.w.after(win_runtime.RESULT_POLL_MS,self.process_tick)
    def accept_process_sample(self,state):
        # Require two clean observations before an observed session can sync.
        # A launch handoff or failed enumeration must not look like a game exit.
        if state=='closed' and time.monotonic()<self.launch_grace:
            self.exit_candidate=False;return
        if state=='closed' and self.session_seen:
            if not self.exit_candidate:
                self.exit_candidate=True;return
        self.exit_candidate=False
        self.apply_process_state(state)
    def apply_process_state(self,state):
        if state=='closed' and time.monotonic()<self.launch_grace:state='running'
        previous=self.game_state
        if state=='running':self.session_seen=True
        if previous==state:return
        self.game_state=state
        if state=='closed' and self.session_seen:
            self.session_seen=False
            self.set_text(self.status,'Game closed · Save information refreshed')
            if self.s.cfg.get('active') and self.s.cfg['active'].get('profile')!=MULTI:
                self.sync_pending=True;self.schedule_sync()
            self.render()
        else:self.update_footer()
    def schedule_sync(self):
        if self.sync_job is None:self.sync_job=self.w.after(250,self.try_sync)
    def try_sync(self):
        self.sync_job=None
        if not self.sync_pending:return
        if self.game_state!='closed' or self.file_busy or self.six_busy or self.w.grab_current() is not None or isinstance(self.w.focus_get(),tk.Entry):self.schedule_sync();return
        self.sync_pending=False;self.sync_active()
    def sync_active(self,parent=None):
        if not self.s.cfg.get('active'):return
        def verify():
            assert_closed()
            six=self.s.cfg.get('sixm')
            if six and Path(six).name.lower() not in GAME_PROCESSES and Path(six).name.lower() in processes():raise ValueError('Close the configured multiplayer launcher before synchronizing.')
        def work():
            verify()
            if self.path_conflict():raise ValueError('Live data path changed. Verify it before synchronizing.')
            return self.s.sync(check_closed=verify)
        def done(result):
            changed,configs,skipped=result;self.scan_story_notice();self.status.config(text=('Save progress synchronized' if changed else 'Save information refreshed · Already synchronized')+f' · {configs} mod settings updated'+(f' · {skipped} settings skipped' if skipped else ''))
        self.run_job('Synchronizing active profile',work,done,parent)
    def recover_transaction(self):
        if not messagebox.askyesno('Recover interrupted deployment?', 'Close all game and multiplayer launchers. Restore the last consistent deployment using the transaction journal?',parent=self.w):return
        self.run_job('Recovering interrupted deployment',lambda:(assert_closed(),self.s.recover()),lambda _:self.status.config(text='Transaction recovery completed'))
    def update_footer(self):
        interrupted=(self.s.root/'transaction.json').exists()
        enabled=bool(not interrupted and self.selected and self.ready and not self.six_busy and not self.file_busy and self.game_state=='closed')
        button='Working…' if self.file_busy else {'running':'Game / launcher running','checking':'Checking game status…','unknown':'Cannot verify game status'}.get(self.game_state,'Start Multiplayer' if self.selected==MULTI else 'Start VODKA')
        state=(enabled,button)
        if getattr(self,'_footer_state',None)!=state:
            self._footer_state=state;self.start.config(text=button,state='normal' if enabled else 'disabled',bg=ACC if enabled else EDGE,disabledforeground=MUT,highlightbackground=ACC if enabled else EDGE)
        if self.file_busy:
            self.deploy_button.config(state='disabled');return
        a=(self.s.cfg.get('active') or {}).get('profile');active='Active deployment: '+display_name(a) if a else 'No managed profile deployed'
        review=hardening.review_reason(self.s) if a and self.game_state=='closed' and not self.sync_pending else ''
        if review:active='Last deployed: '+display_name(a)+' · Review required'
        if self.game_state=='running':active+=' · Running'
        selected_entry=next((e for e in self.s.entries(self.selected) if e['id']==self.saveid),None) if self.selected else None
        pending=self.game_state=='closed' and not self.sync_pending and hardening.pending(self.s,self.selected,selected_entry['snapshot'] if selected_entry else None)
        recorded=self.s.cfg.get('active') or {}
        if a and not review and self.game_state=='closed' and not self.sync_pending and recorded.get('runtime_state') is not None:
            try:
                if recorded['runtime_state']!=hardening.runtime_state(self.s) or recorded.get('path_state')!=hardening.path_state(self.s):active+=' · External changes'
            except (ValueError,OSError,KeyError):active+=' · Verify installation'
        if pending and self.selected==a:active+=' · Pending changes'
        if interrupted:active='Interrupted deployment · Recovery required';self.set_text(self.status,'Use Recover transaction before continuing.')
        self.show_packed(self.recover_button,interrupted,fill='x',pady=(0,6),before=self.start)
        if self.active_status.cget('text')!=active:self.active_status.config(text=active)
        self.show_packed(self.deploy_button,bool(self.selected and pending),side='right',padx=(10,0))
        ds='normal' if enabled else 'disabled'
        if self.deploy_button.cget('state')!=ds:self.deploy_button.config(state=ds)
        for n,(_,_,header,_,_) in self.cards.items():
            self.show_packed(header._active,n==a and not review,side='right',padx=(4,8))
        if self.selected:
            e=next((e for e in self.s.entries(self.selected) if e['id']==self.saveid),None); summary=display_name(self.selected)+' · '+(e['name'] if e else 'New / existing game')
        else:summary='Select a profile to start'
        if self.selected==MULTI:summary='Multiplayer · VIMP client'
        if self.summary.cget('text')!=summary:self.summary.config(text=summary)
        if not self.status.cget('text'):self.status.config(text='Vanilla protected · Automatic backups')
    def rounded(self,parent):
        outer=tk.Frame(parent,bg=parent.cget('bg'));outer.pack(fill='x',pady=(0,12))
        canvas=tk.Canvas(outer,bg=parent.cget('bg'),highlightthickness=0,bd=0);canvas.place(x=0,y=0,relwidth=1,relheight=1)
        card=tk.Frame(outer,bg=CARD);card.pack(fill='both',padx=15,pady=12);canvas.lower('all')
        outer.outline=EDGE
        def paint(ev=None):
            w,h=outer.winfo_width(),outer.winfo_height();r=min(12,w//2,h//2)
            coords=(1+r,1,w-r,1,w-1,1,w-1,r,w-1,h-r,w-1,h-1,w-r,h-1,r,h-1,1,h-1,1,h-r,1,r,1,1,1+r,1)
            if not getattr(outer,'_round_id',None):outer._round_id=canvas.create_polygon(*coords,smooth=True,splinesteps=20,fill=CARD,outline=outer.outline,width=2)
            else:
                if getattr(outer,'_round_size',None)!=(w,h):canvas.coords(outer._round_id,*coords)
                if getattr(outer,'_round_color',None)!=outer.outline:canvas.itemconfigure(outer._round_id,outline=outer.outline)
            outer._round_size=(w,h);outer._round_color=outer.outline
        outer.paint=paint;outer.bind('<Configure>',paint);return outer,card
    def profile(self,parent,n,story=False):
        border,card=self.rounded(parent);self.fill_profile(border,card,parent,n,story)
    def fill_profile(self,border,card,parent,n,story=False):
        meta=self.s.cfg['profiles'][n];header=tk.Frame(card,bg=CARD);header.pack(fill='x',padx=9,pady=12)
        if not story:
            grip=self.label(header,'',size=15,mut=True);grip.config(image=self.iconimg('grip'),cursor='fleur');grip.pack(side='left',padx=(0,5));grip.bind('<ButtonPress-1>',lambda e:self.drag_start(n,e));grip.bind('<B1-Motion>',self.drag_motion);grip.bind('<ButtonRelease-1>',self.drop)
        i=self.label(header,'',size=23);i.pack(side='left',padx=(0,12));txt=tk.Frame(header,bg=CARD);txt.pack(side='left',fill='x',expand=True);a=self.label(txt,display_name(n),bold=True);a.pack(fill='x');b=self.label(txt,meta['caption'],size=9,mut=True);b.pack(fill='x',pady=(4,0))
        warning=self.label(txt,'',size=8);warning.config(fg='#f2bb72')
        for x in (i,txt,a,b,warning):x.bind('<Button-1>',lambda e:self.select(n))
        if not story:
            for x in (header,i,txt,a,b,warning):x.bind('<Button-3>',lambda e:self.mod_menu(e,n))
        if story:tk.Label(header,image=self.iconimg('lock'),bg=CARD).pack(side='right')
        else:
            remove=self.btn(header,'×',lambda:self.remove(n),tip='Archive profile');remove.pack(side='right');header._remove=remove
            self.targets.append((n,header,parent))
        arrow=self.btn(header,'⌄',lambda:self.select(n));arrow.pack(side='right',padx=(0,4))
        def fit_caption(ev=None):
            controls=sum(x.winfo_reqwidth()+8 for x in header.winfo_children() if x is not txt and x.winfo_manager())
            avail=max(100,header.winfo_width()-controls-18)
            if int(b.cget('wraplength'))!=avail:b.config(wraplength=avail)
        header.bind('<Configure>',fit_caption)
        header._active=self.label(header,'● Active',size=8,bold=True);header._active.config(fg=ACC);header._parts=(i,b,warning,arrow);card._notice=tk.Frame(card,bg=CARD);card._detail=None
        self.update_profile(border,card,header,parent,n,self.card_signature(n),initial=True)
    def update_profile(self,border,card,header,parent,n,sig,initial=False):
        old=None if initial else self.cards[n][4];story=n in PINNED;sel=n==self.selected
        i,b,warning,arrow=header._parts
        if initial or old[0]!=sig[0]:
            img=self.iconimg(sig[0]);i.config(image=img or '',text='' if img else ICONS.get(sig[0],'✥'))
        if initial or old[1]!=sig[1]:b.config(text=sig[1])
        if initial or old[9:11]!=sig[9:11]:
            if sig[9]:
                warning.config(text=sig[10]);warning.pack(fill='x',pady=(5,0))
            else:warning.pack_forget()
        if not story and (initial or old[3]!=sig[3]):
            r=header._remove;img=self.iconimg('trash');r.config(text='Confirm' if sig[3] else '',image='' if sig[3] else img,width=0 if sig[3] else img.width()+18,height=0 if sig[3] else img.height()+14,padx=10 if sig[3] else 0,pady=7 if sig[3] else 0)
        if initial or old[2]!=sel:
            border.outline=ACC if sel else EDGE;border.paint();arrow.config(image=self.iconimg('chevron-up' if sel else 'chevron-down'))
        if n==STORY and (initial or old[11]!=sig[11]):
            for c in card._notice.winfo_children():c.destroy()
            if self.story_notice and (not self.s.cfg['initialized'] or self.story_notice[0]=='conflict'):
                card._notice.pack(fill='x',after=header)
                self.fill_story_notice(card)
            else:card._notice.pack_forget()
        if not sel and card._detail is not None:
            card._detail.destroy();card._detail=None
        if sel:
            if card._detail is None:
                host=tk.Frame(card,bg=CARD);host.pack(fill='x',padx=8 if story else 0,pady=(0,7) if story else 0);card._detail=host
                if story:
                    c=tk.Canvas(host,bg=CARD,height=210,highlightthickness=0);self.story_canvas=c;c.pack(side='left',fill='both',expand=True);sb=ttk.Scrollbar(host,orient='vertical',command=c.yview,style='VPM.Vertical.TScrollbar');c.configure(yscrollcommand=sb.set);inside=tk.Frame(c,bg=CARD);wid=c.create_window((0,0),window=inside,anchor='nw');self.bind_scroll(c,inside,wid,sb,lambda:max(100,min(300,self.w.winfo_height()//3)))
                else:inside=host
                host._panel=self.details(inside,n)
            else:
                panel=card._detail._panel
                if n==MULTI:
                    if old[8:11]!=sig[8:11]:self.update_multiplayer(panel)
                elif old[4]!=sig[4] or old[6]!=sig[6] or old[13]!=sig[13] or panel._selected_id!=self.saveid:self.update_details(panel,n)
                elif not story and (old[5]!=sig[5] or old[7:11]!=sig[7:11] or old[12]!=sig[12]):self.update_mod_section(panel,n)
        self.cards[n]=(border,card,header,parent,sig)
    def fill_story_notice(self,card):
        if self.story_notice and (not self.s.cfg['initialized'] or self.story_notice[0]=='conflict'):
            kind,count=self.story_notice
            row=tk.Frame(card._notice,bg=CARD);row.pack(fill='x',padx=9,pady=(0,10))
            message={'detected':('Auto-detected save' if count==1 else 'Auto-detected saves'),'conflict':'Check VODKA save location','setup':'Finish save setup','empty':'No Vanilla saves listed','other':'Saves belong to another profile'}[kind]
            info={'detected':'Review and assign existing save data.','conflict':'The launcher and manager paths differ.','setup':'Review setup before your first launch.','empty':'Find a campaign or import a save.','other':'These are not a newly detected original campaign.'}[kind]
            text=tk.Frame(row,bg=CARD);text.pack(side='left',fill='x',expand=True)
            lbl=self.label(text,message,size=10,bold=True);lbl.config(fg=ACC if kind=='detected' else '#f2bb72');lbl.pack(fill='x')
            self.label(text,info,size=8,mut=True,wrap=255).pack(fill='x',pady=(3,0))
            self.btn(row,'Review',self.open_story_notice,ico='folder-open').pack(side='right',padx=(8,0))
    def details(self,p,n):
        panel=tk.Frame(p,bg=CARD);panel.pack(fill='x',padx=16,pady=(0,18))
        if n==MULTI:
            panel._selected_id=None;self.update_multiplayer(panel);return panel
        h=tk.Frame(panel,bg=CARD);h.pack(fill='x',pady=(6,10));self.label(h,'SAVE GAMES',size=9,mut=True,bold=True).pack(side='left');self.btn(h,'Import save',lambda:self.import_save(n),tip='Import save',ico='plus',icon_only=True).pack(side='right',padx=(6,0));self.btn(h,'▱',lambda:self.open_save_folder(n),tip='Open selected save folder').pack(side='right');panel._savecount=self.label(h,'',size=9,mut=True);panel._savecount.pack(side='right',padx=10)
        panel._rows=tk.Frame(panel,bg=CARD);panel._rows.pack(fill='x');panel._save_rows={}
        panel._more=self.btn(panel,'',self.toggle_more);panel._empty=self.label(panel,'No saves yet. Import one or start a new game.',size=9,mut=True,wrap=330)
        actions=tk.Frame(panel,bg=CARD);actions.pack(fill='x',pady=(8,5));panel._actions=actions;self.btn(actions,'New Save',lambda:self.new_save(n),tip='Create an independent blank save environment',ico='plus').pack(side='left')
        panel._hidden=self.btn(panel,'Restore hidden native saves',lambda:self.guard(lambda:self.s.restore_hidden(n)))
        if n!=STORY:
            panel._mod_section=tk.Frame(panel,bg=CARD);panel._mod_section.pack(fill='x');mroot=panel._mod_section
            tk.Frame(mroot,bg=EDGE,height=1).pack(fill='x',pady=(16,10));m=tk.Frame(mroot,bg=CARD);m.pack(fill='x',pady=(4,8))
            panel._modtoggle=self.btn(m,'⌄',self.toggle_mods,tip='Expand / collapse mods');panel._modtoggle.pack(side='left')
            heading=self.label(m,'MODS',size=9,mut=True,bold=True);heading.pack(side='left',padx=(10,7));heading.config(cursor='hand2');heading.bind('<Button-1>',lambda e:self.toggle_mods())
            panel._modcount=self.label(m,'',size=9,mut=True);panel._modcount.pack(side='left');panel._modcount.bind('<Button-1>',lambda e:self.toggle_mods())
            self.btn(m,'Import mod',lambda:self.add_mod(n),tip='Import mod',ico='plus',icon_only=True).pack(side='right',padx=(6,0));self.btn(m,'▱',lambda:openfolder(self.s.profile(n)/'mods'),tip='Open mod folder').pack(side='right')
            panel._required=None;panel._required_state=None
            if n in ('Sandbox','Multiplayer'):
                panel._required_host=tk.Frame(mroot,bg=CARD);panel._required_host.pack(fill='x',pady=(8,2))
                if n=='Sandbox':
                    panel._f4=self.label(mroot,'Press F4 in-game to open the Kerosene mod menu.',mut=True,size=9,wrap=420)
            panel._modlist=tk.Frame(mroot,bg=CARD);panel._modrows=tk.Frame(panel._modlist,bg=CARD);panel._modrows.pack(fill='x');panel._mod_widgets={};panel._nomods=self.label(panel._modrows,'No mods installed. Add trusted files or a ZIP.',mut=True,size=9,wrap=330)
            for widget in (mroot,m,heading,panel._modcount,panel._modlist,panel._modrows,panel._nomods):widget.bind('<Button-3>',lambda e:self.mod_menu(e,n))
        self.update_details(panel,n);return panel
    def update_multiplayer(self,panel):
        for w in panel.winfo_children():w.destroy()
        panel._selected_id=None
        self.label(panel,'Multiplayer progress is managed by the server where supported. VIMP manages its own mods.',mut=True,size=9,wrap=430).pack(fill='x',pady=(4,8))
        self.required_mod_button(panel,MULTI).pack(fill='x',pady=5)
        if not self.missing(MULTI):self.btn(panel,'Open VIMP folder',lambda:openfolder(Path(self.s.cfg['sixm']).parent),ico='folder-open').pack(fill='x',pady=5)
    def make_save_row(self,rows,n,e):
        r=tk.Frame(rows,bg=BLUE if self.saveid==e['id'] else CARD); radio=self.btn(r,'●' if self.saveid==e['id'] else '○',lambda e=e:self.pick(e),tip='Select save');radio.pack(side='left',padx=(10,10));names=tk.Frame(r,bg=r.cget('bg')); names.pack(side='left',fill='x',expand=True); field=self.entry(names,e['name'],lambda name,e=e:(self.s.rename_save(n,e,name),e.update(name=name.strip()),self.update_footer()));field.pack(fill='x',ipady=6);desc=self.label(names,'',size=8,mut=True);desc.pack(fill='x',pady=(4,0)); self.btn(r,'⇩',lambda e=e:self.export(n,e),tip='Export save ZIP').pack(side='left',padx=5); self.btn(r,'⧉',lambda e=e:self.clone(n,e),tip='Clone independent save set').pack(side='left'); self.btn(r,'×',lambda e=e:self.delete_save(n,e),tip='Delete or hide save').pack(side='left',padx=(6,10))
        r.bind('<Button-3>',lambda ev,e=e:self.save_menu(ev,n,e))
        names.bind('<Button-3>',lambda ev,e=e:self.save_menu(ev,n,e))
        return r,radio,field,desc,e
    def update_details(self,panel,n):
        entries=self.s.entries(n)
        if not any(e['id']==self.saveid for e in entries):self.saveid=entries[0]['id'] if entries else None
        self.set_text(panel._savecount,str(len(entries)))
        rows=panel._rows;visible=entries if self.more else entries[:5];ids=[e['id'] for e in visible]
        for k in list(panel._save_rows):
            if k not in ids:panel._save_rows.pop(k)[0].destroy()
        for j,e in enumerate(visible):
            k=e['id']
            if k not in panel._save_rows:panel._save_rows[k]=self.make_save_row(rows,n,dict(e))
            r,radio,field,desc,stored=panel._save_rows[k]
            if field.get()!=e['name'] and self.w.focus_get() is not field:field.set_value(e['name'])
            stored.update(e);self.set_text(desc,e['folder']+(' · Latest' if j==0 else '')+(' · Copy' if e['snapshot'] else ''))
        # Repack only if order or membership actually changed, not on mod toggles.
        if rows.pack_slaves()!=[panel._save_rows[k][0] for k in ids]:
            self.order_packed([panel._save_rows[k][0] for k in ids],fill='x',pady=6,ipady=8)
        self.save_widgets={k:row[:2] for k,row in panel._save_rows.items()};self.paint_save_selection();panel._selected_id=self.saveid
        self.set_text(panel._more,'Show less' if self.more else f'···  Show {len(entries)-5} more saves')
        self.show_packed(panel._more,len(entries)>5,fill='x',pady=3,before=panel._actions)
        self.show_packed(panel._empty,not entries,fill='x',pady=4,before=panel._actions)
        opts={'fill':'x','pady':2}
        if n!=STORY:opts['before']=panel._mod_section
        self.show_packed(panel._hidden,bool(self.s.cfg['profiles'][n].get('hidden')),**opts)
        if n!=STORY:self.update_mod_section(panel,n)
    @staticmethod
    def order_packed(widgets,**opts):
        previous=None
        for widget in widgets:
            if not widget.winfo_manager():widget.pack(**opts)
            siblings=widget.master.pack_slaves();idx=siblings.index(widget)
            if previous is None and idx!=0:widget.pack_configure(before=siblings[0])
            elif previous is not None and (idx==0 or siblings[idx-1] is not previous):widget.pack_configure(after=previous)
            previous=widget
    @staticmethod
    def set_text(widget,text):
        if widget.cget('text')!=text:widget.config(text=text)
    @staticmethod
    def show_packed(widget,show,**opts):
        if show and not widget.winfo_manager():widget.pack(**opts)
        elif not show and widget.winfo_manager():widget.pack_forget()
    def update_mod_section(self,panel,n):
        mods=self.s.mods(n);disabled=self.s.cfg['profiles'][n]['disabled'];self.set_text(panel._modcount,f'{sum(q.name not in disabled for q in mods)} enabled')
        arrow=self.iconimg('chevron-up' if self.modopen else 'chevron-down')
        if panel._modtoggle.cget('image')!=str(arrow):panel._modtoggle.config(image=arrow)
        if n in ('Sandbox','Multiplayer'):
            state=(bool(self.s.required_mod(n,include_disabled=True)) if n=='Sandbox' else not self.missing(n),self.missing(n),self.mod_warning(n))
            if panel._required_state!=state:
                # Keep the surrounding section intact; only the install/status action changes.
                if panel._required:panel._required.destroy()
                panel._required=self.required_mod_button(panel._required_host,n);panel._required.pack(side='right');panel._required_state=state
        if n=='Sandbox':
            opts={'fill':'x','pady':(4,8)}
            if panel._modlist.winfo_manager():opts['before']=panel._modlist
            self.show_packed(panel._f4,not self.missing(n),**opts)
        keys=[q.name for q in mods]
        for key in list(panel._mod_widgets):
            if key not in keys:panel._mod_widgets.pop(key)[0].destroy()
        for q in mods:
            on=q.name not in disabled
            if q.name not in panel._mod_widgets:
                line=tk.Frame(panel._modrows,bg=CARD);v=tk.BooleanVar(value=on)
                cb=tk.Checkbutton(line,text='  '+q.name,variable=v,command=lambda q=q,v=v:self.mod_toggle(n,q.name,v.get()),image=self.iconimg('checkbox-off'),selectimage=self.iconimg('checkbox-on'),compound='left',indicatoron=False,offrelief='flat',relief='flat',overrelief='flat',bd=0,highlightthickness=1,highlightbackground=CARD,highlightcolor=ACC,bg=CARD,fg=FG,activebackground=BLUE,activeforeground=FG,selectcolor=CARD,font=('Segoe UI',13),anchor='w',padx=7,pady=8,cursor='hand2',takefocus=True)
                cb.pack(side='left',fill='x',expand=True);self.btn(line,'×',lambda q=q:self.mod_remove(n,q),tip='Archive mod').pack(side='right',padx=(8,0));panel._mod_widgets[q.name]=(line,v,cb)
                for widget in (line,*line.winfo_children()):widget.bind('<Button-3>',lambda e,name=q.name:self.mod_menu(e,n,name))
            line,v,cb=panel._mod_widgets[q.name]
            if v.get()!=on:v.set(on)
        self.show_packed(panel._nomods,not mods,fill='x',pady=4)
        if mods and panel._modrows.pack_slaves()!=[panel._mod_widgets[k][0] for k in keys]:
            self.order_packed([panel._mod_widgets[key][0] for key in keys],fill='x',pady=7)
        self.show_packed(panel._modlist,self.modopen,fill='x')
    def pick(self,e):
        self.w.focus_set();self.saveid=e['id'];self.paint_save_selection();self.update_footer()
        card=self.cards.get(self.selected)
        if card and card[1]._detail:card[1]._detail._panel._selected_id=self.saveid
    def paint_save_selection(self):
        for k,(r,b) in self.save_widgets.items():
            if r.winfo_exists():
                bg=BLUE if k==self.saveid else CARD
                if r.cget('bg')==bg:continue
                r.config(bg=bg);b.config(image=self.iconimg('radio-on' if k==self.saveid else 'radio-off'));
                for c in r.winfo_children():
                    if isinstance(c,tk.Frame):
                        c.config(bg=bg)
                        for l in c.winfo_children():
                            if isinstance(l,tk.Label):l.config(bg=bg)
    def toggle_more(self):self.more=not self.more; self.render()
    def toggle_mods(self):self.modopen=not self.modopen; self.render()
    def live_guard(self,n,e=None):
        a=self.s.cfg.get('active') or {}
        if a.get('profile')==n and (e is None or a.get('snapshot')==e.get('snapshot')):assert_closed()
    def export(self,n,e):
        path=filedialog.asksaveasfilename(parent=self.w,defaultextension='.zip',filetypes=[('ZIP','*.zip')],initialfile='save.zip')
        if path:self.run_job('Exporting save',lambda:(self.live_guard(n,e),self.s.export(n,e,path)))
    def clone(self,n,e,dest=None):self.run_job('Cloning save',lambda:(self.live_guard(n,e),self.s.clone(n,e,dest)))
    def open_save_folder(self,n):
        def go():
            e=next((e for e in self.s.entries(n) if e['id']==self.saveid),None)
            if e:
                p=self.s.entry_data(n,e)/e['slot']
                if not p.is_dir():p=self.s.entry_data(n,e)/'saves'
                if not p.is_dir():p=self.s.entry_data(n,e)
            else:
                a=self.s.cfg.get('active') or {};p=(Path(self.s.cfg['paths']['title']) if a.get('profile')==n and not a.get('snapshot') else self.s.data(n))/'saves'
            if not p.is_dir():
                if not e and (self.s.cfg.get('active') or {}).get('profile')!=n:p=self.s.data(n)/'saves';p.mkdir(parents=True,exist_ok=True)
                else:p=self.s.profile(n)
            openfolder(p)
        self.guard(go,False)
    def path_entry(self,parent,var,**kw):
        return tk.Entry(parent,textvariable=var,bg=BG,fg=FG,insertbackground=FG,relief='flat',highlightthickness=1,highlightbackground=EDGE,highlightcolor=ACC,font=('Segoe UI',13),**kw)
    def choose_path(self,parent,var,mod=False):
        raw=os.path.expandvars(var.get().strip().strip('"'))
        candidate=Path(raw).expanduser() if raw else Path(self.s.cfg.get('last_browse',{}).get('mod' if mod else 'save',str(Path.home()/'Downloads')))
        initial=candidate if candidate.is_dir() else candidate.parent if candidate.parent.is_dir() else Path.home()
        try:
            if os.name=='nt':
                parent.update_idletasks();result=native_picker.pick(parent.winfo_id(),initial,mod)
            else:result=filedialog.askopenfilename(parent=parent,initialdir=str(initial),title='Choose archive or plugin')
        except Exception as ex:
            messagebox.showwarning('Native file picker',str(ex)+'\nOpening the standard file picker instead. You can also paste or drop a folder path.',parent=parent);result=filedialog.askopenfilename(parent=parent,initialdir=str(initial),title='Choose archive or plugin')
        if result:
            var.set(result);p=Path(result);self.s.cfg.setdefault('last_browse',{})['mod' if mod else 'save']=str(p if p.is_dir() else p.parent);self.s.save()
    def native_pick(self,parent,var,mod=False,folder=False):
        raw=os.path.expandvars(var.get().strip().strip('"'))
        candidate=Path(raw).expanduser() if raw else Path(self.s.cfg.get('last_browse',{}).get('mod' if mod else 'save',str(Path.home()/'Downloads')))
        initial=candidate if candidate.is_dir() else candidate.parent if candidate.parent.is_dir() else Path.home()
        opts={'parent':parent,'initialdir':str(initial)}
        if folder:result=filedialog.askdirectory(title='Choose mod folder' if mod else 'Choose save folder',mustexist=True,**opts)
        else:
            types=[('Supported mod files','*.zip *.dll *.asi'),('ZIP archives','*.zip'),('All files','*.*')] if mod else [('ZIP archives','*.zip'),('All files','*.*')]
            result=filedialog.askopenfilename(title='Choose mod file' if mod else 'Choose save archive',filetypes=types,**opts)
        if result:
            var.set(result);p=Path(result);self.s.cfg.setdefault('last_browse',{})['mod' if mod else 'save']=str(p if p.is_dir() else p.parent);self.s.save()
    def attach_drop(self,dialog,var,mod=False):
        def dropped(paths):
            if len(paths)!=1:messagebox.showinfo('Import','Drop one file or folder at a time.',parent=dialog);return
            q=Path(paths[0]);allowed=('.zip','.dll','.asi') if mod else ('.zip',)
            if not (q.is_dir() or q.is_file() and q.suffix.lower() in allowed):messagebox.showinfo('Import','Choose a supported archive, plugin or folder.',parent=dialog);return
            var.set(str(q))
        try:return native_drop.attach(dialog,dropped)
        except Exception:return False  # native picker remains available
    def import_save(self,n):
        d=self.dialog('Import save');f=tk.Frame(d,bg=CARD);f.pack(padx=16,pady=16,fill='both');self.label(f,'ZIP archive or save folder',bold=True).pack(fill='x');v=tk.StringVar();r=tk.Frame(f,bg=CARD);r.pack(fill='x',pady=10);en=self.path_entry(r,v,width=43);en.pack(side='left',fill='x',expand=True,ipady=6);self.btn(r,'Browse',lambda:self.choose_path(d,v),ico='folder-open').pack(side='right',padx=(6,0));self.label(f,'Paste a path, browse for a file/folder, or drop one here. The type is detected automatically.',mut=True,size=9).pack(fill='x',pady=(0,10))
        def go():
            try:
                path=Path(os.path.expandvars(v.get().strip().strip('"'))).expanduser();
                if not v.get().strip():raise ValueError('Enter a save path.')
                assert_closed() if self.s.cfg.get('paths') and path.resolve().is_relative_to(Path(self.s.cfg['paths']['title']).resolve()) else None
                def done(sn):
                    self.saveid='snapshot:'+sn;d.destroy();self.scan_story_notice()
                def work():
                    if self.s.cfg.get('paths') and path.resolve().is_relative_to(Path(self.s.cfg['paths']['title']).resolve()):assert_closed()
                    return self.s.import_save(n,path)
                self.run_job('Importing save',work,done,d)
            except Exception as e:messagebox.showerror('Import save',str(e),parent=d)
        self.btn(f,'Import save',go,primary=True).pack(fill='x');self.btn(f,'Import Current Save',lambda:(d.destroy(),self.import_current(n)),ico='download').pack(fill='x',pady=(10,0));self.btn(f,'Starter Save · Free Roam',lambda:self.import_starter(n,d),ico='gamepad-2').pack(fill='x',pady=(8,0));self.btn(f,'Cancel',d.destroy).pack(fill='x',pady=(8,0));self.show_dialog(d);self.attach_drop(d,v);en.focus_set()
    def import_starter(self,n,d):
        if not starter.ARCHIVE.is_file():messagebox.showinfo('Starter save unavailable','This public source package does not include third-party save data. Import your own Free Roam ZIP using Browse.',parent=d);return
        if not messagebox.askyesno('Import Free Roam?', 'Add an independent copy of the bundled Free Roam save? It includes its original save set and game settings. Existing saves will not be replaced.',parent=d):return
        def done(sn):
            d.destroy();self.selected=n;self.saveid='snapshot:'+sn;self.more=True;self.scan_story_notice();self.status.config(text='Free Roam imported')
        self.run_job('Importing Free Roam',lambda:starter.import_free_roam(self.s,n),done,d)
    def new_save(self,n):
        def go():
            sn=self.s.new_save(n);self.saveid='snapshot:'+sn;self.more=True
            self.status.config(text='New save environment ready · Start VODKA to create progress in game.')
        self.guard(go)
    def import_current(self,n):
        def inspect():
            assert_closed()
            if self.path_conflict():raise ValueError('VODKA live save location differs from the manager. Verify the data path first.')
            if (self.s.root/'transaction.json').exists():raise ValueError('Recover interrupted switch first.')
            title,_,_=self.s.paths();found=slots(title)
            return title,found,self.s.current_save_matches() if found else (),save_fingerprint(title) if found else None
        def reviewed(result):
            title,found,owners,before=result
            if not found:
                messagebox.showinfo('No current save','No saved game was detected in the configured live VODKA folder. Save in game first, or import a ZIP or folder.',parent=self.w);return
            if owners and not messagebox.askyesno('Save already in a profile','The current save belongs to or matches: '+', '.join(display_name(x) for x in owners)+'.\n\nImport another independent copy into '+display_name(n)+' anyway? Original files will remain unchanged.',parent=self.w):return
            def work():
                assert_closed()
                if self.path_conflict() or before!=save_fingerprint(title):raise ValueError('Live save changed during review. Try again.')
                if not self.s.cfg['initialized']:self.s.setup_assign({k:None for k,_,_ in found})
                return self.s.import_current(n)
            def done(sn):
                self.selected=n;self.saveid='snapshot:'+sn;self.more=True;self.scan_story_notice();self.status.config(text='Current save imported · Original files untouched')
            self.run_job('Importing current save',work,done)
        self.run_job('Checking current save',inspect,reviewed)
    def delete_save(self,n,e):
        d=self.dialog('Confirm?');f=tk.Frame(d,bg=CARD);f.pack(padx=20,pady=18,fill='both');self.label(f,'Delete this save?',size=15,bold=True).pack(fill='x');self.label(f,e['name'],bold=True).pack(fill='x',pady=(12,2));self.label(f,e['folder'],size=9,mut=True).pack(fill='x');desc='This independent snapshot will be moved to the recoverable archive.' if e['snapshot'] else 'This native slot will be hidden in the manager, not erased from the game. Xbox containers share metadata. You can restore hidden saves or delete the slot in-game.';self.label(f,desc,wrap=350,mut=True).pack(fill='x',pady=12);r=tk.Frame(f,bg=CARD);r.pack(fill='x');self.btn(r,'Cancel',d.destroy).pack(side='left')
        def go():
            try:self.live_guard(n,e);self.s.delete_save(n,e);d.destroy();self.scan_story_notice();self.render()
            except Exception as ex:messagebox.showerror('Delete save',str(ex),parent=d)
        b=self.btn(r,'Confirm?',go);b.config(bg='#913e4d',activebackground='#b34b5d');b.pack(side='right');self.show_dialog(d)
    def save_menu(self,ev,n,e):
        m=tk.Menu(self.w,tearoff=False); m.add_command(label='Open save location',command=lambda:openfolder(self.s.entry_data(n,e)/e['slot'])); sub=tk.Menu(m,tearoff=False)
        for dest in self.s.available_profiles():
            if dest!=n and dest!=MULTI:sub.add_command(label=display_name(dest),command=lambda dest=dest:self.clone(n,e,dest))
        m.add_cascade(label='Clone to profile',menu=sub);m.add_command(label='Delete / hide save',command=lambda:self.delete_save(n,e)); m.tk_popup(ev.x_root,ev.y_root)
    def add_mod(self,n):
        if n in PINNED:return
        d=self.dialog('Import mod · '+n);f=tk.Frame(d,bg=CARD);f.pack(padx=22,pady=22,fill='both',expand=True)
        self.label(f,'Import mod',size=17,bold=True).pack(fill='x')
        self.label(f,'Choose a trusted ZIP, DLL, ASI or prepared mod folder. The manager copies it into '+n+' only. No installers or scripts are executed. You can also drop a file or folder here.',mut=True,wrap=440).pack(fill='x',pady=12)
        v=tk.StringVar();r=tk.Frame(f,bg=CARD);r.pack(fill='x',pady=10);en=self.path_entry(r,v,width=34);en.pack(side='left',fill='x',expand=True,ipady=7);self.btn(r,'Browse',lambda:self.choose_path(d,v,mod=True),ico='folder-open').pack(side='right',padx=(8,0))
        def go():
            try:
                raw=v.get().strip().strip('"')
                if not raw:raise ValueError('Enter or browse for a mod path.')
                path=Path(os.path.expandvars(raw)).expanduser()
                if self.s.cfg.get('paths') and path.resolve().is_relative_to(Path(self.s.cfg['paths']['runtime']).parent.resolve()):assert_closed()
                package=self.s.profile(n)/'mods'/keyname(path.stem if path.is_file() else path.name)
                replace=package.exists()
                if replace and not messagebox.askyesno('Replace existing mod?', 'Keep the previous package in recovery and replace it with this import? Cancel leaves it unchanged.',parent=d):return
                def done(_):
                    d.destroy();self.modopen=True;self.status.config(text='Mod imported into '+n+' · Ready')
                def work():
                    if self.s.cfg.get('paths') and path.resolve().is_relative_to(Path(self.s.cfg['paths']['runtime']).parent.resolve()):assert_closed()
                    return self.s.add_mod(n,path,replace=replace)
                self.run_job('Importing mod',work,done,d)
            except Exception as ex:messagebox.showerror('Import mod',str(ex),parent=d)
        self.btn(f,'Import mod',go,primary=True).pack(fill='x',pady=(10,5));self.btn(f,'Cancel',d.destroy).pack(fill='x',pady=5);self.show_dialog(d);self.attach_drop(d,v,mod=True);en.focus_set()
    def mod_toggle(self,n,name,on):
        meta=self.s.cfg['profiles'][n];a=meta['disabled'];meta['disabled']=[x for x in a if x!=name]+([] if on else [name])
        try:self.s.save()
        except Exception as ex:
            meta['disabled']=a;self.error(ex)
            card=self.cards.get(n)
            if card and card[1]._detail:self.update_mod_section(card[1]._detail._panel,n)
        self.render()
    def mod_menu(self,event,n,name=None):
        if n in PINNED or self.file_busy or self.six_busy:return 'break'
        m=tk.Menu(self.w,tearoff=False)
        if name is not None:
            m.add_command(label='Copy',command=lambda:self.copy_mod(n,name))
            m.add_command(label='Cut',command=lambda:self.copy_mod(n,name,move=True))
        m.add_command(label='Paste',state='normal' if self.mod_clipboard else 'disabled',command=lambda:self.paste_mod(n))
        if name is not None:
            m.add_separator()
            try:files=self.s.mod_settings(n,name)
            except (ValueError,OSError):files=[]
            if len(files)==1:m.add_command(label='Mod Settings',command=lambda f=files[0]:self.open_mod_settings(n,name,f))
            elif files:
                sub=tk.Menu(m,tearoff=False)
                root=self.s.mod_path(n,name)
                for f in files:sub.add_command(label=str(f.relative_to(root)),command=lambda f=f:self.open_mod_settings(n,name,f))
                m.add_cascade(label='Mod Settings',menu=sub)
            m.add_command(label='Open mod folder',command=lambda:self.guard(lambda:openfolder(self.s.mod_path(n,name) if self.s.mod_path(n,name).is_dir() else self.s.mod_path(n,name).parent),False))
            on=name not in self.s.cfg['profiles'][n]['disabled']
            m.add_command(label='Disable' if on else 'Enable',command=lambda:self.mod_toggle(n,name,not on))
            m.add_separator();m.add_command(label='Delete',command=lambda:self.mod_remove(n,self.s.profile(n)/'mods'/name))
        else:m.add_command(label='Import mod',command=lambda:self.add_mod(n))
        try:m.tk_popup(event.x_root,event.y_root)
        finally:m.grab_release()
        return 'break'
    def copy_mod(self,n,name,move=False):
        try:
            self.s.mod_path(n,name);self.mod_clipboard=(n,name,move)
            self.status.config(text=('Cut ' if move else 'Copied ')+name+' · Right-click another profile or its Mods section and Paste')
        except Exception as ex:self.error(ex)
    def paste_mod(self,n):
        if not self.mod_clipboard or n in PINNED:return
        source,name,move=self.mod_clipboard
        if self.file_busy or self.six_busy:return
        try:
            self.s.mod_path(source,name)
            if any(q.name.casefold()==name.casefold() for q in self.s.mods(n)):
                messagebox.showinfo('Paste mod','Mod already installed in profile: '+n,parent=self.w);return
            def done(_):
                if move:self.mod_clipboard=None
                self.modopen=True;self.status.config(text=('Moved ' if move else 'Copied ')+name+' to '+n+' · Deploy to apply')
            self.run_job('Moving mod' if move else 'Copying mod',lambda:(assert_closed(),self.s.transfer_mod(source,name,n,move))[1],done)
        except Exception as ex:self.error(ex)
    def open_mod_settings(self,n,name,path):
        try:
            assert_closed()
            if path not in self.s.mod_settings(n,name):raise ValueError('The INI file is no longer present in this mod package.')
            if os.name=='nt':
                editor=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'notepad.exe'
                win_runtime.launch_external(editor,os.environ,args=(path,))
            else:subprocess.Popen(['xdg-open',str(path)])
            self.status.config(text='Editing '+path.name+' in '+n+' · Deploy to apply changes')
        except Exception as ex:self.error(ex)
    def mod_remove(self,n,q):
        if messagebox.askyesno('Delete mod',f'Delete {q.name} from {n}? The package will be kept in Backups & recovery.',parent=self.w):
            def done(_):
                if self.mod_clipboard and self.mod_clipboard[:2]==(n,q.name):self.mod_clipboard=None
                self.status.config(text='Mod archived · Deploy to apply')
            self.run_job('Archiving mod',lambda:(assert_closed(),self.s.archive_mod(n,q.name))[1],done)
    def remove(self,n):
        if self.confirm!=('remove',n):self.confirm=('remove',n); self.render();return
        self.confirm=None; self.guard(lambda:self.s.remove(n));
    def newprofile(self,parent=None,oncreated=None):
        d=self.dialog('New profile',parent);d.resizable(False,False); f=tk.Frame(d,bg=CARD); f.pack(padx=16,pady=16,fill='both'); r=tk.Frame(f,bg=CARD); r.pack(fill='x'); icon=tk.StringVar(value='gamepad-2'); name=tk.StringVar()
        self.label(r,'Icon:',mut=True).pack(side='left'); ib=self.btn(r,ICONS[icon.get()],lambda:picker()); ib.config(image=self.iconimg(icon.get()),text=''); ib.pack(side='left',padx=(5,12)); self.label(r,'Name:',mut=True).pack(side='left'); ent=tk.Entry(r,textvariable=name,width=25,font=('Segoe UI',14)); ent.pack(side='left',padx=5); ent.focus_set()
        def reset(*args):create.config(text='Create profile')
        def picker():
            t=self.dialog('Choose icon',d)
            def choose(k):icon.set(k); ib.config(image=self.iconimg(k),text=''); reset(); t.destroy();d.grab_set()
            for j,(k,v) in enumerate(ICONS.items()):
                b=self.btn(t,v,lambda k=k:choose(k),tip=k);b.config(image=self.iconimg(k),text='');b.grid(row=j//5,column=j%5,padx=4,pady=4,ipadx=6,ipady=4)
            t.protocol('WM_DELETE_WINDOW',lambda:(t.destroy(),d.grab_set()));self.show_dialog(t)
        def go():
            try:
                n=keyname(name.get())
                if any(x.casefold()==n.casefold() for x in self.s.cfg['profiles']):raise ValueError('Profile already exists.')
                self.s.create(n,icon.get());d.destroy();self.render()
                if parent:parent.grab_set()
                if oncreated:oncreated(n)
            except Exception as e:messagebox.showerror('New profile',str(e),parent=d)
        create=self.btn(f,'Create profile',go,primary=True);create.pack(fill='x',pady=(15,0)); name.trace_add('write',reset);self.btn(f,'Cancel',lambda:(d.destroy(),parent.grab_set()) if parent else d.destroy()).pack(fill='x',pady=(8,0));ent.bind('<Return>',lambda e:go());d.protocol('WM_DELETE_WINDOW',lambda:(d.destroy(),parent.grab_set()) if parent else d.destroy());self.show_dialog(d);ent.focus_set()
    def group(self,parent,g):
        box=tk.Frame(parent,bg=EDGE,padx=1,pady=1);box.pack(fill='x',pady=(0,6)); card=tk.Frame(box,bg=CARD);card.pack(fill='x');h=tk.Frame(card,bg=CARD);h.pack(fill='x',padx=9,pady=7)
        tk.Label(h,image=self.iconimg('folder-open'),bg=CARD).pack(side='left',padx=(0,5)); self.entry(h,g['title'],lambda v:(g.update(title=v),self.s.save())).pack(side='left',fill='x',expand=True); self.label(h,str(len(g['children'])),size=9,mut=True).pack(side='left',padx=5);self.btn(h,'⌄' if g.get('collapsed') else '⌃',lambda:self.group_toggle(g)).pack(side='right');self.targets.append((g,h,parent))
        if not g.get('collapsed'):
            inner=tk.Frame(card,bg=CARD);inner.pack(fill='x',padx=(16,5),pady=(0,4))
            for n in g['children']:self.profile(inner,n)
    def group_toggle(self,g):
        g['collapsed']=not g.get('collapsed',False)
        if g['collapsed'] and self.selected in g['children']:self.selected=None;self.saveid=None
        self.s.save();self.render()
    def required_mod_button(self,parent,n):
        name='Kerosene' if n=='Sandbox' else 'VIMP'
        installed=bool(self.s.required_mod(n,include_disabled=True)) if n=='Sandbox' else not self.missing(n)
        if installed:
            disabled=self.missing(n)
            b=self.btn(parent,name+' installed'+(' · Disabled' if disabled else ''),lambda:self.check_mod_updates(n),ico='check',tip='Check for updates')
            b.config(fg=('#f2bb72' if self.mod_warning(n) else MUT) if disabled else ACC)
            return b
        return self.btn(parent,'Install / locate '+name,self.install_kerosene if n=='Sandbox' else self.install_sixm,ico='download')
    def mod_binary(self,n):
        if n=='Multiplayer':
            p=self.s.cfg.get('sixm','');return Path(p) if p else None
        q=self.s.required_mod(n,include_disabled=True)
        if not q:return None
        files=[f for f in ([q] if q.is_file() else q.rglob('*')) if f.is_file() and f.suffix.casefold() in ('.asi','.dll') and 'kerosene' in f.stem.casefold()];return next((f for f in files if f.name.casefold()=='kerosene.asi'),files[0] if files else None)
    def check_mod_updates(self,n):
        name='Kerosene' if n=='Sandbox' else 'VIMP';project='Kerosene' if n=='Sandbox' else 'VIMP'
        d=self.dialog(name+' · Updates');f=tk.Frame(d,bg=CARD);f.pack(padx=24,pady=24,fill='both',expand=True)
        self.label(f,project+' installed',size=17,bold=True).pack(fill='x');self.label(f,'Check the official project for newer releases. Nothing is installed or replaced automatically.',mut=True,wrap=420).pack(fill='x',pady=(10,14))
        status=self.label(f,'Installed version: not checked',wrap=420);status.pack(fill='x',pady=5)
        remote=self.label(f,'Latest release: not checked',wrap=420);remote.pack(fill='x',pady=5)
        msg=self.label(f,'',mut=True,wrap=420);msg.pack(fill='x',pady=8)
        url=[kerosene.RELEASE if n=='Sandbox' else 'https://github.com/'+sixm.REPOSITORY+'/releases'];events=queue.Queue()
        def poll():
            if not d.winfo_exists():return
            try:kind,value=events.get_nowait()
            except queue.Empty:d.after(100,poll);return
            if kind=='error':
                installed,error=value;status.config(text='Installed version: '+(installed or 'Unknown'));msg.config(text='Update check failed: '+str(error))
            else:
                installed,latest,link=value;url[0]=link
                status.config(text='Installed version: '+(installed or 'Unknown'))
                remote.config(text='Latest release: '+latest);msg.config(text=mod_updates.comparison(installed,latest))
            check.config(state='normal')
        def start():
            binary=self.mod_binary(n);record=self.s.cfg.get('mod_versions',{}).get(n);check.config(state='disabled');msg.config(text='Checking official release…')
            def worker():
                installed=None
                try:
                    installed=mod_updates.installed_version(binary,record)
                    if n=='Sandbox' and not installed:installed=mod_updates.kerosene_version(binary,self.s.root/'downloads')
                    latest,link=(mod_updates.latest_kerosene if n=='Sandbox' else mod_updates.latest_sixm)()
                    events.put(('ok',(installed,latest,link)))
                except Exception as ex:events.put(('error',(installed,ex)))
            threading.Thread(target=worker,daemon=True).start();d.after(100,poll)
        check=self.btn(f,'Check for updates',start,primary=True,ico='refresh');check.pack(fill='x',pady=5)
        self.btn(f,'View official release',lambda:webbrowser.open(url[0])).pack(fill='x',pady=5)
        if n=='Multiplayer':self.btn(f,'Download / update VIMP',lambda:(d.destroy(),self.install_sixm(update=True))).pack(fill='x',pady=5)
        else:
            self.btn(f,'Download / update Kerosene',lambda:(d.destroy(),self.install_kerosene())).pack(fill='x',pady=5)
            self.btn(f,'Open installed mod folder',lambda:openfolder(self.s.profile(n)/'mods'),ico='folder-open').pack(fill='x',pady=5)
            self.btn(f,'Mod project / installation guide',lambda:webbrowser.open('https://kerosene.gg/docs/')).pack(fill='x',pady=5)
        self.btn(f,'Close',d.destroy).pack(fill='x',pady=5);self.show_dialog(d);start()
    def detect_sixm(self):
        p=self.s.cfg.get('sixm','')
        if p and Path(p).is_file():return True
        found=sixm.locate()
        if len(found)==1:self.s.cfg['sixm']=str(found[0]);self.s.save();return True
        return False
    def missing(self,n):
        if n=='Sandbox':return not bool(self.s.required_mod(n))
        if n=='Multiplayer':
            p=self.s.cfg.get('sixm','');return not (p and Path(p).is_file())
        return False
    def external_kerosene(self):
        p=self.s.cfg.get('paths',{}).get('runtime')
        if not p:return False
        r=Path(p).parent
        return all(q.is_file() for q in (r/'mods'/'Kerosene.asi',r/'mods'/'ViceHook.dll',r/'xinput1_4.dll'))
    def mod_warning(self,n):
        return self.missing(n) and not (n=='Sandbox' and self.s.cfg['profiles'][n].get('kerosene_warning_dismissed',False))
    def set_kerosene_warning(self,enabled):
        meta=self.s.cfg['profiles']['Sandbox'];old=meta.get('kerosene_warning_dismissed',False)
        meta['kerosene_warning_dismissed']=not enabled
        try:self.s.save()
        except Exception:
            meta['kerosene_warning_dismissed']=old;raise
        self.render()
    def warning_text(self,n):
        if n=='Sandbox' and self.external_kerosene():return '!  Kerosene found outside Sandbox · copy to profile'
        return '!  '+('Kerosene' if n=='Sandbox' else 'VIMP')+' not installed / enabled'
    def prompt_missing(self,n,on_continue=None):
        if self.file_busy or self.w.grab_current() is not None:return
        if n=='Multiplayer' and self.detect_sixm():self.render();return
        if not self.mod_warning(n):return
        name='Kerosene' if n=='Sandbox' else 'VIMP'
        desc=name+(' (God Mode/Client Menu)' if n=='Sandbox' else ' (Multiplayer Mod)')
        d=self.dialog(name+(' optional' if n=='Sandbox' else ' required'));f=tk.Frame(d,bg=CARD);f.pack(padx=24,pady=24,fill='both')
        t=self.label(f,'!  '+desc+' is not ready',size=16,bold=True);t.config(fg='#f2bb72');t.pack(fill='x')
        message=('Kerosene is optional. You can play Sandbox without it, with your other enabled mods. Dismiss the reminder or install / enable Kerosene.' if n=='Sandbox' else 'Install or locate VIMP to use the multiplayer profile.')
        if n=='Sandbox' and self.external_kerosene():message+=' Kerosene was also detected in the live VODKA installation.'
        self.label(f,message,mut=True,wrap=350).pack(fill='x',pady=14)
        def go():d.destroy();(self.install_kerosene if n=='Sandbox' else self.install_sixm)()
        self.btn(f,'Install / locate '+name,go,primary=True,ico='download').pack(fill='x',pady=5)
        if n=='Sandbox':
            def dismiss():
                d.destroy();self.set_kerosene_warning(False)
                if on_continue:self.w.after_idle(on_continue)
            self.btn(f,'Continue without Kerosene',dismiss).pack(fill='x',pady=5)
        self.btn(f,'Cancel',d.destroy).pack(fill='x',pady=5);self.show_dialog(d)
    def install_kerosene(self):
        if self.six_busy:return
        d=self.dialog('Sandbox · Kerosene');f=tk.Frame(d,bg=CARD);f.pack(padx=24,pady=24,fill='both',expand=True);self.label(f,'Kerosene',size=18,bold=True).pack(fill='x');self.label(f,'Download the original LARP ZIP for VODKA. It is verified and copied into Sandbox only; no batch files are executed.',mut=True,wrap=420).pack(fill='x',pady=12);msg=self.label(f,'Choose an installation method.',mut=True,wrap=420);msg.pack(fill='x',pady=10);bar=ttk.Progressbar(f,maximum=100);bar.pack(fill='x',pady=8);events=queue.Queue();cancel=threading.Event()
        def busy(on):
            self.six_busy=on
            for b in (auto,local,manual,adopt_button):b.config(state='disabled' if on else 'normal')
            auto.config(bg=EDGE if on else ACC,highlightbackground=EDGE if on else ACC)
            self.update_footer()
            done.config(text='Cancel download' if on else 'Close')
        def close():
            if self.six_busy:cancel.set();msg.config(text='Canceling download…');return
            d.destroy();self.render()
        def install(path,verified=False):
            # Do not execute any archive-provided installer. Validate the required payload first.
            replace=(self.s.profile('Sandbox')/'mods'/'Kerosene').exists()
            if replace and not messagebox.askyesno('Replace Kerosene?', 'Archive the current package and install this version into Sandbox? Redeploy after updating.',parent=d):busy(False);return
            self.s.add_kerosene(path,replace=replace)
            if verified:
                version=Path(path).name.removeprefix('Kerosene-').removesuffix('-larp.zip');binary=self.mod_binary('Sandbox')
                if binary and mod_updates.version_key(version):self.s.cfg.setdefault('mod_versions',{})['Sandbox']={'version':version,'sha256':mod_updates.digest(binary)};self.s.save()
            self.six_busy=False;d.destroy();self.render();self.status.config(text='Kerosene is ready for Sandbox.')
        def browse():
            x=filedialog.askopenfilename(parent=d,filetypes=[('LARP ZIP','*.zip')]);
            if x:
                try:install(x)
                except Exception as ex:msg.config(text=str(ex))
        def poll():
            try:
                while True:
                    kind,value=events.get_nowait()
                    if kind=='progress':bar.config(value=value[0]*100/value[1]);msg.config(text=f'Downloading · {value[0]/1048576:.1f} / {value[1]/1048576:.1f} MB')
                    elif kind=='error':busy(False);msg.config(text=str(value));return
                    else:
                        path,digest=value
                        if cancel.is_set():busy(False);msg.config(text='Canceled.');return
                        if messagebox.askyesno('Install Kerosene?',f'Verified download: {path.name}\nSHA-256: {digest}\nInstall this native mod into Sandbox?',parent=d):
                            try:install(path,verified=True)
                            except Exception as ex:busy(False);msg.config(text=str(ex))
                        else:busy(False);msg.config(text='Verified download retained. Installation canceled.')
                        return
            except queue.Empty:d.after(120,poll)
        def start():
            if self.six_busy:return
            cancel.clear();busy(True);bar.config(value=0);msg.config(text='Checking official release…')
            def worker():
                try:events.put(('ok',kerosene.download(self.s.root/'downloads',lambda n,t:events.put(('progress',(n,t))),cancel.is_set)))
                except Exception as ex:events.put(('error',ex))
            threading.Thread(target=worker,daemon=True).start();d.after(120,poll)
        auto=self.btn(f,'Download & install Kerosene',start,primary=True);auto.pack(fill='x',pady=5);local=self.btn(f,'Import existing LARP ZIP',browse,ico='folder-open');local.pack(fill='x',pady=5);manual=self.btn(f,'Official release page',lambda:webbrowser.open(kerosene.RELEASE));manual.pack(fill='x',pady=5)
        def adopt():
            if self.six_busy:return
            try:
                assert_closed();_,_,runtime=self.s.paths();self.s.adopt_kerosene(runtime);d.destroy();self.render();self.status.config(text='Existing Kerosene copied to Sandbox.')
            except Exception as ex:msg.config(text=str(ex))
        adopt_button=self.btn(f,'Copy detected VODKA Kerosene' if self.external_kerosene() else 'Copy existing VODKA Kerosene',adopt);adopt_button.pack(fill='x',pady=5);done=self.btn(f,'Close',close);done.pack(fill='x',pady=5);d.protocol('WM_DELETE_WINDOW',close);self.show_dialog(d)
    def path_conflict(self):
        p=self.s.cfg.get('paths',{}); current=p.get('title');runtime=p.get('runtime')
        if not current or not runtime:return False
        explicit,_=configured_data(Path(runtime).parent)
        return bool(explicit and Path(current).resolve() not in explicit)
    def scan_story_notice(self):
        """Read-only discovery, called on startup and explicit refresh; never opens a dialog."""
        self.story_notice=None;self.recovery_items=[]
        paths=self.s.cfg.get('paths',{})
        if not paths.get('title') or not paths.get('runtime'):return
        configured=Path(paths['title']).resolve();runtime=Path(paths['runtime']).parent
        conflict=self.path_conflict(); candidates=[configured]+data_candidates(runtime)
        for q in dict.fromkeys(Path(q).resolve() for q in candidates):
            try:
                found=slots(q)
                if found:self.recovery_items.append((q,'Current live location' if q==configured else 'Alternate VODKA location',len(found),found[0][2]))
            except (OSError,ValueError):continue
        if conflict:self.story_notice=('conflict',0)
        elif not self.s.cfg['initialized']:
            count=next((x[2] for x in self.recovery_items if x[0]==configured),0)
            self.story_notice=('detected',count) if count else ('setup',0)
        elif not self.s.entries(STORY):
            cache={}; count=other=0
            for q,label,num,t in self.recovery_items:
                owners,_=self.s.recovery_origin(q,cache)
                if owners and STORY not in owners:other+=num
                else:count+=num
            self.story_notice=('detected',count) if count else ('other',other) if other else ('empty',0)
    def open_story_notice(self):
        self.scan_story_notice();self.render()
        kind=self.story_notice[0] if self.story_notice else 'manual'
        if not self.s.cfg['initialized']:
            if kind=='conflict':
                initial=dict(self.s.cfg['paths']);explicit,_=configured_data(Path(initial['runtime']).parent);initial['title']=str(explicit[0]) if len(explicit)==1 else ''
                self.settings(initial,setup=True);return
            self.assign_existing();return
        if kind=='conflict':
            self.settings();return
        self.import_save(STORY)
    def drag_start(self,n,ev):
        if n in PINNED:return
        self.drag=n;self.drag_state={'origin':(ev.x_root,ev.y_root),'hit':None,'started':False};self.status.config(text='Drag to an edge to reorder · center to group')
    def hit_at(self,x,y):
        if not (self.body.winfo_rootx()<=x<=self.body.winfo_rootx()+self.body.winfo_width() and self.body.winfo_rooty()<=y<=self.body.winfo_rooty()+self.body.winfo_height()):return None
        for item,h,parent in self.targets:
            if not h.winfo_exists() or not h.winfo_ismapped():continue
            # Use a stable zone while the gap is moving to avoid hover oscillation.
            top=h.winfo_rooty();height=h.winfo_height();left=h.winfo_rootx()
            if self.drag_state and self.drag_state.get('hit') and self.drag_state['hit'][0]==item and self.gap_widget is not None:
                base=self.drag_state.get('zone')
                if base and base[0]-10<=x<=base[2]+10 and base[1]-12<=y<=base[3]+12:return self.drag_state['hit']
            if left-10<=x<=left+h.winfo_width()+10 and top-10<=y<=top+height+10:
                rel=(y-top)/max(height,1);return (item,0 if rel<.25 else 1 if rel>.75 else .5)
        return None
    def drag_motion(self,ev):
        if not self.drag or not self.drag_state:return
        st=self.drag_state; x,y=ev.x_root,ev.y_root
        if not st['started']:
            if abs(x-st['origin'][0])+abs(y-st['origin'][1])<8:return
            st['started']=True;g=tk.Toplevel(self.w);g.withdraw();g.overrideredirect(True);g.attributes('-topmost',True)
            try:g.attributes('-alpha',.92)
            except tk.TclError:pass
            g.configure(bg=ACC);f=tk.Frame(g,bg=BLUE);f.pack(fill='both',padx=2,pady=2);tk.Label(f,image=self.iconimg(self.s.cfg['profiles'][self.drag]['icon']),bg=BLUE).pack(side='left',padx=12,pady=14);self.label(f,self.drag,bold=True,bg=BLUE).pack(side='left',padx=(0,20),pady=12);g.deiconify();self.drag_ghost=g;self.ghost_label=f.winfo_children()[-1]
        if self.drag_ghost:self.drag_ghost.geometry(f'+{x+16}+{y+15}')
        hit=self.hit_at(x,y)
        if hit==st['hit']:return
        self.clear_gap();st['hit']=hit;st['zone']=None;self.ghost_label.config(text=self.drag)
        if not hit:self.status.config(text='Release in empty list space to move out of a group');return
        item,rel=hit;
        if item==self.drag:return
        h=next((h for i,h,p in self.targets if i==item),None)
        if h is None:return
        outer=h.master.master;top=h.winfo_rooty();hh=h.winfo_height();st['zone']=(h.winfo_rootx(),top if rel==0 else top+int(hh*.75) if rel==1 else top+int(hh*.25),h.winfo_rootx()+h.winfo_width(),top+int(hh*.25) if rel==0 else top+hh if rel==1 else top+int(hh*.75))
        if rel==.5:
            self.ghost_label.config(text=self.drag+'  +  '+(item.get('title','Group') if isinstance(item,dict) else item));
            if hasattr(outer,'paint'):outer.outline='#f2bb72';outer.paint()
            h.config(highlightthickness=2,highlightbackground='#f2bb72');self.drag_highlight=(h,outer);self.status.config(text='Release to '+('join group' if isinstance(item,dict) else 'create / join group'))
        else:
            self.gap_widget=outer;self.gap_goal=34;self.gap_value=0;self.gap_side=rel;self.status.config(text='Release to reorder '+('above' if rel==0 else 'below'));self.animate_gap()
    def animate_gap(self):
        if not self.gap_widget or not self.gap_widget.winfo_exists():return
        self.gap_value=min(self.gap_goal,self.gap_value+6);v=self.gap_value
        self.gap_widget.pack_configure(pady=(v,12) if self.gap_side==0 else (0,12+v))
        if v<self.gap_goal:self.drag_job=self.w.after(14,self.animate_gap)
    def clear_gap(self):
        if self.drag_job:
            try:self.w.after_cancel(self.drag_job)
            except tk.TclError:pass
        self.drag_job=None
        if self.gap_widget and self.gap_widget.winfo_exists():self.gap_widget.pack_configure(pady=(0,12))
        self.gap_widget=None
        if getattr(self,'drag_highlight',None):
            h,outer=self.drag_highlight
            if h.winfo_exists():h.config(highlightthickness=0)
            if outer.winfo_exists() and hasattr(outer,'paint'):outer.outline=ACC if any(n==self.selected and c[0]==outer for n,c in self.cards.items()) else EDGE;outer.paint()
            self.drag_highlight=None
    def finish_drag(self):
        self.clear_gap()
        if self.drag_ghost:self.drag_ghost.destroy();self.drag_ghost=None
        self.drag=None;self.drag_state=None
    def drop(self,ev):
        n=self.drag;st=self.drag_state;hit=st.get('hit') if st else None; self.finish_drag()
        if not n or n in PINNED or not st or not st['started']:return
        if hit and hit[0]==n:return
        if not (self.body.winfo_rootx()<=ev.x_root<=self.body.winfo_rootx()+self.body.winfo_width() and self.body.winfo_rooty()<=ev.y_root<=self.body.winfo_rooty()+self.body.winfo_height()):return
        layout=self.s.cfg['layout']; source=None
        for x in layout[:]:
            if x==n:layout.remove(x);break
            if isinstance(x,dict) and n in x['children']:x['children'].remove(n);source=x;break
        if hit:
            target,rel=hit
            if isinstance(target,dict):
                if .22<rel<.78:target['children'].append(n);target['collapsed']=False
                else:layout.insert(layout.index(target)+(rel>.5),n)
            else:
                group=next((g for g in layout if isinstance(g,dict) and target in g['children']),None)
                if group:
                    if .22<rel<.78:group['children'].append(n)
                    else:group['children'].insert(group['children'].index(target)+(rel>.5),n)
                elif target in layout:
                    idx=layout.index(target)
                    if .22<rel<.78:layout[idx]={'title':'New group','children':[target,n],'collapsed':False}
                    else:layout.insert(idx+(rel>.5),n)
                else:layout.append(n)
        else:layout.append(n)
        self.s.discover();self.render()
    def recovery_manager(self,parent=None):
        parent=parent or self.w
        def show(result):
            rows,total_size=result
            d=self.dialog('Backups & recovery',parent);d.geometry('730x650');f=tk.Frame(d,bg=CARD);f.pack(fill='both',expand=True,padx=20,pady=20)
            self.label(f,'Backups & recovery',size=18,bold=True).pack(fill='x');self.label(f,'Restore a copy without replacing live data. Archived profiles can also be recovered.',mut=True,wrap=480).pack(fill='x',pady=(10,3));self.label(f,f'{len(rows)} items · {sum(r["size"] for r in rows)/1048576:.2f} MB listed · {total_size/1048576:.1f} MB total',size=9,mut=True).pack(fill='x',pady=(0,8))
            line=tk.Frame(f,bg=CARD);line.pack(fill='both',expand=True);ls=tk.Listbox(line,bg=BG,fg=FG,selectbackground=BLUE,font=('Segoe UI',12),exportselection=False,activestyle='none');ls.pack(side='left',fill='both',expand=True);scroll=ttk.Scrollbar(line,command=ls.yview);scroll.pack(side='right',fill='y');ls.config(yscrollcommand=scroll.set)
            for r in rows:ls.insert('end',f"{r['kind'].title()} · {display_name(r['owner']) or 'Unknown origin'} · {r['name'] or datetime.fromtimestamp(r['time']).strftime('%b %d %H:%M')}")
            detail=self.label(f,'Select a recovery item.',mut=True,wrap=480);detail.pack(fill='x',pady=8)
            self.label(f,'Restore save into',bold=True).pack(fill='x');names=[n for n in self.s.available_profiles() if n!=MULTI];dest=ttk.Combobox(f,values=[display_name(n) for n in names],state='readonly');dest.pack(fill='x',pady=5);dest.current(0)
            def selected():return rows[ls.curselection()[0]] if ls.curselection() else None
            def change(_=None):
                r=selected()
                if not r:return
                detail.config(text=f"{r['path'].name} · {r['size']/1048576:.2f} MB · {datetime.fromtimestamp(r['time']).strftime('%Y-%m-%d %H:%M')}" + ('\nRuntime files are preserved in this backup but will not be deployed.' if r['kind']=='backup' else ''))
                dest.config(state='disabled' if r['kind'] in ('profile','files','mod') else 'readonly');restore_btn.config(state='disabled' if r['kind']=='files' else 'normal')
                if r['owner'] in names:dest.set(display_name(r['owner']))
            def restore():
                r=selected()
                if not r:return
                target=next((n for n in names if display_name(n)==dest.get()),STORY)
                prompt='Restore the previous mod package? The current package will be archived, and live mods remain unchanged until you deploy.' if r['kind']=='mod' else 'Create a new independent recovery copy? Existing saves and live files will not be replaced.'
                if not messagebox.askyesno('Restore a copy?',prompt,parent=d):return
                def done(result):
                    self.selected,sn=result;self.saveid='snapshot:'+sn if sn else None;self.more=True;d.destroy();self.scan_story_notice();self.status.config(text='Recovery copy restored · Live game unchanged')
                self.run_job('Restoring recovery copy',lambda:reliability.restore(self.s,r,target),done,d)
            restore_btn=self.btn(f,'Restore a copy',restore,primary=True);restore_btn.pack(fill='x',pady=5);restore_btn.config(state='disabled');ls.bind('<<ListboxSelect>>',change)
            def permanently_delete():
                row=selected()
                if not row:return
                if not messagebox.askyesno('Permanently delete?', 'Permanently delete this recovery copy? This cannot be undone. Live game and profile files will not be deleted.',icon='warning',parent=d):return
                self.run_job('Deleting recovery copy',lambda:reliability.delete_recovery(self.s,row),lambda _:(d.destroy(),self.recovery_manager(parent)),d)
            delete_btn=self.btn(f,'Delete permanently',permanently_delete,ico='trash');delete_btn.config(fg='#f2a2a2');delete_btn.pack(fill='x',pady=5)
            if rows:ls.selection_set(0);change()
            else:delete_btn.config(state='disabled')
            r=tk.Frame(f,bg=CARD);r.pack(fill='x',pady=5);self.btn(r,'Open location',lambda:openfolder(selected()['path']) if selected() else openfolder(self.s.root/'backups'),ico='folder-open').pack(side='left');self.btn(r,'Sync active profile',lambda:self.sync_active(d)).pack(side='right')
            self.btn(f,'Backup retention / cleanup',lambda:self.retention_dialog(d)).pack(fill='x',pady=5);self.btn(f,'Close',d.destroy).pack(fill='x',pady=5);self.show_dialog(d)
        self.run_job('Reading recovery history',lambda:(reliability.catalog(self.s),hardening.size(self.s.root)),show,parent)
    def retention_dialog(self,parent):
        d=self.dialog('Backup retention',parent);f=tk.Frame(d,bg=CARD);f.pack(fill='both',expand=True,padx=22,pady=22)
        self.label(f,'Backup retention',size=16,bold=True).pack(fill='x');self.label(f,'Routine backups roll over automatically. Keep this many recent copies per profile (deployment), save environment (sync) or config file. Review older automatic history before permanently cleaning it. Initial, unknown-origin and deliberately deleted items are protected.',mut=True,wrap=400).pack(fill='x',pady=12)
        v=tk.StringVar(value=str(reliability.routine_keep(self.s)));self.path_entry(f,v,width=12).pack(fill='x',ipady=6)
        def review():
            try:keep=int(v.get());assert 1<=keep<=20
            except (ValueError,AssertionError):messagebox.showerror('Retention','Enter a number from 1 to 20.',parent=d);return
            self.s.cfg['routine_backup_keep']=keep;self.s.save()
            def preview(rows):
                if not rows:messagebox.showinfo('Retention','No eligible old backups.',parent=d);return
                total=sum(r['size'] for r in rows);names='\n'.join(r['path'].name+' · '+str(display_name(r['owner'])) for r in rows[:12]);extra=f'\n…and {len(rows)-12} more' if len(rows)>12 else ''
                if not messagebox.askyesno('Permanently delete old backups?',f'{len(rows)} eligible backups · {total/1048576:.2f} MB\n\n{names}{extra}\n\nThis permanently deletes those backup copies. Only recognized automatic history is affected; deleted saves, profiles, initial backups and live data are not removed.',parent=d):return
                def clean():
                    import shutil
                    eligible={r['path'] for r in reliability.review_automatic_cleanup(self.s,keep)}
                    for row in rows:
                        path=row['path']
                        if path not in eligible:raise ValueError('Backup history changed; review cleanup again.')
                    for row in rows:reliability.delete_recovery(self.s,row)
                self.run_job('Cleaning old backups',clean,lambda _: (d.destroy(),self.status.config(text='Backup cleanup completed')),d)
            self.run_job('Reviewing backups',lambda:reliability.review_automatic_cleanup(self.s,keep),preview,d)
        self.btn(f,'Review eligible backups',review,primary=True).pack(fill='x',pady=12);self.btn(f,'Cancel',d.destroy).pack(fill='x');self.show_dialog(d)
    def update_ready(self):
        if self.game_state!='closed' or self.sync_pending or self.six_busy or self.file_busy:
            raise ValueError('Close VODKA and wait for pending operations before updating.')
        if (self.s.root/'transaction.json').exists():raise ValueError('Recover the interrupted deployment before updating.')
        assert_closed()
        six=self.s.cfg.get('sixm')
        if six and Path(six).name.lower() in processes():raise ValueError('Close the configured VIMP launcher before updating.')
    def auto_update_check(self):
        if not self.s.cfg.get('auto_update_check',True):return
        if self.game_state!='closed' or self.file_busy or self.sync_pending or self.six_busy or self.w.grab_current() is not None:
            self.w.after(win_runtime.GAME_POLL_MS,self.auto_update_check);return
        self.check_manager_update(automatic=True)
    def check_manager_update(self,parent=None,automatic=False):
        if self.update_check_busy:
            if not automatic:messagebox.showinfo('Manager updates','An update check is already running.',parent=parent or self.w)
            return
        try:self.update_ready()
        except Exception as ex:
            if not automatic:messagebox.showinfo('Manager updates',str(ex),parent=parent or self.w)
            return
        self.update_check_busy=True;events=queue.Queue()
        def worker():
            try:events.put((True,manager_update.check(hardening.VERSION)))
            except Exception as ex:events.put((False,ex))
        def poll():
            try:ok,result=events.get_nowait()
            except queue.Empty:self.w.after(250,poll);return
            def finish():
                if self.game_state!='closed' or self.file_busy or self.six_busy or self.sync_pending or (automatic and self.w.grab_current() is not None):
                    self.w.after(win_runtime.GAME_POLL_MS,finish);return
                self.update_check_busy=False
                owner=parent if parent is not None and parent.winfo_exists() else self.w
                if not ok:
                    if not automatic:messagebox.showerror('Manager updates',str(result),parent=owner)
                    return
                if result is None:
                    if not automatic:messagebox.showinfo('Manager updates','You are running the latest available version.',parent=owner)
                    return
                if not (os.name=='nt' and getattr(sys,'frozen',False)):
                    if messagebox.askyesno('Manager update available',f'{result.tag} is available. Open the official release page? Automatic installation requires the Windows EXE.',parent=owner):webbrowser.open(result.page)
                    return
                if not messagebox.askyesno('Manager update available',f'{result.tag} is available. Download the verified executable and restart Profile Manager? Your profiles and backups will stay in place.',parent=owner):return
                try:self.update_ready()
                except Exception as ex:messagebox.showerror('Manager update',str(ex),parent=owner);return
                def prepare():
                    assert_closed()
                    return manager_update.prepare(Path(sys.executable),result,hardening.VERSION)
                self.run_job('Downloading and verifying manager update',prepare,lambda folder:self.w.after_idle(lambda:self.install_manager_update(folder)),owner)
            finish()
        threading.Thread(target=worker,daemon=True).start();self.w.after(250,poll)
    def install_manager_update(self,folder):
        try:
            self.update_ready()
            self.s.cfg['geometry']=self.w.geometry();self.s.save()
            manager_update.launch_helper(folder)
            self.close()
        except Exception as ex:self.error(ex)
    def settings_home(self):
        d=self.dialog('Settings');d.configure(bg=BG)
        # Sizes use the actual font/DPI scaling, not an independent hardcoded window scale.
        unit=max(.7,float(d.winfo_fpixels('1i'))/96)
        def px(n):return max(1,round(n*unit))
        f=tk.Frame(d,bg=BG);f.pack(fill='both',expand=True,padx=px(22),pady=px(20))
        self.label(f,'Settings',size=16,bold=True).pack(fill='x')
        intro=self.label(f,'Manage your profiles, installation and recovery preferences.',mut=True,size=10)
        intro.pack(fill='x',pady=(px(7),px(15)))
        intro.bind('<Configure>',lambda e:intro.configure(wraplength=max(1,e.width-4)))
        # Actual custom buttons, not native notebook elements. Keep keyboard focus and
        # standard button semantics while using transparent, rounded artwork.
        artwork={}
        def rounded(w,h,color):
            key=(w,h,color)
            if key not in artwork:
                import math
                im=tk.PhotoImage(master=d,width=w,height=h);r=min(px(8),w//2,h//2)
                for y in range(h):
                    dy=max(0,r-y-.5,y-(h-r)+.5)
                    inset=max(0,round(r-math.sqrt(max(0,r*r-dy*dy)))) if dy else 0
                    if w>2*inset:im.put(color,to=(inset,y,w-inset,y+1))
                artwork[key]=im
            return artwork[key]
        def paint(button,fill,fg,hover=None):
            button._fill=fill;button._hover=hover or fill
            button.configure(image=rounded(*button._dims,fill),fg=fg,activeforeground=fg)
        def surface_button(parent,text,fn,primary=False,tab=False):
            font=tkfont.Font(root=d,family='Segoe UI',size=12 if tab else 12,weight='normal' if tab or not primary else 'bold')
            w=max(px(90 if not tab else 92),font.measure(text)+px(30));h=max(px(43),font.metrics('linespace')+px(20))
            base=parent.cget('bg')
            button=tk.Button(parent,text=text,command=fn,font=font,compound='center',bg=base,activebackground=base,bd=0,relief='flat',highlightthickness=1,highlightbackground=base,highlightcolor=ACC,padx=0,pady=0,takefocus=True,cursor='hand2')
            button._font=font;button._dims=(w,h);button._tab=tab
            paint(button,ACC if primary else BG if tab else EDGE,BG if primary else MUT if tab else FG,'#9ce0ce' if primary else BLUE)
            button.bind('<Enter>',lambda e,b=button:b.configure(image=rounded(*b._dims,b._hover)))
            button.bind('<Leave>',lambda e,b=button:b.configure(image=rounded(*b._dims,b._fill)))
            return button
        nav=tk.Frame(f,bg=BG);nav.pack(fill='x',pady=(0,px(12)))
        # Footer is reserved before the flexible content so it never gets clipped.
        foot=tk.Frame(f,bg=BG);foot.pack(side='bottom',fill='x',pady=(px(14),0))
        self.label(foot,'Settings apply as you change them.',mut=True,size=9).pack(side='left',fill='x',expand=True)
        surface_button(foot,'Close',d.destroy,primary=True).pack(side='right')
        panel=tk.Canvas(f,bg=BG,bd=0,highlightthickness=0);panel.pack(fill='both',expand=True)
        shape=panel.create_polygon(0,0,0,0,fill=CARD,outline='',smooth=True,splinesteps=24)
        def shape_panel(e):
            w,h=e.width,e.height;r=min(px(12),w//2,h//2)
            panel.coords(shape,r,0,w-r,0,w,0,w,r,w,h-r,w,h,w-r,h,r,h,0,h,0,h-r,0,r,0,0)
        panel.bind('<Configure>',shape_panel)
        style=ttk.Style(d)
        style.configure('VPM.Settings.TCombobox',fieldbackground=EDGE,background=EDGE,foreground=FG,arrowcolor=FG,bordercolor=EDGE,lightcolor=EDGE,darkcolor=EDGE,padding=px(7),font=('Segoe UI',12))
        style.map('VPM.Settings.TCombobox',fieldbackground=[('readonly',EDGE)],foreground=[('readonly',FG)],selectbackground=[('readonly',EDGE)],selectforeground=[('readonly',FG)])
        frames={};pages={};page_canvases={};buttons={};current=['General'];names=('General','Paths','Backups','About')
        def select_page(name):
            if name not in pages:return
            current[0]=name;d.settings_selected=name
            for key,page in pages.items():
                if key==name:page.place(x=px(8),y=px(8),relwidth=1,relheight=1,width=-px(16),height=-px(16))
                else:page.place_forget()
            for key,button in buttons.items():paint(button,CARD if key==name else BG,ACC if key==name else MUT,EDGE)
        for name in names:
            button=surface_button(nav,name,lambda n=name:select_page(n),tab=True);button.pack(side='left',padx=(0,px(6)));buttons[name]=button
            page=tk.Frame(panel,bg=CARD);pages[name]=page
            canvas=tk.Canvas(page,bg=CARD,highlightthickness=0,bd=0);canvas.pack(side='left',fill='both',expand=True)
            scroll=ttk.Scrollbar(page,orient='vertical',command=canvas.yview,style='VPM.Vertical.TScrollbar');canvas.configure(yscrollcommand=scroll.set)
            p=tk.Frame(canvas,bg=CARD);cw=canvas.create_window((0,0),window=p,anchor='nw');self.bind_scroll(canvas,p,cw,scroll);frames[name]=p;page_canvases[name]=canvas
        d.settings_tabs=buttons;d.settings_pages=pages;d.settings_canvases=page_canvases;d.settings_panel=panel
        def cycle(event):
            select_page(names[(names.index(current[0])+(-1 if event.state & 1 else 1))%len(names)]);buttons[current[0]].focus_set();return 'break'
        d.bind('<Control-Tab>',cycle);d.bind('<Control-Shift-Tab>',cycle);d.bind('<Escape>',lambda e:d.destroy())
        def scroll_settings(event):
            c=page_canvases[current[0]]
            if not getattr(c,'_overflow',False):return
            if not (c.winfo_rootx()<=event.x_root<c.winfo_rootx()+c.winfo_width() and c.winfo_rooty()<=event.y_root<c.winfo_rooty()+c.winfo_height()):return
            delta=getattr(event,'delta',0);steps=-3 if getattr(event,'num',None)==4 else 3 if getattr(event,'num',None)==5 else (-1 if delta>0 else 1)*max(1,round(abs(delta)/120))*3 if delta else 0
            if steps:c.yview_scroll(steps,'units');return 'break'
        for event in ('<MouseWheel>','<Button-4>','<Button-5>'):d.bind(event,scroll_settings,add='+')
        def wrapping(label):
            def resized(e):
                width=max(1,e.width-3)
                if int(label.cget('wraplength'))!=width:label.configure(wraplength=width)
            label.bind('<Configure>',resized)
        def heading(p,title,desc):
            self.label(p,title,size=13,bold=True).pack(fill='x',padx=px(19),pady=(px(12),px(7)))
            l=self.label(p,desc,size=9,mut=True,wrap=440);l.pack(fill='x',padx=px(19),pady=(0,px(13)));wrapping(l)
        def action(p,text,desc,fn,button='Open'):
            r=tk.Frame(p,bg=CARD);r.pack(fill='x',padx=px(19),pady=px(12))
            surface_button(r,button,fn).pack(side='right',padx=(px(12),0))
            l=tk.Frame(r,bg=CARD);l.pack(side='left',fill='x',expand=True)
            title=self.label(l,text,bold=True,size=10,wrap=295);title.pack(fill='x');wrapping(title)
            subtitle=self.label(l,desc,mut=True,size=9,wrap=295);subtitle.pack(fill='x',pady=(px(4),0));wrapping(subtitle)
        p=frames['General'];heading(p,'General','Personalize the manager and move profiles between installations.')
        row=tk.Frame(p,bg=CARD);row.pack(fill='x',padx=px(19),pady=px(8))
        scale=ttk.Combobox(row,values=['100%','110%','125%','150%','175%'],state='readonly',width=7,style='VPM.Settings.TCombobox',font=('Segoe UI',12));scale.set(str(self.s.cfg['ui_scale'])+'%');scale.pack(side='right')
        l=tk.Frame(row,bg=CARD);l.pack(side='left',fill='x',expand=True,padx=(0,px(12)))
        self.label(l,'Interface scale',size=10).pack(fill='x');self.label(l,'Restart to apply.',size=8,mut=True).pack(fill='x',pady=(px(3),0))
        def set_scale(_):self.s.cfg['ui_scale']=int(scale.get().rstrip('%'));self.s.save()
        scale.bind('<<ComboboxSelected>>',set_scale)
        if 'Sandbox' in self.s.cfg['profiles']:
            warning=tk.BooleanVar(value=not self.s.cfg['profiles']['Sandbox'].get('kerosene_warning_dismissed',False))
            tk.Checkbutton(p,text='Warn when Kerosene is missing or disabled',variable=warning,command=lambda:self.set_kerosene_warning(warning.get()),bg=CARD,fg=FG,selectcolor=EDGE,activebackground=CARD,activeforeground=FG,anchor='w').pack(fill='x',padx=px(19),pady=px(8))
        action(p,'Import entire profile','Restore a portable profile ZIP.',lambda:self.import_profile_ui(d),'Import')
        action(p,'Export selected profile','Save a portable copy of the selected profile.',lambda:self.export_profile_ui(d),'Export')
        action(p,'Reset deployment to Vanilla','Prepare the unmodified profile without launching.',lambda:(d.destroy(),setattr(self,'selected',STORY),setattr(self,'saveid',None),self.render(),self.deploy()),'Reset')
        p=frames['Paths'];heading(p,'Installation paths','Locate VODKA, VIMP and the files managed by this application.')
        action(p,'VODKA / VIMP paths','Review or change detected installation locations.',lambda:(d.destroy(),self.settings()),'Configure')
        action(p,'Manager data','Profiles, saves and local recovery history.',lambda:openfolder(self.s.root))
        action(p,'VODKA installation','Open the active game folder in Explorer.',lambda:self.guard(lambda:openfolder(self.s.paths()[2]),False))
        action(p,'Verify changed installation','Back up and reset ownership after an installation change.',lambda:self.verify_installation(d),'Verify')
        p=frames['Backups'];heading(p,'Backups & recovery','Routine history rolls over. Initial and deliberate recovery copies remain protected.')
        action(p,'Recovery browser','Restore or permanently delete individual copies.',lambda:self.recovery_manager(d))
        action(p,'Automatic backup history',f'Currently keeping {reliability.routine_keep(self.s)} recent copy/copies per recovery group.',lambda:self.retention_dialog(d),'Manage')
        action(p,'Interrupted deployment','Recover an unfinished file transaction.',self.recover_transaction,'Recover')
        p=frames['About'];heading(p,'VODKA Profile Manager '+hardening.VERSION,'Unofficial community project · No telemetry · Local diagnostics only.')
        def copy_diag():
            self.run_job('Preparing diagnostics',lambda:hardening.diagnostics(self.s),lambda v:(self.w.clipboard_clear(),self.w.clipboard_append(v),messagebox.showinfo('Diagnostics','Privacy-safe summary copied to clipboard.',parent=d)),d)
        auto=tk.BooleanVar(value=self.s.cfg.get('auto_update_check',True))
        def set_auto():self.s.cfg['auto_update_check']=auto.get();self.s.save()
        tk.Checkbutton(p,text='Automatically check for manager updates on startup',variable=auto,command=set_auto,bg=CARD,fg=FG,selectcolor=EDGE,activebackground=CARD,activeforeground=FG,anchor='w').pack(fill='x',padx=px(19),pady=px(8))
        action(p,'Application updates','Download published versions from GitHub, verify SHA-256, and restart when approved.',lambda:self.check_manager_update(d),'Check for updates')
        action(p,'Diagnostic information','Copy a summary without personal paths.',copy_diag,'Copy')
        action(p,'Local logs','Open diagnostic logs in Explorer.',lambda:openfolder(self.s.root/'logs') if (self.s.root/'logs').exists() else openfolder(self.s.root))
        for page in frames.values():tk.Frame(page,bg=CARD,height=px(13)).pack(fill='x')
        select_page('General')
        # Explicitly size after layout, with room for desktop/taskbar and high-DPI screens.
        # The generic center() can otherwise shrink a withdrawn dialog to its requested size.
        sw,sh=d.winfo_screenwidth(),d.winfo_screenheight()
        width=min(px(900),max(1,sw-px(64)));height=min(px(720),max(1,sh-px(105)))
        d.minsize(min(px(615),width),min(px(455),height))
        d.geometry(f'{width}x{height}+{max(0,(sw-width)//2)}+{max(0,(sh-height)//2)}')
        d.deiconify();d.lift();d.focus_set()
        if os.name=='nt':self.apply_native_icon(d)
    def verify_installation(self,d):
        d.destroy();self.settings(verify=True)
    def export_profile_ui(self,d):
        n=self.selected
        if not n or n==MULTI:messagebox.showinfo('Export profile','Select a single-player profile first.',parent=d);return
        mods=messagebox.askyesnocancel('Include mods?', 'Include third-party mod files and configuration? Only share binaries if you have permission. No exports saves and profile metadata only.',parent=d)
        if mods is None:return
        out=filedialog.asksaveasfilename(parent=d,defaultextension='.zip',filetypes=[('Profile ZIP','*.zip')],initialfile=display_name(n)+'.zip')
        if not out:return
        def work():
            if (self.s.cfg.get('active') or {}).get('profile')==n:
                assert_closed();self.s.sync(check_closed=assert_closed)
            return hardening.export_profile(self.s,n,out,mods)
        self.run_job('Exporting profile',work,parent=d)
    def import_profile_ui(self,d):
        path=filedialog.askopenfilename(parent=d,filetypes=[('Profile ZIP','*.zip')])
        if not path:return
        if not messagebox.askyesno('Import profile?', 'Import as a new independent profile? Only import trusted packages; contained mods will not be executed.',parent=d):return
        def done(n):
            self.selected=n;self.saveid=None;d.destroy();self.status.config(text='Profile imported · Not deployed')
        self.run_job('Importing profile',lambda:hardening.import_profile(self.s,path),done,d)
    def settings(self,initial=None,setup=False,candidates=(),verify=False):
        d=self.dialog('Locate VODKA' if setup else 'VODKA settings');d.geometry('775x750' if len(candidates)>1 or self.s.cfg.get('active') else '775x680');f=tk.Frame(d,bg=CARD);f.pack(fill='both',expand=True,padx=15,pady=15);p=initial if initial is not None else self.s.cfg['paths']; default=Path(os.environ.get('APPDATA',str(Path.home())))/'app.skuza.vodka'/'data'/'7952987A'; vals={}
        if len(candidates)>1:
            self.label(f,'Detected installations',bold=True).pack(fill='x');choice=ttk.Combobox(f,values=[str(q) for q in candidates],state='readonly');choice.pack(fill='x',pady=3);choice.set('Choose an installation…')
            def picked(ev):
                for k,v in guess(choice.get()).items():vals[k].set(v)
            choice.bind('<<ComboboxSelected>>',picked)
        for k,label,initial in [('launcher','VODKA launcher (vodka-launcher.exe)',''),('runtime','VODKA runtime (vodka.exe)',''),('title','Title data folder (7952987A)',str(default))]:
            self.label(f,label,bold=True).pack(fill='x',pady=(8,3));r=tk.Frame(f,bg=CARD);r.pack(fill='x');v=tk.StringVar(value=p.get(k,initial));vals[k]=v;en=tk.Entry(r,textvariable=v,font=('Segoe UI',13));en.pack(side='left',fill='x',expand=True,ipady=5);en.config(state='normal')
            def browse(k=k,v=v):
                x=filedialog.askdirectory(parent=d) if k=='title' else filedialog.askopenfilename(parent=d,filetypes=[('Executable','*.exe')]);
                if x:v.set(x)
                if k=='launcher' and x and (Path(x).parent/'vodka.exe').exists():
                    vals['runtime'].set(str(Path(x).parent/'vodka.exe')); ds=data_candidates(Path(x).parent)
                    if len(ds)==1:vals['title'].set(str(ds[0]))
            self.btn(r,'Browse',browse).pack(side='right',padx=4)
        self.btn(f,'Find data folder',lambda:self.find_title_folder(d,vals)).pack(anchor='e',pady=3)
        self.label(f,'Use VODKA → Game Paths to verify the actual data folder. Close both VODKA processes before switching. Existing mods will be preserved in a separate profile.',size=9,mut=True,wrap=540).pack(fill='x',pady=9)
        reason=hardening.review_reason(self.s)
        if reason or self.s.cfg.get('active') or verify:
            msg=(reason+' ' if reason else '')+'You can edit paths while a profile is deployed. Changes require a recovery backup before ownership is updated.'
            notice=self.label(f,msg,mut=True,wrap=540,size=9);notice.pack(fill='x',pady=(2,8))
        if self.path_conflict():
            explicit,_=configured_data(Path(self.s.cfg['paths']['runtime']).parent)
            if len(explicit)==1:
                self.btn(f,'Use detected live data path',lambda:vals['title'].set(str(explicit[0]))).pack(fill='x',pady=4)
        self.label(f,'Optional VIMP launcher (.exe)',bold=True).pack(fill='x',pady=(4,3)); sr=tk.Frame(f,bg=CARD);sr.pack(fill='x');six=tk.StringVar(value=self.s.cfg.get('sixm',''));tk.Entry(sr,textvariable=six).pack(side='left',fill='x',expand=True,ipady=4)
        def choose_six():
            x=filedialog.askopenfilename(parent=d,filetypes=[('Executable','*.exe')]);
            if x:six.set(x)
        self.btn(sr,'Browse',choose_six).pack(side='right',padx=4)
        def save(force=False):
            new={k:v.get().strip() for k,v in vals.items()};six_path=six.get().strip()
            try:
                roots=self.s.paths(new);verify_launcher_paths(*roots)
                if six_path and (not Path(six_path).is_file() or Path(six_path).suffix.lower()!='.exe'):raise ValueError('Choose a valid VIMP launcher executable.')
                active=self.s.cfg.get('active');recorded=(active or {}).get('path_state') or {}
                try:same=self.s.paths()==roots
                except (OSError,ValueError,KeyError):same=False
                same=same and (not recorded or all(str(q)==recorded.get(k) for k,q in zip(('title','launcher','runtime'),roots)))
                review=bool(force or verify or (active and (not same or hardening.review_reason(self.s))))
                if review:
                    keep=False
                    message='Back up available live saves and mods, then clear deployment ownership? Stored profile saves remain unchanged. Unsynced live saves can be restored from Backups & recovery.'
                    if active and same and active['profile']!=MULTI and not hardening.native_multiplayer(roots[2]) and not force and not verify:
                        choice=messagebox.askyesnocancel('Verify changed installation', 'The locations are unchanged. Does the current live save definitely belong to '+display_name(active['profile'])+'?\n\nYes: back up, accept the executable update and keep ownership.\nNo: back up and clear ownership without assigning live progress.\nCancel: leave everything unchanged.',parent=d)
                        if choice is None:return
                        keep=choice
                    elif not messagebox.askyesno('Verify changed installation',message,parent=d):return
                    def check():
                        assert_closed()
                        names=processes()
                        for path in (self.s.cfg.get('sixm'),six_path):
                            if path and Path(path).name.lower() in names:raise ValueError('Close the configured VIMP launcher before verifying paths.')
                    def work():
                        verify_launcher_paths(*self.s.paths(new))
                        return self.s.review_installation(new,keep_active=keep,check_closed=check,sixm=six_path)
                    def done(_):
                        self.sync_pending=False;d.destroy();self.ready=True;self.detect_sixm();self.scan_story_notice()
                        self.status.config(text='Installation verified · Ownership retained' if keep else 'Installation verified · Live files backed up · Deploy a profile')
                    self.run_job('Backing up and verifying paths',work,done,d);return
                assert_closed()
                old=self.s.cfg['paths'];old_six=self.s.cfg.get('sixm','')
                try:
                    self.s.cfg['paths']=new;self.s.cfg['sixm']=six_path;self.s.save()
                except Exception:
                    self.s.cfg['paths']=old;self.s.cfg['sixm']=old_six;raise
                d.destroy();self.ready=True;self.detect_sixm();self.scan_story_notice();self.render()
            except Exception as e:messagebox.showerror('Settings',str(e),parent=d)
        self.btn(f,'Save / verify paths' if reason or verify else 'Save settings',save,primary=True).pack(fill='x');r=tk.Frame(f,bg=CARD);r.pack(fill='x',pady=6);self.btn(r,'Open manager folder',lambda:openfolder(self.s.root)).pack(side='left');self.btn(r,'Recover transaction',lambda:self.guard(lambda:(assert_closed(),self.s.recover()))).pack(side='right'); self.btn(f,'Backups & recovery',lambda:self.recovery_manager(d)).pack(fill='x',pady=5);self.btn(f,'Cancel',d.destroy).pack(fill='x',pady=5);self.show_dialog(d)
    def find_title_folder(self,parent,vals):
        path=Path(vals['launcher'].get()).parent;found=data_candidates(path)
        if len(found)==1:vals['title'].set(str(found[0]));return
        if not found:
            messagebox.showinfo('Data folder','No title data folder found. Start VODKA once or browse to the actual 7952987A folder.',parent=parent);return
        d=self.dialog('Choose detected data folder',parent);f=tk.Frame(d,bg=CARD);f.pack(padx=15,pady=15)
        def use(p):vals['title'].set(str(p));d.destroy();parent.grab_set()
        for p in found:self.btn(f,str(p),lambda p=p:use(p)).pack(fill='x',pady=3)
        d.protocol('WM_DELETE_WINDOW',lambda:(d.destroy(),parent.grab_set()));self.show_dialog(d)
    def shortcut(self,d):
        if os.name!='nt':return
        try:
            env=os.environ.copy();base=Path(__file__).resolve().parent
            env.update(VPM_TARGET=str(base/'Start Manager.cmd'),VPM_ICON=str(base/'icons'/'app.ico'),VPM_WORKDIR=str(base))
            script = "$w=New-Object -ComObject WScript.Shell; $p=Join-Path ($w.SpecialFolders.Item('Desktop')) 'VODKA Profile Manager.lnk'; $s=$w.CreateShortcut($p); $s.TargetPath=$env:ComSpec; $q=[string][char]34; $s.Arguments='/d /c '+$q+$q+$env:VPM_TARGET+$q+$q; $s.WorkingDirectory=$env:VPM_WORKDIR; $s.IconLocation=$env:VPM_ICON; $s.Save(); Write-Output $p"
            r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=env,capture_output=True,text=True,timeout=15,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            messagebox.showinfo('Shortcut','Created '+r.stdout.strip(),parent=d)
        except Exception as ex:messagebox.showerror('Shortcut',str(ex),parent=d)
    def startup(self):
        try:self.s.paths();self.ready=True;self.render()
        except Exception:
            self.status.config(text='Looking for VODKA…');self.w.update_idletasks()
            try:found=installations()
            except Exception:found=[]
            initial=guess(found[0]) if len(found)==1 else {'launcher':'','runtime':'','title':''}
            if len(found)>1:self.status.config(text='Multiple VODKA installs found; choose the one you use.')
            self.status.config(text='Verify detected installation' if len(found)==1 else 'Locate your VODKA installation to continue')
            self.settings(initial,setup=True,candidates=found);return
        self.detect_sixm();self.scan_story_notice();self.render()
    def assign_existing(self):
        if self.s.cfg['initialized'] or self.setup_busy:return
        try:assert_closed(); rows=self.s.scan_live()
        except Exception as ex:self.status.config(text=str(ex)+' · Refresh setup in Settings');return
        self.setup_busy=True;title='Auto-detected save' if len(rows)==1 else 'Auto-detected saves' if rows else 'Initial save setup';d=self.dialog(title);d.geometry('738x638');f=tk.Frame(d,bg=CARD);f.pack(fill='both',expand=True,padx=16,pady=16)
        self.label(f,title,size=17,bold=True).pack(fill='x');self.label(f,'Choose a profile for each detected slot, or leave it unassigned. Live files will not be changed. A full backup is retained; Xbox save sets can contain other native slots.',mut=True,wrap=540).pack(fill='x',pady=8)
        host=tk.Frame(f,bg=CARD);host.pack(fill='both',expand=True);c=tk.Canvas(host,bg=CARD,highlightthickness=0);c.pack(side='left',fill='both',expand=True);sb=ttk.Scrollbar(host,command=c.yview);sb.pack(side='right',fill='y');c.configure(yscrollcommand=sb.set);inner=tk.Frame(c,bg=CARD);w=c.create_window((0,0),window=inner,anchor='nw');inner.bind('<Configure>',lambda e:c.configure(scrollregion=c.bbox('all')));c.bind('<Configure>',lambda e:c.itemconfigure(w,width=e.width))
        vars={}; boxes=[]; skip='Leave unassigned';add='＋ New profile…'
        def choices():return [skip]+[display_name(n) for n in self.s.available_profiles() if n!=MULTI]+[add]
        def changed(v):
            if v.get()!=add:return
            v.set(skip)
            def created(n):
                for box in boxes:box.config(values=choices())
                v.set(n)
            self.newprofile(d,created)
        for i,(k,p,t) in enumerate(rows,1):
            r=tk.Frame(inner,bg=BG);r.pack(fill='x',pady=3);l=tk.Frame(r,bg=BG);l.pack(side='left',fill='x',expand=True,padx=8,pady=8);self.label(l,f'Unnamed Save ({i})',bold=True).pack(fill='x');self.label(l,p.name+' · '+datetime.fromtimestamp(t).strftime('%b %d, %H:%M'),size=8,mut=True).pack(fill='x');v=tk.StringVar(value=display_name(STORY));vars[k]=v;box=ttk.Combobox(r,textvariable=v,values=choices(),state='readonly',width=20);box.pack(side='right',padx=8);box.bind('<<ComboboxSelected>>',lambda e,v=v:changed(v));boxes.append(box)
        if not rows:self.label(inner,'No existing native saves found. You can import or start a new game.',mut=True,wrap=480).pack(fill='x',pady=12)
        def close():self.setup_busy=False;d.destroy();self.scan_story_notice();self.render()
        def go():
            try:
                assert_closed();self.s.setup_assign({k:None if v.get()==skip else next(n for n in self.s.cfg['profiles'] if display_name(n)==v.get()) for k,v in vars.items()});close();self.status.config(text='Setup complete · Original live files backed up')
            except Exception as ex:messagebox.showerror('Save setup',str(ex),parent=d)
        self.btn(f,'Confirm assignments & back up',go,primary=True).pack(fill='x',pady=(10,4));self.btn(f,'Decide later',close).pack(fill='x');d.protocol('WM_DELETE_WINDOW',close);self.show_dialog(d)
    def install_sixm(self,update=False):
        if self.six_busy:return
        d=self.dialog('Multiplayer · VIMP');d.geometry('638x475');f=tk.Frame(d,bg=CARD);f.pack(fill='both',expand=True,padx=18,pady=16)
        self.label(f,'VIMP multiplayer',size=17,bold=True).pack(fill='x')
        self.label(f,('Update to the latest official stable VIMP client. The published SHA-256 must match. VIMP’s external installer manages its own files; automatic rollback is unavailable.' if update else 'Install the verified VIMP v0.10.0 Windows client (formerly SixM) from GitHub. The download is verified against GitHub’s asset digest before the installer can run. No game files are downloaded.'),mut=True,wrap=460).pack(fill='x',pady=8)
        msg=self.label(f,'Choose automatic installation or locate an existing client.',size=9,mut=True,wrap=460);msg.pack(fill='x',pady=8)
        bar=ttk.Progressbar(f,mode='determinate',maximum=100);bar.pack(fill='x',pady=5)
        cancel=threading.Event();installing=[False]
        def close():
            if installing[0]:msg.config(text='Close the VIMP installer to finish.');return
            if self.six_busy:cancel.set();msg.config(text='Canceling download…');return
            d.destroy();self.render()
        d.protocol('WM_DELETE_WINDOW',close)
        def configure(path):
            if not path:return
            p=Path(path)
            if not p.is_file() or p.suffix.lower()!='.exe' or 'setup' in p.name.casefold():raise ValueError('Select the installed VIMP launcher, not the installer.')
            self.s.cfg['sixm']=str(p);self.s.save();self.six_busy=False;d.destroy();self.render();self.status.config(text='VIMP installed and connected.');return True
        def browse():
            try:configure(filedialog.askopenfilename(parent=d,filetypes=[('Windows executable','*.exe')]))
            except Exception as ex:messagebox.showerror('VIMP',str(ex),parent=d)
        def detect():
            found=sixm.locate()
            if len(found)==1:
                if messagebox.askyesno('VIMP detected',f'Use this launcher?\n{found[0]}',parent=d):configure(found[0]);return
            browse()
        events=queue.Queue()
        def busy(on):
            self.six_busy=on
            for b in (auto,manual,find):b.config(state='disabled' if on else 'normal')
            auto.config(bg=EDGE if on else ACC,highlightbackground=EDGE if on else ACC)
            self.update_footer()
            finish.config(text='Cancel download' if on and not installing[0] else 'Close')
        def poll():
            try:
                while True:
                    kind,value=events.get_nowait()
                    if kind=='progress':bar.config(value=value[0]*100/value[1]);msg.config(text=f'Downloading · {value[0]/1048576:.1f} / {value[1]/1048576:.1f} MB')
                    elif kind=='error':busy(False);msg.config(text=str(value));return
                    elif kind=='downloaded':
                        path,digest=value;
                        if cancel.is_set():busy(False);msg.config(text='Canceled.');return
                        bar.config(value=100);msg.config(text='Download verified. Ready to run installer.')
                        if not messagebox.askyesno('Run VIMP installer?',f'GitHub SHA-256 matched for {path.name}. This is third-party executable code. Install into its own folder, not the VODKA runtime. Continue?\n\nSHA-256: {digest}',parent=d):busy(False);msg.config(text='Verified installer retained. Installation canceled.');return
                        try:
                            assert_closed();installing[0]=True;busy(True);proc=subprocess.Popen([str(path)],cwd=str(path.parent));msg.config(text='Complete the VIMP installer. Do not launch a game from the installer.')
                            def wait():events.put(('installed',proc.wait()))
                            threading.Thread(target=wait,daemon=True).start();d.after(250,poll);return
                        except Exception as ex:installing[0]=False;busy(False);msg.config(text=str(ex));return
                    elif kind=='installed':
                        installing[0]=False
                        found=sixm.locate()
                        if value==0 and len(found)==1:
                            configure(found[0]);return
                        busy(False);msg.config(text=f'Installer exited ({value}). Locate the installed launcher to finish setup.');return
            except queue.Empty:d.after(150,poll)
        def start():
            if self.six_busy:return
            if os.name!='nt':msg.config(text='Automatic installation is available only on Windows.');return
            try:assert_closed()
            except Exception as ex:msg.config(text=str(ex));return
            if not messagebox.askyesno('Download VIMP?', ('Download the latest official stable VIMP installer with a published digest? Review the release before running it.' if update else 'Download the verified VIMP v0.10.0 installer from Vice-City-Multiplayer/VIMP? Multiplayer and its servers are untested; only join servers you trust.'),parent=d):return
            cancel.clear();busy(True);msg.config(text='Checking official release metadata…');bar.config(value=0)
            def worker():
                try:events.put(('downloaded',(sixm.download_latest if update else sixm.download)(self.s.root/'downloads',lambda n,t:events.put(('progress',(n,t))),cancel.is_set)))
                except Exception as ex:events.put(('error',ex))
            threading.Thread(target=worker,daemon=True).start();d.after(150,poll)
        auto=self.btn(f,'Download & install VIMP',start,primary=True);auto.pack(fill='x',pady=4)
        row=tk.Frame(f,bg=CARD);row.pack(fill='x',pady=4);find=self.btn(row,'Locate installed launcher',detect,ico='folder-open');find.pack(side='left');manual=self.btn(row,'Official release',lambda:webbrowser.open('https://github.com/'+sixm.REPOSITORY+'/releases'));manual.pack(side='right')
        finish=self.btn(f,'Close',close);finish.pack(fill='x',pady=(6,10));self.show_dialog(d)
    def deploy(self):
        self.launch(start_game=False)
    def launch(self,start_game=True):
        if not self.selected or self.six_busy or self.file_busy or self.game_state!='closed':return
        if (self.s.root/'transaction.json').exists():self.recover_transaction();return
        if not self.s.cfg['paths']:
            self.settings();return
        reason=hardening.review_reason(self.s)
        if reason:
            self.status.config(text=reason+' Verify paths before switching.');self.settings();return
        if self.path_conflict():
            self.scan_story_notice();self.render();self.open_story_notice();return
        n=self.selected;e=next((e for e in self.s.entries(n) if e['id']==self.saveid),None)
        if not self.s.cfg['initialized']:
            self.open_story_notice();return
        if n==STORY and not e and not self.s.entries(STORY):
            if not messagebox.askyesno('Vanilla save not listed','No Vanilla save is listed. Prepare a new game? Choose No to import a save.',parent=self.w):self.open_story_notice();return
        if self.mod_warning(n):
            if n=='Multiplayer':
                if messagebox.askyesno('VIMP not configured','Install or locate VIMP before starting Multiplayer?',parent=self.w):self.install_sixm()
                return
            self.prompt_missing(n,on_continue=lambda:self.launch(start_game=start_game));return
        if n==MULTI and not self.s.cfg.get('vimp_isolation_ack'):
            if not messagebox.askyesno('Multiplayer data location', 'VIMP manages its own session and mods. The manager will back up and isolate the configured VODKA save location, but VIMP may use a different path. Verify VIMP uses your configured installation. Continue?',parent=self.w):return
            self.s.cfg['vimp_isolation_ack']=True;self.s.save()
        def go():
            assert_closed(); title,launcher,runtime=self.s.paths()
            verify_launcher_mods(title,launcher,runtime,requires_mods=n==MULTI or any(q.name not in self.s.cfg['profiles'][n].get('disabled',[]) for q in self.s.mods(n)))
            six=Path(self.s.cfg['sixm']) if self.s.cfg.get('sixm') else None
            if six and six.name.lower() in processes():raise ValueError('Close the VIMP launcher before switching profiles.')
            if n==MULTI:
                if not six or not six.is_file():raise ValueError('Configured VIMP launcher was not found.')
                launcher=six
            if n==STORY:
                extra=os.environ.get('LARP_MODS_DIR',''); suspicious=[q.name for q in runtime.iterdir() if q.is_file() and q.name.lower() in {'dinput8.dll','dsound.dll','version.dll','winmm.dll','dxgi.dll','xinput1_3.dll','d3d11.dll','d3d12.dll','vise.dll'}]
                if extra or suspicious: raise ValueError('Possible external mod loaders detected: '+', '.join(suspicious)+(' LARP_MODS_DIR' if extra else '')+'. Verify/remove external mods before Vanilla.')
            if self.path_conflict():raise ValueError('VODKA data path changed. Verify the actual path before switching.')
            self.s.activate(n,e,check_closed=assert_closed); assert_closed()
            if not start_game:return False
            env=os.environ.copy();env.pop('LARP_MODS_DIR',None);env.pop('LARP_NO_MODS',None)
            if n==STORY:env['LARP_NO_MODS']='1'
            win_runtime.launch_external(launcher,env)
            return bool(n=='Multiplayer' and six)
        def done(multiplayer):
            self.sync_pending=False;self.scan_story_notice()
            if not start_game:
                self.status.config(text='Deployed '+display_name(n)+' · Game not launched');return
            if os.name=='nt':
                self.process_epoch+=1;self.exit_candidate=False;self.launch_grace=time.monotonic()+win_runtime.LAUNCH_GRACE_SECONDS;self.apply_process_state('running')
            msg='VIMP launcher opened. Verify it uses the configured VODKA installation, then join a server.' if multiplayer else 'VODKA launcher opened. Press Play.'
            if e and e['slot']:msg+='\n\nIf the game does not continue from your selected save, use Pause → Game → Load Game and choose the matching slot: '+e['folder']+'. The manager does not change the game’s autosave pointer.'
            self.status.config(text=msg if not e or not e['slot'] else 'Launcher opened · Load '+e['folder']+' in-game if needed.')
        self.run_job('Preparing profile' if start_game else 'Deploying profile',go,done)

if __name__=='__main__':
    if sys.argv[1:]==[manager_update.FLAG]:
        try:manager_update.apply_helper(ROOT,hardening.VERSION,assert_closed)
        except Exception as ex:
            if os.name=='nt':ctypes.windll.user32.MessageBoxW(None,str(ex)+'\n\nThe previous executable is in the update folder. Your profiles were not changed.','Profile Manager update',0x10)
            else:print(ex)
        sys.exit(0)
    ROOT.mkdir(parents=True,exist_ok=True); lock=(ROOT/'instance.lock').open('a+b'); lock.write(b'0');lock.flush();lock.seek(0)
    if os.name=='nt':
        import msvcrt
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            ctypes.windll.user32.MessageBoxW(None,'Profile Manager is already open.','VODKA Profile Manager',0);sys.exit(0)
    if os.name=='nt':
        try:ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('VPM.ProfileManager.Desktop')
        except Exception:pass
        try:ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:ctypes.windll.user32.SetProcessDPIAware()
            except Exception:pass
    w=tk.Tk()
    try:
        store=Store(ROOT)
        try:starter.seed_sandbox(store)
        except Exception as ex:messagebox.showwarning('Free Roam starter save','Could not prepare the default Sandbox save. You can still import it manually.\n\n'+str(ex),parent=w)
        App(w,store);w.mainloop()
    except Exception:
        traceback.print_exc(); messagebox.showerror('VODKA Profile Manager',traceback.format_exc(),parent=w)

