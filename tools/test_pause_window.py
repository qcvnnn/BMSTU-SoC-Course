"""Pause regression: actual simulator state AND animation must remain stationary."""
import json,time
from types import SimpleNamespace
from gui import ROOT,Bridge
from runner_view import RunnerWindow

app=RunnerWindow(Bridge('runner'));app.win.attributes('-disabled',True)
def pump(seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  app.win.update();time.sleep(.005)
def wait(test,timeout=12):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  pump(.01)
  if app.error:raise RuntimeError(app.error)
  if test():return
 raise AssertionError('timeout')
def press(name,keycode=0):
 event=SimpleNamespace(keysym=name,keycode=keycode)
 app.key_down(event);app.key_up(event)
def frame():
 c=app.canvas
 return [(c.type(i),c.coords(i),c.itemcget(i,'fill'),c.itemcget(i,'text') if c.type(i)=='text' else '') for i in c.find_all()]
def check_pause():
 assert app.paused and not app.running.is_set()
 pump(.08);state=app.value[:];picture=frame()
 pump(.35)
 assert app.value==state,('CPU moved on pause',state,app.value)
 assert frame()==picture,'Animation moved on pause'
 return state[0]
try:
 wait(lambda:app.value is not None)
 assert str(app.pause_button.cget('state'))=='disabled'
 app.primary();wait(lambda:app.value[0]>=80)
 paths=[]
 for name,code in [('button',0),('Escape',27)]:
  if name=='button':app.pause_button.invoke()
  else:press(name,code)
  paused_at=check_pause()
  if name=='button':app.pause_button.invoke()
  else:press(name,code)
  assert not app.paused
  wait(lambda:app.value[0]>paused_at)
  paths.append(name)
 # Holding the key must not toggle twice.
 e=SimpleNamespace(keysym='Escape',keycode=27)
 app.key_down(e);app.key_down(e);check_pause();app.key_up(e)
 press('Escape',27);assert not app.paused
 result={'pause_paths':paths,'simulator_frozen':True,'animation_frozen':True,'resumes':True,'key_repeat_suppressed':True}
 (ROOT/'build/runner_ui/pause_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(result,ensure_ascii=False))
finally:app.close()
