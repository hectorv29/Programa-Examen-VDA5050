"""Programa de examen VDA5050 · interfaz de control de un PUDU T300 real."""
import datetime
import json
import math
import sys
import tkinter as tk
from tkinter import messagebox
from queue import Empty
from protocol import Config, Telemetry, number, obj, records, error_text, CANCEL, MANUAL_REASON, NO_ORDER
from mqtt_link import MQTTLink
from map_view import MapView

BG='#111318'; PANEL='#1b1e25'; BORDER='#373e4c'; TEXT='#eef0f5'; MUTED='#b1bac9'
BLUE='#3466d6'; GREEN='#53c69b'; RED='#f08088'; AMBER='#e6b76b'
SECONDARY='#2a303b'; INSET='#14171d'; DISABLED='#252a33'; DISABLED_TEXT='#929aa9'; HOVER='#4779e9'
# Colores semánticos: tono intenso habilitado, tono apagado bloqueado.
CONTROL_STYLES={
    'pick': ('#167548','#1c9259','#203d32','#91b8a5','#345a47'),
    'drop': ('#b43745','#ce4754','#45292f','#c6a0a5','#674047'),
    CANCEL: ('#8f2936','#a83240','#38252c','#b597a1','#593743'),
}
FONT='Segoe UI'


def enable_dpi(windows):
    """Se ejecuta antes de Tk. Una política ya fijada por el anfitrión se respeta."""
    from ctypes import c_void_p
    try:
        if windows.user32.SetProcessDpiAwarenessContext(c_void_p(-4)):  # Per-Monitor V2
            return
        if windows.kernel32.GetLastError() == 5:  # ERROR_ACCESS_DENIED
            return
    except AttributeError:
        pass
    try:
        windows.shcore.SetProcessDpiAwareness(1)  # DPI del sistema, Windows 8.1
    except (AttributeError, OSError):
        windows.user32.SetProcessDPIAware()


def create_root():
    if sys.platform == 'win32':
        import ctypes
        enable_dpi(ctypes.windll)
    return tk.Tk()


def work_area(root):
    if sys.platform == 'win32':
        import ctypes
        from ctypes.wintypes import RECT
        area = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(area), 0):
            return area.left, area.top, area.right - area.left, area.bottom - area.top
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def window_layout(area, scale):
    left, top, width, height = area
    # Reservar el marco, la barra de título y un margen dentro del área útil.
    w = min(round(1120*scale), width - round(24*scale))
    h = min(round(735*scale), height - round(52*scale))
    x = left + (width-w-round(14*scale))//2
    y = top + (height-h-round(32*scale))//2
    return f'{w}x{h}+{x}+{y}', (min(w, round(910*scale)), min(h, round(710*scale)))


def robot_icon(root, size):
    """Construir cada tamaño en su propia cuadrícula, sin ampliar un mapa de bits."""
    icon = tk.PhotoImage(master=root, width=size, height=size)
    def rect(color, x, y, w, h):
        x, y, w, h = (round(v*size/40) for v in (x,y,w,h))
        icon.put(color, to=(x,y,x+max(1,w),y+max(1,h)))
    rect(BLUE,0,0,40,40)
    rect('white',19,7,2,6)
    rect('white',8,12,24,17)
    rect(BLUE,10,14,20,13)
    rect('white',14,17,3,3)
    rect('white',23,17,3,3)
    rect('white',15,23,10,1)
    return icon


def label(parent,text='',size=11,color=TEXT,bg=PANEL,bold=False,**kw):
    return tk.Label(parent,text=text,font=(FONT,size,'bold' if bold else 'normal'),
                    fg=color,bg=bg,bd=0,padx=1,pady=0,**kw)


def button(parent,text,command,primary=False):
    return tk.Button(parent,text=text,command=command,bg=BLUE if primary else SECONDARY,fg=TEXT,
                     activebackground=HOVER if primary else '#373e4c',activeforeground='white',disabledforeground=DISABLED_TEXT,
                     relief='flat',bd=0,highlightthickness=1,highlightbackground=PANEL,highlightcolor='#82a3ff',
                     padx=14,pady=8,font=(FONT,10,'bold'),cursor='hand2')


