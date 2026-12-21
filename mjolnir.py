#!/usr/bin/env python3
"""
mjolnir.py - desktop flash station for Download Mode (Loke) devices.
author: nubikfifa, MIT
changelog:
  0.6.0  complete UI redesign: neon buttons with hover, system font,
         glowing cards, pulsing STRIKE, better tabs, proper padding
  0.5.2  fixed ttk bg/fg TclError via ttk.Style()
  0.5.1  osascript for download-pit, fix_mac cmdline, per-os open folder
  0.5.0  pre-flight anti-brick, per-partition progress, PIT dump, md5 guard
"""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox,colorchooser
import os,sys,subprocess,threading,queue,json,zipfile,tarfile,platform,urllib.request,tempfile,datetime,locale,shutil,hashlib,argparse,shlex,re,time
try:
    import lz4.frame as LZF
except Exception:
    LZF=None
APP='Mjolnir';VER='0.6.0'
REPO='nubikfifa-source/mjolnir'
CFGDIR=os.path.join(os.environ.get('APPDATA',os.path.expanduser('~/.config')),'mjolnir')
CFG=os.path.join(CFGDIR,'station.json')
THEMES={
 'Storm Blue':{'bg':'#07090F','card':'#0E1320','accent':'#0088FF','accent2':'#00F0FF','danger':'#FF0055','ok':'#2BD97C','text':'#E0E6ED','sub':'#7A8699','glow':'#0088FF44'},
 'Bifrost Neon':{'bg':'#05060E','card':'#101A33','accent':'#7C4DFF','accent2':'#00E5FF','danger':'#FF3D81','ok':'#00E676','text':'#EAF2FF','sub':'#8FA3C8','glow':'#7C4DFF44'},
 'Vault Amber':{'bg':'#0B0906','card':'#171208','accent':'#FFB300','accent2':'#FFE082','danger':'#FF5252','ok':'#9CCC65','text':'#F5EBD8','sub':'#A08C6A','glow':'#FFB30044'},
 'Matrix Green':{'bg':'#030803','card':'#0A140A','accent':'#00C853','accent2':'#B2FF59','danger':'#FF1744','ok':'#00E676','text':'#D8F5D8','sub':'#6F9F6F','glow':'#00C85344'},
 'Crimson Rain':{'bg':'#0A0508','card':'#160B10','accent':'#FF1744','accent2':'#FF8A80','danger':'#FF9100','ok':'#69F0AE','text':'#FBE9EC','sub':'#B07C86','glow':'#FF174444'},
 'Paper Light':{'bg':'#F2F4F8','card':'#FFFFFF','accent':'#1565C0','accent2':'#0097A7','danger':'#C62828','ok':'#2E7D32','text':'#1A2230','sub':'#5F6B7A','glow':'#1565C022'}}
LANGS={'ru':'Русский','en':'English','ja':'日本語','zh':'中文'}
T={'ru':{'tab1':'Прошивка','tab2':'Журнал','classic':'Загрузчики архивов BL/AP/CP/CSC + PIT','dyn':'Очередь разделов','add':'➕ Слот','multi':'📦 Добавить файлы','flash':'⚡ STRIKE','kill':'⛔ KILL','sett':'Настройки','restart':'Язык применится после перезапуска','upd':'Обновление','theme':'Тема','lang':'Язык','savepit':'Save PIT','fixmac':'Выгрузить kext и снять карантин'},
'en':{'tab1':'Flash','tab2':'Log','classic':'Archive loaders BL/AP/CP/CSC + PIT','dyn':'Partition queue','add':'➕ Slot','multi':'📦 Add files','flash':'⚡ STRIKE','kill':'⛔ KILL','sett':'Settings','restart':'Language applies after restart','upd':'Update','theme':'Theme','lang':'Language','savepit':'Save PIT','fixmac':'Unload kexts & clear quarantine'},
'ja':{'tab1':'書き込み','tab2':'ログ','classic':'アーカイブローダ BL/AP/CP/CSC + PIT','dyn':'パーティションキュー','add':'➕ スロット','multi':'📦 ファイル追加','flash':'⚡ STRIKE','kill':'⛔ 停止','sett':'設定','restart':'再起動後に適用','upd':'更新','theme':'テーマ','lang':'言語','savepit':'PIT 保存','fixmac':'kext 解除と隔離解除'},
'zh':{'tab1':'刷写','tab2':'日志','classic':'归档加载器 BL/AP/CP/CSC + PIT','dyn':'分区队列','add':'➕ 槽位','multi':'📦 添加文件','flash':'⚡ STRIKE','kill':'⛔ 强停','sett':'设置','restart':'重启后生效','upd':'更新','theme':'主题','lang':'语言','savepit':'保存 PIT','fixmac':'卸载 kext 并解除隔离'}}
PARTMAP={'boot':'BOOT','recovery':'RECOVERY','vbmeta_system':'VBMETA_SYSTEM','vbmeta':'VBMETA','super':'SUPER','system':'SYSTEM','vendor':'VENDOR','userdata':'USERDATA','modem':'MODEM','non-hlos':'MODEM','cache':'CACHE','dtbo':'DTBO','sboot':'SBOOT','up_param':'UP_PARAM','param':'PARAM','optics':'OPTICS','prism':'PRISM'}
DANGER={'SBOOT','BL1','BL2','PARAM','UP_PARAM'}
PLG_SHA="NAME='sha256 guard'\ndef on_flash_start(app, cmd):\n    import hashlib, os\n    for t in cmd[1:]:\n        if os.path.isfile(t):\n            app.log('[guard] %s %s' % (os.path.basename(t), hashlib.sha256(open(t,'rb').read()).hexdigest()[:10]), 'ok')\n"
PLG_LOG="NAME='log export'\ndef on_startup(app):\n    app.add_hdr('\\U0001F4BE', app.export_log)\n"
class Eng:
 def __init__(s):
  s.p=None
 def bin(s):
  base=getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__)))
  n='heimdall.exe' if os.name=='nt' else 'heimdall'
  p=os.path.join(base,n)
  if not os.path.exists(p):
   p=shutil.which('heimdall') or p
  if os.path.exists(p) and os.name!='nt':
   try:
    os.chmod(p,0o755)
   except Exception:
    pass
  return p
 def run(s,cmd,cb):
  s.p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
  for ln in s.p.stdout:
   cb(ln.rstrip())
  rc=s.p.wait();s.p=None;return rc
 def kill(s):
  if s.p:
   try:
    s.p.kill()
   except Exception:
    pass
