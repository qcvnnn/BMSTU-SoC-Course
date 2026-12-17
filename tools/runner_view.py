"""Graphical view of CPU-produced state. No collision, scoring or jump rules here."""
import math
import queue
import threading
import time

BG='#0c1726';SKY='#14273d';INK='#edf5fc';MUTED='#9aafc4';GREEN='#61dfad';ORANGE='#ffa874'

class RunnerWindow:
    def __init__(self, bridge):
        import sys
        if sys.platform=='win32':
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
            except (AttributeError,OSError):pass
        import tkinter as tk
        self.tk=tk;self.bridge=bridge;self.stop=threading.Event();self.running=threading.Event()
        self.simulation_lock=threading.Lock()
        self.keys=queue.Queue();self.updates=queue.Queue(maxsize=3)
        self.started=False;self.paused=False;self.over=False;self.held=set();self.value=None
        self.best=0;self.received_at=time.monotonic();self.error='';self.freeze_ms=0
        self.win=tk.Tk();self.win.title('Runner — H32');self.win.geometry('1120x760');self.win.minsize(1000,680);self.win.configure(bg=BG)
        head=tk.Frame(self.win,bg=BG);head.pack(fill='x',padx=34,pady=(24,12))
        left=tk.Frame(head,bg=BG);left.pack(side='left')
        tk.Label(left,text='RUNNER',font=('Segoe UI',28,'bold'),bg=BG,fg=INK).pack(anchor='w')
        tk.Label(left,text='Перепрыгивай кактусы и набирай очки',font=('Segoe UI',12),bg=BG,fg=MUTED).pack(anchor='w',pady=(3,0))
        right=tk.Frame(head,bg=BG);right.pack(side='right')
        tk.Label(right,text='СЧЁТ',font=('Segoe UI',10,'bold'),bg=BG,fg=MUTED).pack(anchor='e')
        self.score=tk.Label(right,text='00000',font=('Consolas',36,'bold'),bg=BG,fg=GREEN);self.score.pack(anchor='e')
        self.stats=tk.Label(right,text='Рекорд 0   •   Темп 1.00×',font=('Segoe UI',11),bg=BG,fg=MUTED);self.stats.pack(anchor='e')
        bottom=tk.Frame(self.win,bg=BG);bottom.pack(side='bottom',fill='x')
        self.canvas=tk.Canvas(self.win,bg=SKY,height=300,highlightthickness=0,takefocus=True)
        self.canvas.pack(fill='both',expand=True,padx=28)
        self.status=tk.Label(bottom,text='Загружаем процессор…',font=('Segoe UI',13,'bold'),bg=BG,fg=INK);self.status.pack(pady=(13,9))
        controls=tk.Frame(bottom,bg=BG);controls.pack()
        def button(label,command,primary=False):
            b=tk.Button(controls,text=label,command=command,font=('Segoe UI',12,'bold'),bg=GREEN if primary else '#24364d',fg=BG if primary else INK,activebackground='#8eeaca' if primary else '#354b66',activeforeground=BG if primary else INK,relief='flat',bd=0,padx=22,pady=11,cursor='hand2',takefocus=False)
            b.pack(side='left',padx=6);return b
        self.jump_button=button('Начать игру',self.primary,True)
        self.restart_button=button('Заново · Enter',self.restart)
        self.pause_button=button('Пауза · Esc',self.pause)
        tk.Label(bottom,text='ПРОБЕЛ — прыжок     ENTER — новая игра     ESC — пауза',font=('Segoe UI',11),bg=BG,fg=MUTED).pack(pady=(12,5))
        self.raw_visible=tk.BooleanVar(value=False)
        tk.Checkbutton(bottom,text='Показать настоящий дисплей процессора 1 × 16',variable=self.raw_visible,bg=BG,fg=MUTED,selectcolor=BG,activebackground=BG,activeforeground=INK,command=self.toggle_raw,font=('Segoe UI',10),takefocus=False).pack(pady=(2,2))
        self.raw=tk.Label(bottom,text='',font=('Consolas',14),bg='#1d3046',fg=GREEN,padx=12,pady=5)
        self.footer=tk.Label(bottom,text='Графика показывает состояние работающей Verilog-модели H32',font=('Segoe UI',9),bg=BG,fg='#6f879f');self.footer.pack(pady=(4,12))
        self.win.bind('<KeyPress>',self.key_down);self.win.bind('<KeyRelease>',self.key_up)
        self.win.bind('<FocusOut>',lambda event:self.win.after_idle(self.release_unfocused_keys))
        self.canvas.bind('<Button-1>',lambda e:self.canvas.focus_set())
        self.win.protocol('WM_DELETE_WINDOW',self.close)
        threading.Thread(target=self.worker,daemon=True).start()
        self.refresh()

    def toggle_raw(self):
        if self.raw_visible.get():self.raw.pack(before=self.footer,pady=4)
        else:self.raw.pack_forget()

    def primary(self):
        if self.over:self.restart();return
        if not self.started:
            self.started=True;self.paused=False;self.running.set();self.jump_button.configure(text='Прыжок · Пробел')
        elif self.paused:self.pause()
        else:self.keys.put(1)
        self.canvas.focus_set()

    def restart(self):
        self.keys.put(16);self.started=True;self.paused=False;self.over=False;self.running.set()
        self.jump_button.configure(text='Прыжок · Пробел');self.pause_button.configure(text='Пауза · Esc');self.canvas.focus_set()

    def release_unfocused_keys(self):
        focused=self.win.focus_displayof()
        if focused is None or focused.winfo_toplevel()!=self.win:self.held.clear()

    def pause(self):
        if not self.started or self.over or self.value is None:return
        if not self.paused:
            self.running.clear()
            # Finish the single in-flight simulator request, then freeze its latest state.
            with self.simulation_lock:pass
            self.consume_updates()
            self.paused=True
        else:
            self.paused=False;self.received_at=time.monotonic();self.running.set()
        self.pause_button.configure(text='Продолжить · Esc' if self.paused else 'Пауза · Esc')
        self.canvas.focus_set()

    @staticmethod
    def key_action(event):
        key=event.keysym.lower()
        if key=='space':return 'jump'
        if key=='return':return 'restart'
        if key=='escape':return 'pause'
        return None

    def key_down(self,event):
        key=self.key_action(event)
        if key is None:return
        if key in self.held:return 'break'
        self.held.add(key)
        if key=='jump':self.primary();return 'break'
        if key=='restart':self.restart();return 'break'
        if key=='pause':self.pause();return 'break'

    def key_up(self,event):self.held.discard(self.key_action(event))

    def worker(self):
        try:
            initial=self.bridge.step(2000)
            if len(initial)<30:raise RuntimeError('Устаревший образ симулятора. Пересоберите проект: python tests/test_soc.py')
            self.updates.put(initial)
            deadline=time.monotonic()
            while not self.stop.is_set():
                if not self.running.wait(.02):deadline=time.monotonic();continue
                with self.simulation_lock:
                    if not self.running.is_set() or self.stop.is_set():continue
                    mask=0
                    while not self.keys.empty():mask|=self.keys.get_nowait()
                    values=self.bridge.step(1000,mask)
                    if self.updates.full():self.updates.get_nowait()
                    self.updates.put(values)
                deadline+=.01
                delay=deadline-time.monotonic()
                if delay>0:self.stop.wait(delay)
                elif delay<-.2:deadline=time.monotonic()
        except Exception as e:
            if not self.stop.is_set():self.updates.put(str(e))
        finally:self.bridge.close()

    def consume_updates(self):
        while not self.updates.empty():
            value=self.updates.get_nowait()
            if isinstance(value,str):self.error=value;self.running.clear();continue
            self.value=value;self.received_at=time.monotonic()
            if bool(value[3]) and not self.over:self.freeze_ms=value[0]
            self.over=bool(value[3]);self.best=max(self.best,value[2])

    def refresh(self):
        self.consume_updates()
        self.draw()
        if not self.stop.is_set():self.win.after(16,self.refresh)

    def draw(self):
        c=self.canvas;c.delete('all');w=max(900,c.winfo_width());h=max(280,c.winfo_height());ground=h-64
        v=self.value
        self.pause_button.configure(state='normal' if v and self.started and not self.over else 'disabled')
        tm=v[0] if v else 0
        if self.started and not self.paused and not self.over and not self.error:
            tm+=min(25,(time.monotonic()-self.received_at)*1000)
        if self.over:tm=self.freeze_ms
        score=v[2] if v else 0
        remaining=v[26] if v and len(v)>=30 else (2 if v and v[11]==94 else 0)
        obstacle=v[27] if v and len(v)>=30 else 15
        delay=max(20,v[28]) if v and len(v)>=30 and v[28] else 200
        step_ms=v[29] if v and len(v)>=30 else tm
        fraction=min(1,max(0,((tm-step_ms)%4294967296)/delay)) if self.started else 0
        jump_progress=(4-remaining+fraction)/4 if remaining else 0
        lift=math.sin(min(1,jump_progress)*math.pi)*118 if remaining and not self.over else 0
        self.score.configure(text=f'{score:05d}')
        self.stats.configure(text=f'Рекорд {self.best}   •   Темп {200/delay:.2f}×')
        if v:
            self.raw.configure(text='│'+'│'.join(chr(x) if 32<=x<127 else '?' for x in v[10:26])+'│')
        # Landscape and gait are decorative; all gameplay comes from v.
        for i,col in enumerate(['#14273d','#152a40','#172d43','#193047','#1b334a']):c.create_rectangle(0,i*ground/5,w,(i+1)*ground/5,fill=col,outline='')
        for k in range(3):
            x=(w*(.35+.3*k)-tm*.008)%(w+180)-70;y=45+25*(k%2)
            for dx,dy,r in [(0,8,19),(23,0,26),(53,12,18)]:c.create_oval(x+dx-r,y+dy-r/2,x+dx+r,y+dy+r/2,fill='#30485e',outline='')
        c.create_line(0,ground,w,ground,fill='#647e8c',width=3)
        for k in range(30):
            x=(k*53-tm*.12)%w;c.create_line(x,ground+17+(k%3)*10,x+12+(k%4)*4,ground+17+(k%3)*10,fill='#304b60',width=2)
        cell=(w-60)/16;hero=30+1.5*cell
        self.dinosaur(hero,ground-lift,tm,remaining>0,self.over)
        x=30+(obstacle+.5-(fraction if not self.over else 0))*cell
        self.cactus(x,ground)
        if self.error:
            self.overlay('Не удалось запустить симулятор',self.error)
            self.status.configure(text='Закрой окно и запусти tests/test_soc.py перед игрой',fg=ORANGE)
        elif not v:self.overlay('Загружаем игру…','Подключаем процессор и прошивку')
        elif not self.started:
            self.overlay('Готова к прыжку?','Нажми «Начать игру» или ПРОБЕЛ')
            self.status.configure(text='Кактус приближается справа. Перепрыгни его — получишь очко.',fg=INK)
        elif self.over:
            self.overlay('Игра окончена',f'Счёт: {score}. ENTER — попробовать ещё раз')
            self.status.configure(text='Столкновение с кактусом',fg=ORANGE);self.jump_button.configure(text='Новая игра · Enter')
        elif self.paused:
            self.overlay('Пауза','Нажми Esc, чтобы продолжить');self.status.configure(text='Игра приостановлена',fg=MUTED)
        else:
            self.jump_button.configure(text='Прыжок · Пробел')
            self.status.configure(text='Прыжок!' if remaining else 'Прыгай сейчас!' if 2<=obstacle<=4 else 'Беги! Следи за кактусом справа.',fg=GREEN if remaining else INK)

    def dinosaur(self,x,feet,tm,jumping,dead):
        c=self.canvas;col=ORANGE if dead else GREEN
        # A right-facing pixel dinosaur, with legs animated only for presentation.
        def rect(a,b,d,e,color=col):c.create_rectangle(x+a,feet+b,x+d,feet+e,fill=color,outline='')
        rect(-24,-51,12,-16);rect(-9,-70,27,-29);rect(12,-70,36,-49);rect(26,-56,42,-47)
        c.create_polygon(x-24,feet-37,x-48,feet-57,x-42,feet-27,x-20,feet-17,fill=col,outline='')
        rect(10,-35,26,-29);rect(20,-30,26,-21)
        if dead:
            c.create_line(x+19,feet-63,x+25,feet-57,fill=BG,width=3);c.create_line(x+25,feet-63,x+19,feet-57,fill=BG,width=3)
        else:rect(20,-64,25,-59,BG)
        if jumping:rect(-18,-16,-6,-5);rect(-6,-9,4,-3);rect(5,-16,15,-9);rect(12,-12,24,-6)
        elif int(tm/90)%2 and self.started and not self.paused and not dead:
            rect(-18,-16,-9,0);rect(-18,-4,-1,0);rect(3,-16,12,-8);rect(9,-12,23,-7)
        else:rect(-18,-16,-9,-7);rect(-24,-10,-9,-5);rect(3,-16,12,0);rect(3,-4,23,0)
        if jumping:c.create_oval(x-26,feet+max(8,(self.canvas.winfo_height()-64-feet))-4,x+25,feet+max(8,(self.canvas.winfo_height()-64-feet))+4,fill='#253e50',outline='')

    def cactus(self,x,ground):
        c=self.canvas
        for a,b,d,e in [(-8,-57,8,0),(-26,-43,-15,-19),(-24,-26,-4,-16),(17,-51,28,-27),(5,-33,26,-23)]:
            c.create_rectangle(x+a,ground+b,x+d,ground+e,fill=ORANGE,outline='')
        c.create_rectangle(x-4,ground-52,x-1,ground-3,fill='#ffd1a7',outline='')

    def overlay(self,title,subtitle):
        w=self.canvas.winfo_width();y=58
        self.canvas.create_rectangle(w/2-360,y-12,w/2+360,y+98,fill=BG,outline='#35516c',width=1)
        self.canvas.create_text(w/2,y+20,text=title,font=('Segoe UI',23,'bold'),fill=INK)
        self.canvas.create_text(w/2,y+64,text=subtitle,font=('Segoe UI',12),fill=MUTED,width=680)

    def close(self):
        self.stop.set();self.running.set();self.win.destroy()

def run(bridge):
    app=RunnerWindow(bridge);app.win.mainloop()
