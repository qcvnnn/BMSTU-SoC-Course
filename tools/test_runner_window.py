"""Windows UI smoke test with the real Verilog bridge, including screenshots."""
import json,time
from types import SimpleNamespace
from PIL import ImageGrab
from gui import Bridge,ROOT
from runner_view import RunnerWindow

app=RunnerWindow(Bridge('runner'));out=ROOT/'build/runner_ui';out.mkdir(exist_ok=True)
app.win.attributes('-disabled',True) # Keep real typing out of the automated scenario.
def wait_for(predicate,timeout=40):
 end=time.monotonic()+timeout
 while time.monotonic()<end:
  app.win.update()
  if app.error:raise RuntimeError(app.error)
  if predicate():return
  time.sleep(.006)
 raise AssertionError(f'UI timeout: paused={app.paused}, running={app.running.is_set()}, state={app.value}')
def screenshot(name):
 app.win.update();x,y=app.win.winfo_rootx(),app.win.winfo_rooty()
 ImageGrab.grab(bbox=(x,y,x+app.win.winfo_width(),y+app.win.winfo_height())).save(out/(name+'.png'))
def space():
 app.key_down(SimpleNamespace(keysym='space'));app.key_up(SimpleNamespace(keysym='space'))
try:
 wait_for(lambda:app.value is not None)
 assert not app.started and app.score.cget('text')=='00000'
 screenshot('start')
 app.jump_button.invoke()
 wait_for(lambda:app.value[27]==3)
 space()
 wait_for(lambda:app.value[26]>0)
 # An actual CPU jump must be acknowledged well before the next 200ms game tick.
 assert app.value[11]==94
 t0=app.value[0]
 wait_for(lambda:app.value[0]>=t0+70 and app.value[26]>0)
 screenshot('jump')
 wait_for(lambda:app.value[2]==1 and not app.over)
 screenshot('score')
 app.pause();wait_for(lambda:True)
 end=time.monotonic()+.08
 while time.monotonic()<end:app.win.update();time.sleep(.006)
 paused_at=app.value[0]
 end=time.monotonic()+.2
 while time.monotonic()<end:app.win.update();time.sleep(.006)
 assert app.value[0]==paused_at
 screenshot('pause');app.pause()
 wait_for(lambda:app.over)
 screenshot('game_over')
 assert app.score.cget('text')=='00001'
 app.restart_button.invoke()
 wait_for(lambda:not app.over and app.value[2]==0)
 screenshot('restart')
 result={'start_gate':True,'keyboard_jump':True,'score':1,'pause_stops_simulation':True,'game_over':True,'restart':True}
 (out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
finally:app.close()
