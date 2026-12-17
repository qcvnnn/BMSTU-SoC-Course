"""Keyboard/display bridge to a live Icarus Verilog process; no game logic here."""
import argparse, queue, subprocess, sys, threading, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def ensure_image(firmware):
    image=ROOT/f'build/{firmware}_bridge.vvp'
    sources=list((ROOT/'rtl').glob('*.v'))+[ROOT/'sim/bridge_tb.v',ROOT/f'firmware/{firmware}.asm',ROOT/'tools/assembler.py']
    if image.exists() and image.stat().st_mtime>=max(p.stat().st_mtime for p in sources):return
    from assembler import assemble,write_hex
    from run_tests import command
    image.parent.mkdir(exist_ok=True)
    write_hex(assemble((ROOT/f'firmware/{firmware}.asm').read_text()),ROOT/f'firmware/{firmware}.hex')
    command(['iverilog','-g2012','-s','bridge_tb',f'-DFW="firmware/{firmware}.hex"','-o',f'build/{firmware}_bridge.vvp','sim/bridge_tb.v']+[p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').glob('*.v')])

def simulator(firmware):
    if sys.platform=='win32':
        wsl_root='/mnt/'+ROOT.drive[0].lower()+ROOT.as_posix()[2:]
        return ['wsl','-d','Ubuntu-22.04','--','bash',wsl_root+'/tools/ivl.sh','vvp',f'build/{firmware}_bridge.vvp']
    if (ROOT/'tools/linux/root').exists():
        return ['bash',str(ROOT/'tools/ivl.sh'),'vvp',f'build/{firmware}_bridge.vvp']
    return ['vvp',f'build/{firmware}_bridge.vvp']

class Bridge:
    def __init__(self, firmware):
        ensure_image(firmware)
        self.proc=subprocess.Popen(simulator(firmware),cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
    def step(self, cycles=1000, buttons=0):
        self.proc.stdin.write(f'{cycles} {buttons}\n');self.proc.stdin.flush()
        while True:
            line=self.proc.stdout.readline()
            if not line:raise RuntimeError('Simulator stopped')
            if line.startswith('STATE '):return list(map(int,line.split()[1:]))
    def close(self):
        try:self.proc.stdin.write('-1 0\n');self.proc.stdin.flush();self.proc.wait(timeout=2)
        except Exception:self.proc.terminate()

def main():
    import tkinter as tk
    p=argparse.ArgumentParser();p.add_argument('--firmware',choices=['runner','rgb'],default='runner');args=p.parse_args()
    bridge=Bridge(args.firmware)
    if args.firmware=='runner':
        from runner_view import run
        run(bridge)
        return
    win=tk.Tk();win.title('H32 SoC — '+args.firmware.upper());win.geometry('1040x450');win.configure(bg='#101b2c')
    tk.Label(win,text='32-битная Harvard SoC',font=('Segoe UI',22,'bold'),bg='#101b2c',fg='white').pack(pady=18)
    tk.Label(win,text='Прошивка выполняется в Verilog-модели CPU',font=('Segoe UI',12),bg='#101b2c',fg='#9db6d2').pack()
    screen=tk.Label(win,text='Запуск симулятора…',font=('Consolas',38,'bold'),bg='#1b2b42',fg='#64e8aa',padx=24,pady=24);screen.pack(pady=18)
    state=tk.Label(win,font=('Segoe UI',13),bg='#101b2c',fg='white');state.pack()
    helptext='Пробел — прыжок     Enter — новая игра' if args.firmware=='runner' else 'R, G, B — увеличить соответствующий канал (0 → 4 → 8 → 12 → 16 → 0)'
    tk.Label(win,text=helptext,font=('Segoe UI',12),bg='#101b2c',fg='#9db6d2').pack(pady=16)
    keys=queue.Queue();updates=queue.Queue(maxsize=2);stop=threading.Event()
    win.bind('<KeyPress>',lambda e:keys.put({'space':1,'r':2,'g':4,'b':8,'Return':16}.get(e.keysym,0)))
    def worker():
        deadline=time.monotonic()
        try:
            while not stop.is_set():
                mask=0
                while not keys.empty():mask|=keys.get_nowait()
                values=bridge.step(1000,mask)
                if updates.full():updates.get_nowait()
                updates.put(values)
                deadline+=.01
                delay=deadline-time.monotonic()
                if delay>0:stop.wait(delay)
                elif delay<-.2:deadline=time.monotonic()
        except Exception as e:updates.put(str(e))
    threading.Thread(target=worker,daemon=True).start()
    def refresh():
        while not updates.empty():
            v=updates.get_nowait()
            if isinstance(v,str):state.configure(text=v);continue
            tm,pc,score,over,r,g,b,halted,fault,retired=v[:10]
            if args.firmware=='runner':
                screen.configure(text=''.join(chr(c) if 32<=c<127 else '?' for c in v[10:26]))
                state.configure(text=f'Счёт: {score}    '+('СТОЛКНОВЕНИЕ — Enter для новой игры' if over else 'Прыгай, когда # приблизится к D'))
            else:
                # Only visualize firmware-produced channel levels; PWM itself is RTL output.
                screen.configure(text=f'R {r:2}/16   G {g:2}/16   B {b:2}/16',fg='white',bg=f'#{min(r,16)*255//16:02x}{min(g,16)*255//16:02x}{min(b,16)*255//16:02x}')
                state.configure(text='CPU формирует три импульсных ШИМ-выхода программно')
        if not stop.is_set():win.after(20,refresh)
    def close():stop.set();bridge.close();win.destroy()
    win.protocol('WM_DELETE_WINDOW',close);refresh();win.mainloop()

if __name__=='__main__':main()
