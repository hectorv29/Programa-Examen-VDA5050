"""Vista de coordenadas reales, sin plano de instalaciones ni simulación."""
import math
import tkinter as tk

BG = '#14171d'


class MapView(tk.Canvas):
    def __init__(self, parent, dpi_scale=1.0):
        super().__init__(parent, bg=BG, highlightthickness=0, height=160)
        self.dpi_scale = dpi_scale
        self.mode = '2D'
        self.scale = 55.0 * dpi_scale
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

    def px(self, value):
        return round(value*self.dpi_scale)

    def set_mode(self, mode):
        self.mode = mode
        self.redraw()

    def zoom(self, factor):
        self.scale = min(220*self.dpi_scale, max(12*self.dpi_scale, self.scale * factor))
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
        self.create_line(*map(round,self.project(*a)), *map(round,self.project(*b)), **kwargs)

    def polygon(self, pts, **kwargs):
        self.create_polygon(*(round(c) for p in pts for c in self.project(*p)), **kwargs)

    def redraw(self):
        self.delete('all')
        w,h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20: return
        p = self.px
        cx,cy = self.center
        span = int(max(w,h)/self.scale*2)+4
        step = 1 if self.scale >= p(36) else 2 if self.scale >= p(18) else 4
        span += (-span) % step
        x0,y0 = math.floor(cx/step)*step, math.floor(cy/step)*step
        numbers = []
        for i in range(-span,span+1,step):
            x,y = x0+i,y0+i
            self.line((x,cy-span),(x,cy+span),fill='#2d3440' if x else '#5774a6')
            self.line((cx-span,y),(cx+span,y),fill='#2d3440' if y else '#5774a6')
            if self.mode == '2D':
                px,_ = self.project(x,cy); _,py = self.project(cx,y)
                if p(25)<px<w-p(25): numbers.append((round(px),h-p(20),x))
                if p(48)<py<h-p(42): numbers.append((p(24),round(py),y))
        # Separar los números de las líneas que pasan por detrás.
        for x,y,n in numbers:
            item = self.create_text(x,y,text=str(n),fill='#a6b2c6',font=('Segoe UI',9))
            back = self.create_rectangle(*self.bbox(item),fill=BG,outline='')
            self.tag_lower(back,item)
        if self.pose: self.robot()
        else:
            x,y = w//2,h//2
            self.create_rectangle(x-p(164),y-p(39),x+p(164),y+p(39),fill='#20252e',outline='#404b5f')
            self.create_oval(x-p(4),y-p(22),x+p(4),y-p(14),fill='#b1bac9',outline='')
            self.create_text(x,y+p(7),text=self.note,fill='#e0e5ef',width=p(300),font=('Segoe UI',11,'bold'))
        # Leyenda de orientación fija, independiente del centro de la cámara.
        self.create_rectangle(p(10),p(9),p(180),p(35),fill=BG,outline='')
        self.create_text(p(17),p(22),text='CUADRÍCULA · METROS',anchor='w',fill='#b1bac9',font=('Segoe UI',9,'bold'))
        ox,oy=w-p(65),h-p(62)
        if self.mode == '2D': axes=[(32,0,'X','#80a5ff'),(0,-32,'Y','#63c3aa')]
        else: axes=[(29,-19,'X','#80a5ff'),(-29,-19,'Y','#63c3aa'),(0,-35,'Z','#aa9ae5')]
        for dx,dy,label,color in axes:
            self.create_line(ox,oy,ox+p(dx),oy+p(dy),fill=color,width=p(2),arrow='last',
                             arrowshape=(p(7),p(9),p(3)))
            self.create_text(ox+p(dx*1.4),oy+p(dy*1.4),text=label,fill=color,font=('Segoe UI',9,'bold'))
        self.create_text(w-p(13),p(22),text='Seguir robot' if self.follow else 'Vista libre',anchor='e',fill='#b1bac9',font=('Segoe UI',9))

    def robot(self):
        p=self.pose; x,y,t=p['x'],p['y'],p['theta']; co,si=math.cos(t),math.sin(t)
        def world(a,b,z=0): return (x+a*co-b*si,y+a*si+b*co,z)
        def poly(coords, **kw): self.polygon([world(*v) for v in coords], **kw)
        if self.mode == '2D':
            poly([(-.417,-.19),(-.36,-.25),(.35,-.25),(.417,-.19),(.417,.19),(.35,.25),(-.36,.25),(-.417,.19)],fill='#4c6076',outline='#9bbaff',width=self.px(2))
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
                self.polygon(pts,fill=color,outline='#101a29',width=self.px(1))
        self.line(world(.43,0,.03 if self.mode=='3D' else 0),world(.95,0,.03 if self.mode=='3D' else 0),
                  fill='#91b3ff',width=self.px(2),arrow='last',arrowshape=tuple(self.px(n) for n in (7,9,3)))
        px,py=self.project(x,y,1.46 if self.mode=='3D' else 0)
        offset = self.px(12) if self.mode=='3D' else max(self.px(30),self.scale*.5+self.px(12))
        self.create_text(round(px),round(py-offset),text='PUDU T300',fill='#e9edf7',font=('Segoe UI',10,'bold'))