class NeonBtn(tk.Canvas):
 def __init__(s,master,text,command,bg=None,fg='#000',w=140,h=38,radius=10,font=None,pulse=False,**kw):
  th=master.th if hasattr(master,'th') else {'bg':'#07090F','card':'#0E1320','accent':'#0088FF','accent2':'#00F0FF','text':'#E0E6ED'}
  s.th=th;s.bg=bg or th['accent'];s.fg=fg;s.text=text;s.command=command
  s.w=w;s.h=h;s.radius=radius
  s.font=font or ('Segoe UI',11,'bold') if 'STRIKE' in text else ('Segoe UI',9)
  s.pulse=pulse;s.pulse_on=False;s.pulse_id=None
  tk.Canvas.__init__(s,master,width=w,height=h,bg=th['bg'],highlightthickness=0,**kw)
  s._draw(s.bg,0)
  s.bind('<Enter>',lambda e:s._draw(th['accent2'] if bg==th['accent'] else s._lighten(s.bg),1))
  s.bind('<Leave>',lambda e:s._draw(s.bg,0))
  s.bind('<Button-1>',lambda e:(s._draw(s._darken(s.bg),2),command()))
  s.bind('<ButtonRelease-1>',lambda e:s._draw(s.bg,0))
  if pulse:
   s._start_pulse()
 def _lighten(s,c):
  try:
   r,g,b=int(c[1:3],16),int(c[3:5],16),int(c[5:7],16)
   return '#%02x%02x%02x'%(min(255,r+40),min(255,g+40),min(255,b+40))
  except:
   return c
 def _darken(s,c):
  try:
   r,g,b=int(c[1:3],16),int(c[3:5],16),int(c[5:7],16)
   return '#%02x%02x%02x'%(max(0,r-40),max(0,g-40),max(0,b-40))
  except:
   return c
 def _draw(s,fill,lift):
  s.delete('all')
  r=s.radius;L=lift;W=s.w-2*L;H=s.h-2*L
  x1,y1,x2,y2=L,L,L+W,L+H
  s.create_arc(x1,y1,x1+2*r,y1+2*r,start=90,extent=90,style='arc',outline=fill,width=2)
  s.create_arc(x2-2*r,y1,x2,y1+2*r,start=0,extent=90,style='arc',outline=fill,width=2)
  s.create_arc(x1,y2-2*r,x1+2*r,y2,start=180,extent=90,style='arc',outline=fill,width=2)
  s.create_arc(x2-2*r,y2-2*r,x2,y2,start=270,extent=90,style='arc',outline=fill,width=2)
  s.create_line(x1+r,y1,x2-r,y1,fill=fill,width=2)
  s.create_line(x1+r,y2,x2-r,y2,fill=fill,width=2)
  s.create_line(x1,y1+r,x1,y2-r,fill=fill,width=2)
  s.create_line(x2,y1+r,x2,y2-r,fill=fill,width=2)
  s.create_text(s.w/2,s.h/2,text=s.text,fill=s.fg,font=s.font)
 def _start_pulse(s):
  def tick():
   if s.pulse:
    s.pulse_on=not s.pulse_on
    if s.pulse_on:
     s.configure(highlightbackground=s.th['accent2'],highlightthickness=3)
    else:
     s.configure(highlightbackground=s.th['bg'],highlightthickness=0)
    s.pulse_id=s.after(800,tick)
  tick()
 def stop_pulse(s):
  s.pulse=False
  if s.pulse_id:
   s.after_cancel(s.pulse_id)
  s.configure(highlightbackground=s.th['bg'],highlightthickness=0)
