"""Exercise the same live simulator protocol used by the keyboard GUI."""
import json,time
from pathlib import Path
from gui import Bridge,ROOT
results={}
for firmware in ['runner','rgb']:
    bridge=Bridge(firmware);t=time.monotonic()
    try:
        value=bridge.step(2000,0)
        assert value[8]==0 and len(value)==26
        if firmware=='rgb':
            value=bridge.step(2000,14)
            assert value[4:7]==[4,4,4],value
            results['rgb']={'levels':value[4:7],'fault':value[8]}
        else:
            # Feedback control is a test driver, not part of gameplay/firmware.
            jumped=False
            for n in range(400):
                frame=value[10:26]
                mask=1 if not jumped and frame[3]==35 else 0
                if mask:jumped=True
                value=bridge.step(1000,mask)
                if value[2]:break
            assert jumped and value[2]==1 and value[3]==0,value
            results['runner']={'score_after_live_input':value[2],'game_over':value[3],'fault':value[8],'roundtrips':n+1}
    finally:bridge.close()
    results[firmware]['seconds']=round(time.monotonic()-t,3)
(ROOT/'build/bridge_results.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