class App:
    def __init__(self, root, cfg, *, autoconnect=True):
        self.root,self.cfg=root,cfg
        self.model=Telemetry(cfg); self.link=MQTTLink(cfg)
        self.last_logs={}; self.last_errors=None
        self.notice_until = 0
        root.title('PUDU T300 | Control VDA5050')
        # Tk ya convierte los puntos tipográficos. Solo adaptar distancias en píxeles.
        self.scale = round(root.winfo_fpixels('1i')) / 96
        geometry, minimum = window_layout(work_area(root), self.scale)
        self.compact = minimum[1] < self.px(680)
        root.geometry(geometry)
        root.minsize(*minimum)
        root.configure(bg=BG)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.build()
        if autoconnect:
            self.connect()
        else:
            self.model.broker_note = 'Sin sesión MQTT'
        self.poll()

    def px(self, value):
        return round(value*self.scale)

    def card(self,parent,title):
        p=self.px
        frame=tk.Frame(parent,bg=PANEL,highlightbackground=BORDER,highlightthickness=1)
        label(frame,title,10,MUTED,bold=True).pack(anchor='w',padx=p(13),pady=(4,2) if self.compact else (10,5))
        return frame

    def build(self):
        r=self.root
        p=self.px
        head=tk.Frame(r,bg=BG); head.pack(fill='x',padx=p(22),pady=6 if self.compact else (13,11))
        self.mark = robot_icon(r,p(40))
        r.iconphoto(True,robot_icon(r,p(16)),robot_icon(r,p(32)))
        tk.Label(head,image=self.mark,bd=0,bg=BG).pack(side='left',padx=(0,p(12)))
        brand=tk.Frame(head,bg=BG); brand.pack(side='left')
        label(brand,'PUDU T300',22,bg=BG,bold=True).pack(anchor='w')
        label(brand,'Panel de control  /  VDA5050',10,MUTED,BG).pack(anchor='w')
        self.connect_btn=button(head,'Conectar MQTT',self.toggle,True); self.connect_btn.configure(highlightbackground=BG); self.connect_btn.pack(side='right')
        endpoint=tk.Frame(head,bg=BG); endpoint.pack(side='right',padx=16)
        label(endpoint,f'{self.cfg.host}:{self.cfg.port}',11,TEXT,BG,bold=True).pack(anchor='e')
        identity = f'{self.cfg.manufacturer} / {self.cfg.serial}'
        if not self.cfg.write_confirmed:
            identity = 'Perfil provisional · Solo lectura'
        label(endpoint,identity,10,MUTED,BG).pack(anchor='e')
        cards=tk.Frame(r,bg=BG); cards.pack(fill='x',padx=p(20))
        self.values={}; self.subs={}; self.dots={}
        for i,(key,title) in enumerate((('mqtt','BROKER MQTT'),('robot','CONEXIÓN ROBOT'),('battery','BATERÍA'),('mode','MODO DE OPERACIÓN'))):
            cards.columnconfigure(i,weight=1,uniform='cards')
            f=self.card(cards,title); f.grid(row=0,column=i,sticky='nsew',padx=(0 if i==0 else 5,0 if i==3 else 5))
            self.dots[key]=tk.Canvas(f,width=p(12),height=p(12),bg=PANEL,highlightthickness=0)
            self.dots[key].place(relx=1,x=-p(12),y=(4 if self.compact else 10)+p(3),anchor='ne')
            self.dots[key].create_oval(p(2),p(2),p(10),p(10),fill=MUTED,outline='',tags='dot')
            self.values[key]=label(f,'—',19,bold=True); self.values[key].pack(anchor='w',padx=p(13))
            self.subs[key]=label(f,'Sin datos',10,MUTED,anchor='w',justify='left')
            self.subs[key].pack(anchor='w',padx=p(13),pady=(1,6 if self.compact else 10))
            f.bind('<Configure>', lambda e, sub=self.subs[key]: sub.configure(wraplength=max(1,e.width-p(26)-6)))
        body=tk.Frame(r,bg=BG); body.pack(fill='both',expand=True,padx=p(20),pady=6 if self.compact else 12)
        body.columnconfigure(0,weight=1); body.columnconfigure(1,weight=0,minsize=p(300)); body.rowconfigure(0,weight=1)
        left=tk.Frame(body,bg=PANEL,highlightbackground=BORDER,highlightthickness=1); left.grid(row=0,column=0,sticky='nsew',padx=(0,p(12)))
        bar=tk.Frame(left,bg=PANEL); bar.pack(fill='x',padx=12,pady=9)
        label(bar,'Posición en el mapa',15,bold=True).pack(side='left')
        self.mode_buttons={}
        for mode in ('3D','2D'):
            b=button(bar,mode,lambda mode=mode:self.set_mode(mode),mode=='2D'); b.pack(side='right',padx=2); self.mode_buttons[mode]=b
        button(bar,'Centrar',lambda:self.map.recenter()).pack(side='right',padx=4)
        self.map=MapView(left,self.scale)
        # Aviso temporal sobre la cuadrícula, sin mover los paneles ni abrir otra ventana.
        self.notice = tk.Frame(self.map, bg='#382c1e', highlightthickness=1,
                               highlightbackground='#946b32', padx=p(13), pady=8)
        label(self.notice, 'Orden no enviada.', 11, AMBER, '#382c1e', bold=True).pack(anchor='w')
        self.notice_text = label(self.notice, '', 10, '#ffe2b2', '#382c1e', justify='left')
        self.notice_text.pack(anchor='w', pady=(3,0))
        # Reservar espacio para las coordenadas incluso al reducir la ventana.
        info=tk.Frame(left,bg=PANEL); info.pack(side='bottom',fill='x',padx=12,pady=8)
        self.map.pack(fill='both',expand=True,padx=9)
        self.coords=label(info,'X —     Y —     θ —',13,bold=True); self.coords.pack(anchor='w')
        self.map_info=label(info,'Plano de instalaciones no importado.',10,MUTED,anchor='w',justify='left',wraplength=p(480)); self.map_info.pack(anchor='w',pady=(3,0))
        right=tk.Frame(body,bg=BG,width=p(300)); right.grid(row=0,column=1,sticky='nsew'); right.grid_propagate(False); right.columnconfigure(0,weight=1); right.rowconfigure(2,weight=1)
        order=self.card(right,'EJECUCIÓN DE ÓRDENES'); order.grid(row=0,column=0,sticky='ew',pady=(0,7))
        self.order=label(order,'—',14,bold=True,wraplength=p(270),justify='left'); self.order.pack(anchor='w',padx=p(13))
        self.order_detail=label(order,'Orden: —',10,MUTED,wraplength=p(270),justify='left'); self.order_detail.pack(anchor='w',padx=p(13),pady=(1,3))
        self.cancel = button(order,'■   Cancelar orden',lambda:self.send(CANCEL))
        self.cancel.configure(pady=5)
        self.cancel.pack(fill='x',padx=p(13),pady=(2,7))
        self.cancel_info = label(order,'',10,AMBER,wraplength=p(270),justify='left')
        lift=self.card(right,'CONTROL DE PLATAFORMA'); lift.grid(row=1,column=0,sticky='ew',pady=(0,7))
        self.up=button(lift,'⬆   ELEVAR',lambda:self.send('pick'),True); self.up.pack(fill='x',padx=p(13),pady=(1,5))
        self.down=button(lift,'⬇   DESCENDER',lambda:self.send('drop'),True); self.down.pack(fill='x',padx=p(13),pady=(0,3))
        self.controls = (('pick',self.up), ('drop',self.down), (CANCEL,self.cancel))
        for kind, btn in self.controls:
            btn.configure(font=(FONT,11,'bold'))
            if kind != CANCEL: btn.configure(pady=6)
            btn.bind('<ButtonPress-1>', lambda event, k=kind: self.explain_disabled(event.widget,k))
        self.fork=label(lift,'Altura reportada: —',10,MUTED,wraplength=p(270),justify='left'); self.fork.pack(anchor='w',padx=p(13))
        self.guard_label=label(lift,'Esperando conexión',10,AMBER,wraplength=p(270),justify='left'); self.guard_label.pack(anchor='w',padx=p(13),pady=(2,2))
        self.action_label=label(lift,'Sin acciones enviadas',10,wraplength=p(270),justify='left'); self.action_label.pack(anchor='w',padx=p(13),pady=(0,7))
        self.resolve=button(lift,'Revisé el resultado físicamente',self.resolve_action); self.resolve.configure(pady=4)
        status=self.card(right,'SEGURIDAD Y DIAGNÓSTICO'); status.grid(row=2,column=0,sticky='nsew')
        self.safety=label(status,'Seguridad: —',10,MUTED,wraplength=p(270),justify='left'); self.safety.pack(anchor='w',padx=p(13),pady=(1,3))
        self.log=tk.Text(status,height=2,width=1,bg=INSET,fg=MUTED,font=(FONT,10),bd=0,highlightthickness=0,wrap='word',state='disabled',padx=9,pady=3); self.log.pack(fill='both',expand=True,padx=10,pady=(1,6))

    def set_mode(self,mode):
        self.map.set_mode(mode)
        for k,b in self.mode_buttons.items(): b.configure(bg=BLUE if k==mode else SECONDARY,activebackground=HOVER if k==mode else '#373e4c')

    def log_event(self,text):
        # No inundar la consola con mensajes repetidos.
        now=self.model.clock()
        if now-self.last_logs.get(text,-1000)<8: return
        self.last_logs[text]=now
        if len(self.last_logs)>150: self.last_logs.clear()
        self.log.configure(state='normal'); self.log.insert('end',datetime.datetime.now().strftime('%H:%M:%S')+'  '+text+'\n')
        if int(self.log.index('end-1c').split('.')[0])>150: self.log.delete('1.0','20.0')
        self.log.see('end'); self.log.configure(state='disabled')

    def connect(self):
        try:
            self.link.start(); self.model.broker_note='Conectando…'; self.log_event('Intentando conexión MQTT')
        except ModuleNotFoundError as e:
            self.model.reset_link('Dependencia MQTT no instalada'); self.log_event('Instala dependencias: python -m pip install -r requirements.txt')
        except Exception as e:
            self.model.reset_link(str(e)); self.log_event('Error MQTT: '+str(e))
        self.refresh()

    def toggle(self):
        if self.link.client is not None:
            self.link.stop(); self.model.reset_link('Sin sesión MQTT'); self.log_event('Desconexión manual')
        else: self.connect()
        self.refresh()

    def drain(self):
        for _ in range(300):
            try: gen,kind,*args=self.link.events.get_nowait()
            except Empty: break
            if gen != self.link.generation: continue
            if kind=='up':
                self.model.reset_link(args[0]); self.model.mqtt=True; self.log_event(args[0])
            elif kind=='down': self.model.reset_link(args[0]); self.log_event(args[0])
            elif kind=='sub':
                self.model.subscribed, self.model.broker_note = args
                if not self.model.subscribed:
                    self.model.lost()
                self.log_event(self.model.broker_note)
            elif kind=='overflow':
                self.link.stop()
                self.model.reset_link('Cola saturada · vuelve a conectar')
                self.log_event(self.model.broker_note)
                break
            elif kind=='data':
                topic, raw, retained, received = args
                try:
                    data = json.loads(raw.decode('utf-8'))
                except (ValueError, RecursionError):
                    data = None
                issue = self.model.accept(topic, data, retained, received)
                if issue: self.log_event(issue + ' · ' + topic)
        self.model.tick()

    def poll(self):
        self.drain()
        self.refresh()
        self.root.after(200,self.poll)

    def value(self,key,text,sub,color=TEXT):
        self.values[key].configure(text=text,fg=TEXT); self.subs[key].configure(text=sub)
        self.dots[key].itemconfigure('dot',fill=color if color!=TEXT else MUTED)

    def refresh(self):
        px=self.px
        m=self.model; s=m.state if m.state_fresh else {}; b=obj(s.get('batteryState'))
        self.connect_btn.configure(text='Desconectar' if self.link.client is not None else 'Conectar MQTT')
        self.value('mqtt','Conectado' if m.mqtt else ('Conectando' if self.link.client is not None else 'Desconectado'),m.broker_note,GREEN if m.mqtt else (AMBER if self.link.client is not None else MUTED))
        robot='Online' if m.robot_online else ('Offline' if m.connection in ('OFFLINE','CONNECTIONBROKEN') else 'Sin confirmar')
        self.value('robot',robot,('Heartbeat: '+str(int(m.clock()-m.connection_at))+' s') if m.robot_online else 'Sin heartbeat ONLINE reciente',GREEN if m.robot_online else (RED if robot=='Offline' else MUTED))
        charge=b.get('batteryCharge'); charging=b.get('charging')
        self.value('battery',f'{charge:.0f} %' if number(charge) and 0<=charge<=100 else '—','Cargando' if charging is True else ('No cargando' if charging is False else 'Sin datos actuales'),(GREEN if charge>=25 else AMBER) if number(charge) and 0<=charge<=100 else MUTED)
        mode=s.get('operatingMode'); mode=mode if isinstance(mode,str) else None; mode_text={'AUTOMATIC':'Automático','MANUAL':'Manual','SEMIAUTOMATIC':'Semiauto','SERVICE':'Servicio','TEACHIN':'Enseñanza'}.get(mode,str(mode) if mode else '—')
        self.value('mode',mode_text,'Estado del robot',GREEN if mode=='AUTOMATIC' else TEXT)
        self.order.configure(text=m.order_status())
        self.order_detail.configure(text='Orden: '+str(s.get('orderId') or '—')+'    Último nodo: '+str(s.get('lastNodeId') or '—'))
        if m.cancel_status:
            self.cancel_info.configure(text=m.cancel_status,fg=GREEN if m.cancel_status=='Orden cancelada.' else AMBER)
            if not self.cancel_info.winfo_manager(): self.cancel_info.pack(anchor='w',padx=px(13),pady=(0,5))
        elif self.cancel_info.winfo_manager():
            self.cancel_info.pack_forget()
        f=obj(s.get('forkState')).get('forkHeight'); self.fork.configure(text='Altura reportada: '+(str(f)+' (valor bruto)' if number(f) else '—'))
        guard = self.block_reason('pick')
        short = 'Modo manual · control bloqueado' if guard == MANUAL_REASON else guard
        self.guard_label.configure(text=short or 'Disponible · confirma zona despejada',fg=AMBER if guard else GREEN)
        for kind,btn in self.controls:
            guard = self.block_reason(kind)
            normal,active,blocked,blocked_text,blocked_border=CONTROL_STYLES[kind]
            btn.configure(state='disabled' if guard else 'normal',
                          bg=blocked if guard else normal, activebackground=active,
                          fg='white',disabledforeground=blocked_text,
                          highlightbackground=blocked_border if guard else normal,
                          highlightcolor=active,cursor='arrow' if guard else 'hand2')
        if self.notice_until > m.clock():
            self.notice_text.configure(text=self.notice_message, wraplength=max(200,int(self.map.winfo_width()*.9)-px(36)))
            self.notice.place(relx=.5, y=px(42), relwidth=.90, anchor='n')
        else:
            self.notice.place_forget()
        self.action_label.configure(text=m.last_action)
        show=bool(m.pending and m.pending['uncertain'])
        # Reutilizar la fila de resultado para que el diagnóstico siga visible.
        if show:
            if not m.cancel_status or m.pending['kind'] != CANCEL:
                self.guard_label.configure(text=m.last_action, fg=AMBER)
            if not self.resolve.winfo_manager(): self.resolve.pack(fill='x',padx=px(13),pady=(0,5))
        else:
            self.resolve.pack_forget()
        if show or (m.cancel_status and m.last_action == 'Sin acciones enviadas'):
            self.action_label.pack_forget()
        elif not self.action_label.winfo_manager():
            self.action_label.pack(anchor='w',padx=px(13),pady=(0,7))
        can_resolve = show and self.link.events.empty() and not m.guard(ignore_pending=True)
        self.resolve.configure(state='normal' if can_resolve else 'disabled')
        safety=obj(s.get('safetyState')); errors=records(s.get('errors'))
        complete = isinstance(s.get('errors'),list) and len(errors)==len(s['errors'])
        self.safety.configure(text='E-stop: '+str(safety.get('eStop','—'))+'  |  Campo: '+('Ocupado' if safety.get('fieldViolation') is True else 'Libre' if safety.get('fieldViolation') is False else '—')+'\nErrores: '+(str(len(errors)) if complete else '—'))
        fingerprint=repr(errors) if s else None
        if fingerprint!=self.last_errors:
            self.last_errors=fingerprint
            for e in errors: self.log_event('Robot: '+error_text(e))
        p=m.pose
        if m.position_live:
            self.coords.configure(text=f"X {p['x']:.3f} m     Y {p['y']:.3f} m     θ {math.degrees(p['theta']):.1f}°")
            self.map.update_pose(p,'')
            note=f"Mapa: {p.get('mapId') or '—'}  ·  {m.position_source}  ·  {int(m.clock()-m.pose_at)} s"
        else:
            self.coords.configure(text='X —     Y —     θ —')
            note='Localización sin inicializar' if p and p.get('positionInitialized') is not True and m.robot_online and m.fresh(m.pose_at,m.cfg.position_timeout) else 'Esperando posición actual válida'
            self.map.update_pose(None,note)
        self.map_info.configure(text=note+'\nCuadrícula de coordenadas · plano de instalaciones pendiente de importar.')

    def block_reason(self, kind):
        if not self.link.events.empty():
            return 'Actualizando telemetría.'
        return self.model.guard(kind)

    def warn_blocked(self, kind, reason):
        if kind == CANCEL and reason not in (MANUAL_REASON, NO_ORDER):
            reason = 'No se puede solicitar la cancelación. ' + reason
        self.notice_message = reason
        self.notice_until = self.model.clock() + 6
        self.log_event('Orden no enviada. ' + reason)
        self.refresh()

    def explain_disabled(self, btn, kind):
        # Un botón deshabilitado admite consultar el motivo, nunca ejecutar su comando.
        if str(btn.cget('state')) == 'disabled':
            self.drain()
            self.warn_blocked(kind, self.block_reason(kind) or 'El estado ha cambiado. Revisa los datos.')
            return 'break'

    def send(self,kind):
        self.drain()
        reason = self.block_reason(kind)
        if reason:
            self.warn_blocked(kind, reason)
            return
        self.notice_until = 0
        self.refresh()
        token = self.model.confirmation(kind)
        robot = f'{self.cfg.manufacturer} / {self.cfg.serial}'
        if kind == CANCEL:
            text = (f'¿Solicitar la cancelación de la orden {self.model.state["orderId"]} de {robot}?\n\n'
                    'Cancela la tarea actual. No es una parada de emergencia ni interrumpe '
                    'necesariamente una acción de plataforma. Confirma la autorización del profesor.')
        else:
            verb = 'elevar' if kind == 'pick' else 'descender'
            text = (f'Vas a {verb} la plataforma de {robot}.\n\n'
                    'Comprueba que la zona esté despejada, la carga sea segura y el profesor autorice la maniobra.\n'
                    '¿Enviar la orden?')
        if not messagebox.askyesno('Confirmar acción real', text, parent=self.root, default='no'):
            return
        self.drain()
        try:
            aid = self.link.publish(self.model, kind, token)
            event = 'Solicitud de cancelación enviada.' if kind == CANCEL else 'Paho aceptó ' + kind
            self.log_event(event + ' Pendiente de resultado · ID ' + aid)
        except Exception as e:
            if self.model.pending and self.model.pending['uncertain']:
                self.log_event(str(e))
            else:
                self.warn_blocked(kind, self.block_reason(kind) or str(e))
                return
        self.refresh()

    def resolve_action(self):
        self.drain()
        pending = self.model.pending
        if not pending or not pending['uncertain'] or self.model.guard(ignore_pending=True): return
        token = self.model.confirmation('review')
        if messagebox.askyesno('Confirmar revisión','¿Has comprobado físicamente que la acción anterior terminó o no llegó a ejecutarse y que es seguro continuar?',default='no',parent=self.root):
            self.drain()
            if (self.model.pending is not pending or not self.model.confirmed(token, 'review')
                    or not self.link.events.empty() or self.model.guard(ignore_pending=True)):
                self.log_event('Revisión cancelada · comprueba el estado actual')
            else:
                self.model.pending = None
                note = 'Incidencia revisada por operador'
                if pending['kind'] == CANCEL:
                    self.model.cancel_status = note
                else:
                    self.model.last_action = note
                self.log_event(note)
            self.refresh()

    def close(self):
        self.link.stop(); self.root.destroy()


def main():
    root=create_root()
    try: cfg=Config.load()
    except Exception as e: messagebox.showerror('Configuración inválida',str(e),parent=root); root.destroy(); return
    App(root,cfg); root.mainloop()


if __name__=='__main__': main()
