"""Vista de coordenadas reales, sin plano de instalaciones ni simulación."""
import math
import tkinter as tk

BG = '#14171d'


class MapView(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, bg=BG, highlightthickness=0, height=160)
        self.mode = '2D'
        self.scale = 55.0
        self.center = (0., 0.)
        self.follow = True
        self.pose = None
        self.note = 'Esperando posición real del robot'
        self._drag = None
        self.bind('<Configure>', lambda _: self.redraw())
        self.bind('<MouseWheel>', lambda e: self.zoom(1.15 if e.delta > 0 else 1/1.15))
        self.bind('<Button-4>', lambda _: self.zoom(1.15))
        self.bind('<Button-5>', lambda _: self.zoom(1/1.15))
        self.bind('<ButtonPress-1>', self.drag_start)
        self.bind('<B1-Motion>', self.drag)

    def set_mode(self, mode):
        self.mode = mode
        self.redraw()

    def zoom(self, factor):
        self.scale = min(220., max(12., self.scale * factor))
        self.redraw()

    def recenter(self):
        self.follow = True
        self.center = (self.pose['x'], self.pose['y']) if self.pose else (0.,0.)
        self.redraw()

    def drag_start(self, e): self._drag = (e.x,e.y)

    def drag(self, e):
        if self._drag is None: return
        self.follow = False
        dx, dy = (e.x-self._drag[0])/self.scale, (e.y-self._drag[1])/self.scale
        x,y = self.center
        if self.mode == '2D': self.center = (x-dx,y+dy)
        else: self.center = (x-dx/1.414+dy/.92, y+dx/1.414+dy/.92)
        self._drag = (e.x,e.y)
        self.redraw()

    def update_pose(self, pose, note):
        changed = pose != self.pose or note != self.note
        self.pose, self.note = pose, note
        if self.follow and pose:
            self.center = (pose['x'],pose['y'])
        if changed: self.redraw()

    def project(self, x, y, z=0):
        x,y = x-self.center[0], y-self.center[1]
        w,h = self.winfo_width(), self.winfo_height()
        if self.mode == '2D': return w/2+x*self.scale, h/2-y*self.scale
        return w/2+(x-y)*.7071*self.scale, h/2-(x+y)*.46*self.scale-z*self.scale

    def line(self, a, b, **kwargs):
        self.create_line(*self.project(*a), *self.project(*b), **kwargs)

    def polygon(self, pts, **kwargs):
        self.create_polygon(*(c for p in pts for c in self.project(*p)), **kwargs)

    def redraw(self):
        self.delete('all')
        w,h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20: return
        cx,cy = self.center
        span = int(max(w,h)/self.scale*2)+4
        step = 1 if self.scale >= 28 else 2
        x0,y0 = math.floor(cx/step)*step, math.floor(cy/step)*step
        for i in range(-span,span+1,step):
            x,y = x0+i,y0+i
            self.line((x,cy-span),(x,cy+span),fill='#262b34' if x else '#485d83')
            self.line((cx-span,y),(cx+span,y),fill='#262b34' if y else '#485d83')
            if self.mode == '2D':
                px,_ = self.project(x,cy); _,py = self.project(cx,y)
                if 20<px<w-20: self.create_text(px,h-24,text=str(x),fill='#747e90',font=('Segoe UI',9))
                if 40<py<h-45: self.create_text(24,py,text=str(y),fill='#747e90',font=('Segoe UI',9))
        if self.pose: self.robot()
        else:
            self.create_rectangle(w/2-164,h/2-39,w/2+164,h/2+39,fill='#20252e',outline='#323b4a')
            self.create_oval(w/2-4,h/2-22,w/2+4,h/2-14,fill='#929cab',outline='')
            self.create_text(w/2,h/2+7,text=self.note,fill='#d6dbe5',width=300,font=('Segoe UI',11,'bold'))
        # Leyenda de orientación fija, independiente del centro de la cámara.
        self.create_rectangle(10,9,180,35,fill=BG,outline='')
        self.create_text(17,22,text='CUADRÍCULA · METROS',anchor='w',fill='#a2aab9',font=('Segoe UI',9,'bold'))
        ox,oy=w-65,h-62
        if self.mode == '2D': axes=[(32,0,'X','#80a5ff'),(0,-32,'Y','#63c3aa')]
        else: axes=[(29,-19,'X','#80a5ff'),(-29,-19,'Y','#63c3aa'),(0,-35,'Z','#aa9ae5')]
        for dx,dy,label,color in axes:
            self.create_line(ox,oy,ox+dx,oy+dy,fill=color,width=2,arrow='last')
            self.create_text(ox+dx*1.25,oy+dy*1.25,text=label,fill=color,font=('Segoe UI',9,'bold'))
        self.create_text(w-13,22,text='Seguir robot' if self.follow else 'Vista libre',anchor='e',fill='#929cab',font=('Segoe UI',9))

    def robot(self):
        p=self.pose; x,y,t=p['x'],p['y'],p['theta']; co,si=math.cos(t),math.sin(t)
        def world(a,b,z=0): return (x+a*co-b*si,y+a*si+b*co,z)
        def poly(coords, **kw): self.polygon([world(*v) for v in coords], **kw)
        if self.mode == '2D':
            poly([(-.417,-.19),(-.36,-.25),(.35,-.25),(.417,-.19),(.417,.19),(.35,.25),(-.36,.25),(-.417,.19)],fill='#4c6076',outline='#87a8fa',width=2)
            poly([(-.35,-.19),(.16,-.19),(.16,.19),(-.35,.19)],fill='#7c8a9c',outline='#b7c8d8')
            poly([(.22,-.23),(.39,-.23),(.39,.23),(.22,.23)],fill='#18212e',outline='#5aaeff')
        else:
            # Caras visibles ordenadas por profundidad; modelo esquemático de dimensiones reales.
            faces=[]
            def box(a,b,c,d,z0,z1, colors):
                corners=[(a,c,z0),(b,c,z0),(b,d,z0),(a,d,z0),(a,c,z1),(b,c,z1),(b,d,z1),(a,d,z1)]
                for ids,color in zip(((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)),colors):
                    pts=[world(*corners[i]) for i in ids]
                    depth=sum((u+v)*.6-z*.5 for u,v,z in pts)/4
                    faces.append((depth,pts,color))
            box(-.39,.39,-.25,.25,.04,.24,['#354356','#293747','#344256','#293747','#637487'])
            box(-.36,.13,-.205,.205,.24,.31,['#61758a','#4d6075','#64788e','#52657b','#929eaa'])
            box(.20,.36,-.13,.13,.24,1.21,['#3d4b5c','#29394a','#475667','#2f3c4b','#647487'])
            box(.16,.417,-.235,.235,1.18,1.35,['#243549','#172331','#283b50','#263649','#41586f'])
            box(.412,.419,-.19,.19,1.22,1.31,['#26384d','#102131','#26384d','#26384d','#529be2'])
            for depth,pts,color in sorted(faces,key=lambda v:v[0],reverse=True):
                self.polygon(pts,fill=color,outline='#182434')
        self.line(world(.43,0,.03 if self.mode=='3D' else 0),world(.95,0,.03 if self.mode=='3D' else 0),fill='#80a5ff',width=2,arrow='last')
        px,py=self.project(x,y,1.46 if self.mode=='3D' else 0)
        self.create_text(px,py-(12 if self.mode=='3D' else max(30,self.scale*.35)),text='PUDU T300',fill='#e9edf7',font=('Segoe UI',10,'bold'))