class Station(tk.Tk):
 def __init__(s):
  tk.Tk.__init__(s)
  s.cfg=s.ld();s.lang=s.cfg.get('lang','')
  if s.lang not in T:
   try:
    s.lang=(locale.getlocale()[0] or 'en')[:2]
   except Exception:
    s.lang='en'
  if s.lang not in T:
   s.lang='en'
  s.th=dict(THEMES[s.cfg.get('theme','Storm Blue')])
  if s.cfg.get('accent'):
   s.th['accent']=s.cfg['accent']
  s.font_name=s.cfg.get('font','')
  s.font_size=s.cfg.get('size',10)
  s.eng=Eng();s.q=queue.Queue();s.busy=False;s.rows=[];s.tmp_dirs=[];s.tick=0;s.hdr_btns=[];s.lastb=0;s.lastt=time.time()
  s.title(APP+' '+VER+' | Download Mode (Loke Protocol)')
  s.geometry('1000x800');s.configure(bg=s.th['bg'])
  s.protocol('WM_DELETE_WINDOW',s.on_close)
  s.apply_style()
  s.plugins=s.load_plugins()
  s.ui()
  for fn,m in s.plugins:
   if hasattr(m,'on_startup'):
    try:
     m.on_startup(s)
    except Exception as e:
     s.log('plugin %s startup: %s'%(fn,e),'warn')
  s.os_check();s.pulse();s.poll()
 def apply_style(s):
  st=ttk.Style(s)
  st.theme_use('default')
  st.configure('TNotebook',background=s.th['bg'],borderwidth=0)
  st.configure('TNotebook.Tab',background=s.th['card'],foreground=s.th['text'],padding=[16,8],font=(s.font_name or 'Segoe UI',11,'bold'))
  st.map('TNotebook.Tab',background=[('selected',s.th['accent'])],foreground=[('selected','#000')])
  st.configure('TCombobox',fieldbackground=s.th['bg'],foreground=s.th['text'],background=s.th['card'],arrowcolor=s.th['accent'])
  st.configure('TProgressbar',troughcolor=s.th['card'],background=s.th['accent2'])
  st.configure('TCheckbutton',background=s.th['card'],foreground=s.th['text'])
  st.configure('TScale',background=s.th['bg'])
  st.configure('TLabel',background=s.th['bg'],foreground=s.th['text'])
  st.configure('TFrame',background=s.th['bg'])
 def on_close(s):
  for d in s.tmp_dirs:
   shutil.rmtree(d,ignore_errors=True)
  s.destroy()
 def tr(s,k):
  return T[s.lang].get(k,k)
 def fnt(s,sz=10,w=''):
  name=s.font_name or 'Segoe UI'
  n=max(8,int(round(sz*s.font_size/10.0)))
  return (name,n,w) if w else (name,n)
 def ld(s):
  try:
   return json.load(open(CFG))
  except Exception:
   return {'theme':'Storm Blue','font':'','size':10,'lang':'','confirm':True,'disabled':[],'post':'reboot'}
 def sv(s):
  os.makedirs(CFGDIR,exist_ok=True);json.dump(s.cfg,open(CFG,'w'))
 def load_plugins(s):
  d=os.path.join(CFGDIR,'plugins');os.makedirs(d,exist_ok=True)
  for nm,src in [('sha256_guard.py',PLG_SHA),('log_export.py',PLG_LOG)]:
   fp=os.path.join(d,nm)
   if not os.path.exists(fp):
    open(fp,'w').write(src)
  out=[]
  for fn in sorted(os.listdir(d)):
   if not fn.endswith('.py') or fn in s.cfg.get('disabled',[]):
    continue
   try:
    import importlib.util as iu
    sp=iu.spec_from_file_location('mj_'+fn[:-3],os.path.join(d,fn))
    m=iu.module_from_spec(sp);sp.loader.exec_module(m);out.append((fn,m))
   except Exception as e:
    s.log('plugin %s broken: %s'%(fn,e),'warn')
  return out
 def hook(s,name,*a):
  for fn,m in s.plugins:
   if hasattr(m,name):
    try:
     getattr(m,name)(s,*a)
    except Exception as e:
     s.log('plugin %s: %s'%(fn,e),'warn')
 def add_hdr(s,text,cmd):
  if text in [t for t,_ in s.hdr_btns]:
   return
  s.hdr_btns.append((text,cmd))
  if hasattr(s,'hdr'):
   btn=tk.Button(s.hdr,text=text,command=cmd,bg=s.th['card'],fg=s.th['accent'],relief='flat',font=s.fnt(9),cursor='hand2',padx=8,pady=4)
   btn.pack(side='right',padx=4)
   btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['accent'],fg='#000'))
   btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['card'],fg=s.th['accent']))
 def log(s,m,t='c'):
  s.q.put((m,t));s.hook('on_log',m,t)
 def export_log(s):
  p=filedialog.asksaveasfilename(defaultextension='.log')
  if p:
   open(p,'w').write(s.txt.get('1.0','end'))
 def ui(s):
  s.hdr=tk.Frame(s,bg=s.th['bg'],height=50);s.hdr.pack(fill='x')
  s.hdr.pack_propagate(False)
  tk.Label(s.hdr,text='⚡ '+APP+' '+VER,fg=s.th['accent2'],bg=s.th['bg'],font=s.fnt(16,'bold')).pack(side='left',padx=16,pady=10)
  tk.Label(s.hdr,text='Download Mode (Loke Protocol)',fg=s.th['sub'],bg=s.th['bg'],font=s.fnt(9)).pack(side='left',pady=10)
  tk.Button(s.hdr,text='ℹ️',command=s.update,bg=s.th['card'],fg=s.th['accent'],relief='flat',font=s.fnt(10),cursor='hand2',padx=10,pady=6).pack(side='right',padx=4)
  tk.Button(s.hdr,text='⚙️',command=s.settings,bg=s.th['card'],fg=s.th['accent'],relief='flat',font=s.fnt(10),cursor='hand2',padx=10,pady=6).pack(side='right',padx=4)
  for text,cmd in s.hdr_btns:
   btn=tk.Button(s.hdr,text=text,command=cmd,bg=s.th['card'],fg=s.th['accent'],relief='flat',font=s.fnt(9),cursor='hand2',padx=8,pady=4)
   btn.pack(side='right',padx=4)
   btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['accent'],fg='#000'))
   btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['card'],fg=s.th['accent']))
  if platform.system()=='Darwin':
   db=tk.Frame(s,bg=s.th['card'],highlightbackground=s.th['accent'],highlightthickness=1);db.pack(fill='x',padx=12,pady=6)
   s.drv=tk.Label(db,text='kext: scanning…',bg=s.th['card'],fg=s.th['sub'],font=s.fnt(9));s.drv.pack(side='left',padx=12,pady=6)
   tk.Button(db,text=s.tr('fixmac'),command=s.fix_mac,bg=s.th['danger'],fg='#FFF',relief='flat',font=s.fnt(9,'bold'),cursor='hand2',padx=10,pady=4).pack(side='right',padx=8,pady=4)
   s.scan_kexts()
  bar=tk.Frame(s,bg=s.th['bg']);bar.pack(fill='x',padx=12,pady=6)
  s.ring=tk.Canvas(bar,width=48,height=48,bg=s.th['bg'],highlightthickness=0);s.ring.pack(side='left',padx=8)
  s.arc=s.ring.create_arc(6,6,42,42,start=0,extent=300,outline=s.th['danger'],width=4,style='arc')
  s.arc_bg=s.ring.create_arc(6,6,42,42,start=0,extent=360,outline=s.th['card'],width=4,style='arc')
  s.ring.lower(s.arc_bg)
  s.state=tk.Label(bar,text='OFFLINE',fg=s.th['sub'],bg=s.th['bg'],font=s.fnt(11,'bold'));s.state.pack(side='left',padx=8)
  s.pb=ttk.Progressbar(bar,length=300,mode='determinate');s.pb.pack(side='left',padx=12)
  s.stage=tk.Label(bar,text='',fg=s.th['accent2'],bg=s.th['bg'],font=s.fnt(9));s.stage.pack(side='left')
  s.nb=ttk.Notebook(s);s.nb.pack(fill='both',expand=1,padx=12,pady=8)
  f1=tk.Frame(s.nb,bg=s.th['bg']);s.nb.add(f1,text=s.tr('tab1'))
  f2=tk.Frame(s.nb,bg=s.th['bg']);s.nb.add(f2,text=s.tr('tab2'))
  c1=s.card(f1,s.tr('classic'))
  s.files={}
  for n in ['BL','AP','CP','CSC']:
   w=tk.Frame(c1,bg=s.th['card']);w.pack(fill='x',padx=12,pady=4)
   tk.Label(w,text=n,width=4,fg=s.th['accent2'],bg=s.th['card'],font=s.fnt(11,'bold')).pack(side='left',padx=8)
   v=tk.StringVar();s.files[n]=v
   tk.Entry(w,textvariable=v,bg=s.th['bg'],fg=s.th['text'],insertbackground=s.th['accent2'],relief='flat',font=s.fnt(10)).pack(side='left',fill='x',expand=1,padx=8,pady=6)
   btn=tk.Button(w,text='📁',command=lambda n=n,v=v:s.ingest_pick(n,v),bg=s.th['accent'],fg='#000',relief='flat',font=s.fnt(10,'bold'),cursor='hand2',padx=12,pady=4)
   btn.pack(side='right',padx=6,pady=4)
   btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['accent2']))
   btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['accent']))
  w=tk.Frame(c1,bg=s.th['card']);w.pack(fill='x',padx=12,pady=4)
  tk.Label(w,text='PIT',width=4,fg=s.th['accent2'],bg=s.th['card'],font=s.fnt(11,'bold')).pack(side='left',padx=8)
  s.pitv=tk.StringVar();tk.Entry(w,textvariable=s.pitv,bg=s.th['bg'],fg=s.th['text'],relief='flat',font=s.fnt(10)).pack(side='left',fill='x',expand=1,padx=8,pady=6)
  btn=tk.Button(w,text='📁',command=lambda:s.pick(s.pitv),bg=s.th['accent'],fg='#000',relief='flat',font=s.fnt(10,'bold'),cursor='hand2',padx=12,pady=4)
  btn.pack(side='right',padx=4,pady=4)
  btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['accent2']))
  btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['accent']))
  btn2=tk.Button(w,text=s.tr('savepit'),command=s.save_pit,bg=s.th['card'],fg=s.th['accent2'],relief='flat',font=s.fnt(9,'bold'),cursor='hand2',padx=10,pady=4)
  btn2.pack(side='right',padx=4,pady=4)
  btn2.bind('<Enter>',lambda e,b=btn2:b.configure(bg=s.th['accent'],fg='#000'))
  btn2.bind('<Leave>',lambda e,b=btn2:b.configure(bg=s.th['card'],fg=s.th['accent2']))
  opt=tk.Frame(c1,bg=s.th['card']);opt.pack(fill='x',padx=12,pady=6)
  s.repart=tk.BooleanVar()
  tk.Checkbutton(opt,text='Re-Partition',variable=s.repart,bg=s.th['card'],fg=s.th['text'],selectcolor=s.th['bg'],font=s.fnt(10),cursor='hand2').pack(side='left',padx=8)
  tk.Label(opt,text='post:',bg=s.th['card'],fg=s.th['sub'],font=s.fnt(10)).pack(side='left',padx=(16,4))
  s.postv=tk.StringVar(value=s.cfg.get('post','reboot'))
  ttk.Combobox(opt,textvariable=s.postv,values=['reboot','no-reboot','poweroff'],state='readonly',width=12,font=s.fnt(10)).pack(side='left',padx=4)
  btn=tk.Button(opt,text='vbmeta_disabled',command=s.vbmeta,bg=s.th['card'],fg=s.th['accent2'],relief='flat',font=s.fnt(9,'bold'),cursor='hand2',padx=10,pady=4)
  btn.pack(side='right',padx=8)
  btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['accent'],fg='#000'))
  btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['card'],fg=s.th['accent2']))
  c2=s.card(f1,s.tr('dyn'))
  s.dyn=tk.Frame(c2,bg=s.th['card']);s.dyn.pack(fill='both',expand=1,padx=8,pady=4)
  for d in list(s.rows):
   s.add_row(d)
  rb=tk.Frame(c2,bg=s.th['card']);rb.pack(fill='x',padx=8,pady=6)
  NeonBtn(rb,s.tr('add'),lambda:s.add_row(),bg=s.th['card'],fg=s.th['accent2'],w=140,h=36,font=s.fnt(10,'bold')).pack(side='left',padx=4)
  NeonBtn(rb,s.tr('multi'),s.multi,bg=s.th['card'],fg=s.th['accent2'],w=180,h=36,font=s.fnt(10,'bold')).pack(side='left',padx=4)
  bot=tk.Frame(f1,bg=s.th['bg']);bot.pack(fill='x',padx=12,pady=10)
  s.strike_btn=NeonBtn(bot,s.tr('flash'),s.flash,bg=s.th['accent'],fg='#000',w=200,h=50,font=s.fnt(14,'bold'),pulse=True)
  s.strike_btn.pack(side='left',padx=4)
  NeonBtn(bot,s.tr('kill'),s.kill,bg=s.th['danger'],fg='#FFF',w=140,h=50,font=s.fnt(12,'bold')).pack(side='left',padx=8)
  s.txt=tk.Text(f2,bg='#000' if s.th['bg']<'#808080' else '#FFFFFF',fg=s.th['accent2'],relief='flat',font=('Consolas',10),wrap='word')
  s.txt.pack(fill='both',expand=1,padx=12,pady=12)
 def card(s,parent,title):
  f=tk.Frame(parent,bg=s.th['card'],highlightbackground=s.th['glow'] if 'glow' in s.th else s.th['accent'],highlightthickness=2)
  f.pack(fill='x',padx=12,pady=8)
  hdr=tk.Frame(f,bg=s.th['card']);hdr.pack(fill='x')
  tk.Label(hdr,text=title,bg=s.th['card'],fg=s.th['accent'],font=s.fnt(12,'bold')).pack(anchor='w',padx=12,pady=8)
  tk.Frame(hdr,bg=s.th['accent'],height=2).pack(fill='x',padx=12)
  return f
 def add_row(s,d=None):
  if d is None:
   d={'en':True,'path':'','part':'BOOT'};s.rows.append(d)
  w=tk.Frame(s.dyn,bg=s.th['card']);w.pack(fill='x',pady=2)
  en=tk.BooleanVar(value=d['en'])
  tk.Checkbutton(w,variable=en,bg=s.th['card'],selectcolor=s.th['bg'],command=lambda:d.update(en=en.get())).pack(side='left',padx=4)
  pv=tk.StringVar(value=d['path']);pv.trace_add('write',lambda *e:d.update(path=pv.get()))
  tk.Entry(w,textvariable=pv,bg=s.th['bg'],fg=s.th['text'],width=24,relief='flat',font=s.fnt(10)).pack(side='left',padx=4,fill='x',expand=1)
  btn=tk.Button(w,text='📁',command=lambda:s.pick(pv),bg=s.th['accent'],fg='#000',relief='flat',font=s.fnt(9,'bold'),cursor='hand2',padx=8,pady=2)
  btn.pack(side='left',padx=2)
  btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['accent2']))
  btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['accent']))
  pt=tk.StringVar(value=d['part']);pt.trace_add('write',lambda *e:d.update(part=pt.get()))
  ttk.Combobox(w,textvariable=pt,values=['BOOT','RECOVERY','VBMETA','VBMETA_SYSTEM','SYSTEM','SUPER','VENDOR','USERDATA','MODEM','CACHE','DTBO','SBOOT','PARAM','UP_PARAM','OPTICS','PRISM'],width=12,font=s.fnt(9)).pack(side='left',padx=4)
  def rm():
   if d in s.rows:
    s.rows.remove(d)
   w.destroy()
  btn=tk.Button(w,text='❌',command=rm,bg=s.th['danger'],fg='#FFF',relief='flat',font=s.fnt(9,'bold'),cursor='hand2',padx=8,pady=2)
  btn.pack(side='right',padx=4)
  btn.bind('<Enter>',lambda e,b=btn:b.configure(bg=s.th['danger']))
  btn.bind('<Leave>',lambda e,b=btn:b.configure(bg=s.th['danger']))
 def pick(s,v):
  p=filedialog.askopenfilename()
  if p:
   v.set(p)
 def ingest_pick(s,n,v):
  p=filedialog.askopenfilename(filetypes=[('Archive','*.tar *.tar.md5 *.zip'),('Any','*')])
  if not p:
   return
  v.set(p);s.ingest(p)
 def multi(s):
  for p in filedialog.askopenfilenames(filetypes=[('Images','*.img *.bin *.lz4 *.pit *.tar *.tar.md5 *.zip')]):
   s.ingest(p)
 def md5_check(s,p):
  if not p.lower().endswith('.tar.md5'):
   return True
  data=open(p,'rb').read()
  ok=hashlib.md5(data[:-32]).hexdigest().encode()==data[-32:].strip().lower()
  s.log(('MD5 OK: ' if ok else 'MD5 BROKEN: ')+os.path.basename(p),'ok' if ok else 'warn')
  return ok
 def unlz4(s,path):
  out=path[:-4]
  if LZF:
   open(out,'wb').write(LZF.decompress(open(path,'rb').read()))
  else:
   subprocess.run(['lz4','-df',path,out],check=True)
  return out
 def map_part(s,name):
  n=os.path.basename(name).lower()
  stem=os.path.splitext(n)[0]
  for k in ['up_param','vbmeta_system','non-hlos']:
   if k in stem:
    return PARTMAP[k]
  for k,v in PARTMAP.items():
   if stem==k or stem.startswith(k+'.'):
    return v
  return stem.upper()
 def push(s,path):
  if path.lower().endswith('.pit'):
   s.pitv.set(path);return
  s.rows.append({'en':True,'path':path,'part':s.map_part(path)})
  s.add_row(s.rows[-1])
 def ingest(s,p):
  low=p.lower()
  if low.endswith('.pit'):
   s.pitv.set(p);return
  if low.endswith('.lz4'):
   s.push(s.unlz4(p));return
  if low.endswith('.img') or low.endswith('.bin'):
   s.push(p);return
  if not s.md5_check(p):
   pass
  tmp=tempfile.mkdtemp(prefix='mjolnir_');s.tmp_dirs.append(tmp)
  if low.endswith('.zip'):
   z=zipfile.ZipFile(p);names=z.namelist()
   if any('META-INF/com/google/android/updater-script' in n or 'META-INF/com/google/android/update-binary' in n for n in names):
    s.log('flashable ZIP (TWRP/OrangeFox) detected: Download Mode cannot flash it directly. Flash recovery.img first, then install this ZIP from recovery or via ADB Sideload.','warn')
    if messagebox.askyesno('ADB','Sideload this ZIP now?'):
     s.sideload(p)
    return
   for n in names:
    b=os.path.basename(n)
    if not b or n.endswith('/'):
     continue
    if b.lower().endswith(('.img','.bin','.lz4','.pit','.tar','.tar.md5')):
     out=os.path.join(tmp,b);open(out,'wb').write(z.read(n))
     s.ingest(out)
   return
  try:
   t=tarfile.open(p,'r:*')
  except Exception:
   t=tarfile.open(p,'r:')
  for m in t.getmembers():
   if not m.isfile():
    continue
   b=os.path.basename(m.name)
   if b.lower().endswith(('.img','.bin','.lz4','.pit')):
    f=t.extractfile(m)
    if f:
     out=os.path.join(tmp,b);open(out,'wb').write(f.read())
     if out.lower().endswith('.lz4'):
      out=s.unlz4(out)
     s.push(out)
 def save_pit(s):
  p=filedialog.asksaveasfilename(defaultextension='.pit',initialfile='device.pit')
  if not p:
   return
  def run():
   cmd=[s.eng.bin(),'download-pit','--output',p]
   if platform.system()=='Darwin':
    shell=' '.join(shlex.quote(x) for x in cmd)
    cmd=['osascript','-e','do shell script '+json.dumps(shell)+' with administrator privileges']
   rc=s.eng.run(cmd,lambda ln:s.log(ln,'c'))
   if rc==0:
    s.pitv.set(p);s.log('PIT saved: '+p,'ok')
   else:
    s.log('download-pit failed rc=%s'%rc,'warn')
  threading.Thread(target=run,daemon=True).start()
 def scan_kexts(s):
  bad=[]
  try:
   out=subprocess.check_output(['kextstat'],text=True)
   for k in ['com.apple.driver.usb.cdc','com.apple.driver.AppleUSBCDC','AppleUSBCDC','usbserial','ch34','cp210']:
    if k in out:
     bad.append(k)
  except Exception:
   pass
  if hasattr(s,'drv'):
   s.drv.config(text=('kext conflict: '+', '.join(bad)) if bad else 'kext: clean',fg=s.th['danger'] if bad else s.th['ok'])
  s._bad=bad
 def fix_mac(s):
  cmds=['kextunload -b '+k for k in getattr(s,'_bad',[])]+['xattr -cr '+shlex.quote(os.path.dirname(s.eng.bin()))]
  script=' ; '.join(cmds)
  def run():
   subprocess.run(['osascript','-e','do shell script '+json.dumps(script)+' with administrator privileges'])
   s.scan_kexts();s.log('kexts unloaded, quarantine cleared','ok')
  threading.Thread(target=run,daemon=True).start()
 def vbmeta(s):
  p=filedialog.asksaveasfilename(defaultextension='.img',initialfile='vbmeta_disabled.img')
  if p:
   open(p,'wb').write(b'AVB0'+b'\x00'*4+b'\x03\x00\x00\x00'+b'\x00'*4084);s.log('vbmeta written: '+p,'ok')
 def sideload(s,z):
  s.busy=True
  def run():
   try:
    subprocess.run(['adb','reboot','sideload'],check=1)
    time.sleep(5)
    rc=subprocess.call(['adb','sideload',z]);s.log('sideload rc=%s'%rc,'ok' if rc==0 else 'warn')
   except Exception as e:
    s.log('adb: %s'%e,'warn')
   finally:
    s.busy=False
  threading.Thread(target=run,daemon=True).start()
 def os_check(s):
  sy=platform.system()
  if sy=='Windows':
   s.log('win: WinUSB/libusbK via Zadig for VID 04E8','c')
  elif sy=='Linux':
   if not os.access('/dev/bus/usb',os.W_OK):
    s.log('linux: no usb perms, add udev rule for 04e8','warn')
 def preflight(s,active):
  for d in active:
   if not os.path.exists(d['path']) or os.path.getsize(d['path'])==0:
    s.log('missing or empty: '+d['path'],'warn');messagebox.showerror(APP,'Missing/empty: '+d['path']);return False
  parts=[d['part'] for d in active]
  if len(parts)!=len(set(parts)):
   messagebox.showerror(APP,'Duplicate partitions in queue');return False
  if s.repart.get() and not s.pitv.get().strip():
   messagebox.showerror(APP,'Re-Partition requires a .pit file');return False
  hit=DANGER & set(parts)
  if hit or s.repart.get():
   msg=('Dangerous bootloader partitions: '+', '.join(sorted(hit))+'. ' if hit else '')+'Re-Partition can brick the device. Continue?'
   if not messagebox.askyesno(APP+' pre-flight',msg):
    return False
  return True
 def pulse(s):
  s.tick+=1
  if s.busy:
   s.ring.itemconfig(s.arc,start=(s.tick*24)%360,outline=s.th['accent2'] if s.tick%2 else s.th['accent'])
   s.pb.step(1)
  else:
   s.ring.itemconfig(s.arc,outline=s.th['danger'])
  s.after(120,s.pulse)
 def poll(s):
  try:
   while True:
    m,t=s.q.get_nowait()
    col={'c':s.th['accent2'],'ok':s.th['ok'],'warn':s.th['danger']}.get(t,s.th['accent2'])
    s.txt.insert('end',datetime.datetime.now().strftime('%H:%M:%S')+' '+m+'\n',t);s.txt.tag_config(t,foreground=col);s.txt.see('end')
  except queue.Empty:
   pass
  s.after(100,s.poll)
 def online(s,ln):
  s.log(ln,'c')
  m=re.search(r'(\d+)\s*%',ln)
  if not m:
   m2=re.search(r'(\d+)/(\d+)',ln)
   if m2:
    a,b=map(int,m2.groups())
    if b>0:
     now=time.time();dt=max(now-s.lastt,1e-6)
     sp=(a-s.lastb)/dt
     s.lastb,s.lastt=a,now
     s.pb['value']=min(100,a*100//b)
     s.stage.config(text='%d%% %.1f KB/s'%(s.pb['value'],sp/1024))
     return
  if m:
   s.pb['value']=int(m.group(1));s.stage.config(text=m.group(1)+'% '+ln[:40])
  else:
   mp=re.search(r'([A-Z][A-Z0-9_]{2,})\s+(partition|uploaded|flashed)',ln)
   if mp:
    s.stage.config(text=mp.group(1));s.pb['value']=0
 def flash(s):
  if s.busy:
   return
  active=[d for d in s.rows if d['en'] and d['path'].strip()]
  if not active:
   s.log('queue is empty','warn');return
  if s.cfg.get('confirm',True) and not messagebox.askyesno(APP,s.tr('flash')+'?'):
   return
  if not s.preflight(active):
   return
  s.busy=True;s.state.config(text='FLASHING',fg=s.th['accent']);s.pb['value']=0;s.lastb=0;s.lastt=time.time()
  if hasattr(s,'strike_btn') and s.strike_btn:
   s.strike_btn.stop_pulse()
  def run():
   try:
    cmd=[s.eng.bin(),'flash']
    if s.repart.get():
     cmd.append('--repartition')
    if s.postv.get() in ('no-reboot','poweroff'):
     cmd.append('--no-reboot')
    pit=s.pitv.get().strip()
    if pit and os.path.exists(pit):
     cmd+=['--pit',pit]
    for d in active:
     cmd+=['--'+d['part'],d['path']]
    s.hook('on_flash_start',cmd)
    s.log(' '.join(cmd),'c')
    if platform.system()=='Darwin':
     shell=' '.join(shlex.quote(x) for x in cmd)
     cmd=['osascript','-e','do shell script '+json.dumps(shell)+' with administrator privileges']
    rc=s.eng.run(cmd,s.online)
    s.hook('on_flash_done',rc)
    if rc==0:
     s.log('SUCCESS','ok');s.state.config(text='SUCCESS',fg=s.th['ok']);s.pb['value']=100
     if s.postv.get()=='poweroff':
      s.log('power-off: hold VolDown+Power to leave Download Mode','c')
    else:
     s.log('FAILED rc=%s'%rc,'warn');s.state.config(text='OFFLINE',fg=s.th['sub'])
   except Exception as e:
    s.log(str(e),'warn')
   finally:
    s.busy=False
  threading.Thread(target=run,daemon=True).start()
 def kill(s):
  s.eng.kill();s.busy=False;s.log('killed','warn');s.state.config(text='OFFLINE',fg=s.th['sub'])
  if hasattr(s,'strike_btn') and s.strike_btn:
   s.strike_btn.stop_pulse()
 def settings(s):
  w=tk.Toplevel(s);w.configure(bg=s.th['bg']);w.title(s.tr('sett'));w.grab_set()
  def row(t):
   tk.Label(w,text=t,bg=s.th['bg'],fg=s.th['text'],font=s.fnt(10,'bold')).pack(anchor='w',padx=12,pady=(10,2))
  row(s.tr('theme'))
  cb=ttk.Combobox(w,values=list(THEMES.keys()),state='readonly');cb.set(s.cfg.get('theme','Storm Blue'));cb.pack(padx=12)
  cb.bind('<<ComboboxSelected>>',lambda e:s.cfg.update(theme=cb.get()))
  row('accent override')
  def ac():
   c=colorchooser.askcolor(s.th['accent'])[1]
   if c:
    s.cfg['accent']=c
  tk.Button(w,text='pick color',command=ac,bg=s.th['card'],fg=s.th['text']).pack(padx=12)
  row('font / size')
  ff=ttk.Combobox(w,values=['','Segoe UI','Consolas','JetBrains Mono','Monaco','Noto Sans'],state='readonly');ff.set(s.cfg.get('font',''));ff.pack(padx=12)
  ff.bind('<<ComboboxSelected>>',lambda e:s.cfg.update(font=ff.get()))
  fs=tk.Spinbox(w,from_=9,to=16,width=5);fs.delete(0,'end');fs.insert(0,s.cfg.get('size',10));fs.pack(padx=12)
  fs.bind('<Return>',lambda e:s.cfg.update(size=int(fs.get())))
  row(s.tr('lang'))
  lg=ttk.Combobox(w,values=list(LANGS.values()),state='readonly');lg.set(LANGS[s.lang]);lg.pack(padx=12)
  lg.bind('<<ComboboxSelected>>',lambda e:(s.cfg.update(lang=[a for a,b in LANGS.items() if b==lg.get()][0]),messagebox.showinfo(s.tr('upd'),s.tr('restart'))))
  v=tk.BooleanVar(value=s.cfg.get('confirm',True))
  tk.Checkbutton(w,text='confirm before flash',variable=v,bg=s.th['bg'],fg=s.th['text'],selectcolor=s.th['card'],command=lambda:s.cfg.update(confirm=v.get())).pack(anchor='w',padx=12)
  row('plugins')
  lb=tk.Listbox(w,bg=s.th['card'],fg=s.th['text'],height=4);lb.pack(padx=12,fill='x')
  for fn,m in s.plugins:
   lb.insert('end',fn)
  def tog():
   sel=lb.curselection()
   if not sel:
    return
   fn=lb.get(sel[0]);dis=set(s.cfg.get('disabled',[]))
   if fn in dis:
    dis.discard(fn)
   else:
    dis.add(fn)
   s.cfg['disabled']=list(dis)
  def openplug():
   d=os.path.join(CFGDIR,'plugins');sy=platform.system()
   if sy=='Darwin':
    subprocess.Popen(['open',d])
   elif os.name=='nt':
    subprocess.Popen(['explorer',d])
   else:
    subprocess.Popen(['xdg-open',d])
  pb=tk.Frame(w,bg=s.th['bg']);pb.pack(padx=12,pady=4)
  tk.Button(pb,text='enable/disable',command=tog,bg=s.th['card'],fg=s.th['text']).pack(side='left')
  tk.Button(pb,text='open folder',command=openplug,bg=s.th['card'],fg=s.th['text']).pack(side='left',padx=6)
  tk.Button(w,text='save & apply',command=lambda:(s.sv(),s.rebuild(),w.destroy()),bg=s.th['accent'],fg='#000').pack(pady=12)
 def rebuild(s):
  pit=s.pitv.get() if hasattr(s,'pitv') else ''
  rep=s.repart.get() if hasattr(s,'repart') else False
  post=s.postv.get() if hasattr(s,'postv') else 'reboot'
  s.th=dict(THEMES[s.cfg.get('theme','Storm Blue')])
  if s.cfg.get('accent'):
   s.th['accent']=s.cfg['accent']
  s.apply_style()
  for c in s.winfo_children():
   c.destroy()
  s.ui()
  s.pitv.set(pit);s.repart.set(rep);s.postv.set(post)
 def update(s):
  try:
   req=urllib.request.Request('https://api.github.com/repos/'+REPO+'/releases/latest',headers={'User-Agent':APP})
   d=json.loads(urllib.request.urlopen(req,timeout=10).read())
   messagebox.showinfo(s.tr('upd'),d.get('tag_name','')+' | '+VER)
  except Exception as e:
   messagebox.showerror(s.tr('upd'),str(e))
def main():
 ap=argparse.ArgumentParser(prog='mjolnir')
 ap.add_argument('cmd',nargs='?',default='gui')
 for a in ['boot','recovery','vbmeta','system','super','vendor','userdata','modem','bl','ap','cp','csc','pit']:
  ap.add_argument('--'+a)
 ap.add_argument('--part',action='append')
 ap.add_argument('--no-reboot',action='store_true');ap.add_argument('--repartition',action='store_true')
 ap.add_argument('zip',nargs='?')
 a=ap.parse_args();e=Eng()
 if a.cmd in ('gui',''):
  Station().mainloop()
 elif a.cmd in ('flash','strike'):
  cmd=[e.bin(),'flash']
  if a.repartition:
   cmd.append('--repartition')
  if a.no_reboot:
   cmd.append('--no-reboot')
  pairs=[]
  for k in ['boot','recovery','vbmeta','system','super','vendor','userdata','modem','bl','ap','cp','csc']:
   v=getattr(a,k)
   if v:
    pairs.append((k.upper(),v))
  for x in (a.part or []):
   k,v=x.split('=',1);pairs.append((k.upper(),v))
  if a.pit:
   cmd+=['--pit',a.pit]
  for k,v in pairs:
   cmd+=['--'+k,v]
  print(' '.join(cmd));sys.exit(e.run(cmd,print))
 elif a.cmd=='pit':
  sys.exit(e.run([e.bin(),'download-pit','--output',a.zip or 'device.pit'],print))
 elif a.cmd=='vbmeta':
  out=a.zip or 'vbmeta_disabled.img'
  open(out,'wb').write(b'AVB0'+b'\x00'*4+b'\x03\x00\x00\x00'+b'\x00'*4084);print('wrote',out)
 elif a.cmd=='sideload' and a.zip:
  subprocess.run(['adb','reboot','sideload'])
  time.sleep(5);sys.exit(subprocess.call(['adb','sideload',a.zip]))
 elif a.cmd=='version':
  print(APP,VER)
 else:
  ap.error('unknown command')
if __name__=='__main__':
 main()
