"""Build firmware, compile real Verilog benches and save measured evidence."""
import json, random, subprocess, sys, time, hashlib
from pathlib import Path
from assembler import assemble, write_hex

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build';BUILD.mkdir(exist_ok=True)
RESULTS=[]

def command(args):
    if sys.platform=='win32':
        wsl_root='/mnt/'+ROOT.drive[0].lower()+ROOT.as_posix()[2:]
        args=['wsl','-d','Ubuntu-22.04','--','bash',wsl_root+'/tools/ivl.sh']+args
    elif (ROOT/'tools/linux/root').exists():
        args=['bash',str(ROOT/'tools/ivl.sh')]+args
    p=subprocess.run(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=150)
    if p.returncode: raise RuntimeError(p.stdout)
    return p.stdout

def run(name,body,firmware='search',limit=1000000,extra=''):
    bench=f'''`timescale 1ns/1ps
module tb;
reg clk=0,reset=1;reg [4:0] buttons=0;reg [3:0] di=0;
wire [31:0] dc,pc,seq,tm,score,over,lr,lg,lb,retired;
wire [2:0] rgb;wire halted,fault;
soc_top #("firmware/{firmware}.hex",100) dut(clk,reset,buttons,di,dc,pc,seq,tm,score,over,lr,lg,lb,rgb,halted,fault,retired);
always #5 clk=~clk;
task tick; begin @(posedge clk); #1; @(negedge clk);end endtask
task restart; begin reset=1;repeat(2) tick;reset=0;end endtask
task until_halt;integer k;begin k=0;while(!halted && k<{limit}) begin tick;k=k+1;end
if(!halted || fault) $fatal(1,"CPU timeout/fault pc=%d",pc);end endtask
integer i,j,k,n;integer cycles;reg [31:0] value;
{extra}
initial begin
{body}
$display("PASS {name}");$finish;
end
initial begin #{limit*200+100000};$fatal(1,"watchdog");end
endmodule
'''
    (BUILD/f'{name}.v').write_text(bench,encoding='ascii')
    rtl=[p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').glob('*.v')]
    log=command(['iverilog','-g2012','-Wall','-s','tb','-o',f'build/{name}.vvp',f'build/{name}.v']+rtl)
    t=time.perf_counter()
    log+=command(['vvp',f'build/{name}.vvp'])
    (BUILD/f'{name}.log').write_text(log)
    assert f'PASS {name}' in log, log
    RESULTS.append(dict(test=name,status='passed',seconds=round(time.perf_counter()-t,3),log=f'build/{name}.log'))
    print(log[-1200:],flush=True)

def main():
    for p in (ROOT/'firmware').glob('*.asm'):write_hex(assemble(p.read_text()),p.with_suffix('.hex'))
    assert (ROOT/'firmware/search.hex').read_text().split()==(ROOT/'firmware/search_manual.hex').read_text().split()
    for bad in ['ADD R8, R0, R1','LI R1, 65536','X R1','a: NOP\na: HALT','JMP nowhere','LOAD R1, R0, 40000','SHL R1, R0, 32']:
        try:assemble(bad)
        except ValueError:pass
        else:raise AssertionError(bad)
    RESULTS.append(dict(test='assembler_reference_and_7_diagnostics',status='passed'))
    # Independent byte arrays with an ordinary Python substring oracle.
    rng=random.Random(24);cases=[]
    for pos in range(18):
        data=[0]*20;pat=[1,2,3];data[pos:pos+3]=pat;cases.append((data,pat,pos))
    cases.extend([([7]*20,[7]*3,0),([0]*20,[1]*3,65535)])
    for _ in range(100):
        data=[rng.randrange(4) for _ in range(20)];pat=[rng.randrange(4) for _ in range(3)]
        found=next((i for i in range(18) if data[i:i+3]==pat),65535);cases.append((data,pat,found))
    body='$dumpfile("build/search.vcd");$dumpvars(0,clk,reset,pc,halted,retired,dut.cpu.ir);\n'
    for ix,(data,pat,expected) in enumerate(cases):
        body+='restart;\n'+''.join(f'dut.mem.ram[{i}]={v};' for i,v in enumerate(data))
        body+=''.join(f'dut.mem.ram[{32+i}]={v};' for i,v in enumerate(pat))
        body+=f'until_halt;if(dut.mem.ram[64]!={expected}) $fatal(1,"search case {ix}");\n'
    body+='$display("SEARCH_CASES 120");'
    run('search_120_cases',body)
    run('search_binary_input','''restart;
$readmemb("firmware/search_data.bin",dut.mem.ram);
until_halt;
if(dut.mem.ram[64]!=7) $fatal(1,"binary input");
$display("SEARCH binary RAM image result=7");''')
    # Every ALU/branch/constant form exercised on RTL, including wraparound/R0.
    asm='''LI R1, 65535
LUI R2, 65535
OR R1, R1, R2
ADDI R2, R1, 1
STORE R2, R0, 80
LI R3, 5
LI R4, 3
ADD R5, R3, R4
STORE R5, R0, 81
SUB R5, R4, R3
STORE R5, R0, 82
AND R5, R3, R4
STORE R5, R0, 83
XOR R5, R3, R4
STORE R5, R0, 84
NOT R5, R1
STORE R5, R0, 85
SHL R5, R4, 31
SHR R5, R5, 31
STORE R5, R0, 86
LI R0, 999
STORE R0, R0, 87
BEQ R2, R0, good
LI R0, 1
HALT
good:
BNE R3, R4, done
STORE R3, R0, 87
done:
NOP
HALT'''
    write_hex(assemble(asm),ROOT/'firmware/isa_test.hex')
    vals={80:0,81:8,82:4294967294,83:1,84:6,85:0,86:1,87:0}
    run('isa_and_reset','restart;until_halt;'+''.join(f'if(dut.mem.ram[{i}]!==32\'d{v}) $fatal(1,"ISA {i}");' for i,v in vals.items())+'reset=1;tick;if(pc!=0 || !reset) $fatal;tick;reset=0;until_halt;',firmware='isa_test')
    write_hex([0xfe000000],ROOT/'firmware/invalid_test.hex')
    run('illegal_opcode','restart;repeat(5) tick;if(!halted || !fault) $fatal(1,"illegal opcode");',firmware='invalid_test')
    # Accelerator exhaustive 16-bit score domain plus full-width saturation.
    run('speed_exhaustive','restart;for(i=0;i<65536;i=i+1) begin acc_score=i;#1;if(acc_result !== (i/4>180 ? 20 : 200-i/4)) $fatal(1,"speed %d",i);end acc_score=32\'hffffffff;#1;if(acc_result!=20) $fatal;',extra='reg [31:0] acc_score;wire [31:0] acc_result;Speed_Accel acc(acc_score,acc_result);')
    # Equal outputs, actual elapsed cycles for complete programs on the same core.
    sw='''LI R1, 400
SHR R2, R1, 2
LI R3, 180
BLTU R3, R2, cap
JMP calc
cap: LI R2, 180
calc: LI R3, 200
SUB R2, R3, R2
STORE R2, R0, 70
HALT'''
    hw='LI R1, 400\nSPEED_ACCEL R2, R1\nSTORE R2, R0, 70\nHALT'
    for name,src in [('speed_sw',sw),('speed_hw',hw)]:
        write_hex(assemble(src),ROOT/f'firmware/{name}.hex')
        run(name,'restart;cycles=0;while(!halted) begin tick;cycles=cycles+1;end if(dut.mem.ram[70]!=100) $fatal;$display("MEASURE cycles=%0d retired=%0d result=%0d",cycles,retired,dut.mem.ram[70]);',firmware=name)
    # Observe each software PWM update over a complete 16-phase period.
    run('rgb_pwm','''restart;
repeat(180) tick;
buttons=14;tick;buttons=0;
repeat(300) tick;
if(lr!=4 || lg!=4 || lb!=4) $fatal(1,"button levels");
// CPU state is only observed; the test does not generate PWM.
n=0;k=0;
while(n<16) begin tick;
if(dut.write_enable && dut.address==32'hf010) begin
if(dut.write_data[2:0]!== (dut.cpu.rf.regs[4]<4 ? 3'b111 : 3'b000)) $fatal(1,"PWM phase");
if(dut.write_data[0]) k=k+1;n=n+1;end end
if(k!=4) $fatal(1,"duty %d",k);
$display("PWM 4/16 each channel");
''',firmware='rgb')
    run('runner_collision_restart','''restart;
while(!over) tick;
if(score!=0) $fatal(1,"unexpected score");
buttons=16;tick;buttons=0;
repeat(300) tick;
if(over || score) $fatal(1,"restart failed");
$display("COLLISION and RESTART verified");''',firmware='runner',limit=400000)
    run('runner_jump_score','''restart;
while(dut.cpu.rf.regs[1]!=2) tick;
buttons=1;tick;buttons=0;
repeat(500) tick;
if(dut.mem.ram[202]!=4 || dut.mem.display[1]!=94) $fatal(1,"jump must render immediately: remaining=%d symbol=%d",dut.mem.ram[202],dut.mem.display[1]);
while(score==0 && !over) tick;
if(over || score!=1) $fatal(1,"jump failed");
$display("JUMP avoided collision, SCORE=1");''',firmware='runner',limit=400000)
    run('mmio_event_priority','''restart;
buttons=5;tick;buttons=0;
repeat(10) tick;
if(dut.mem.events!=5) $fatal(1,"event lost");
force dut.mem.write_enable=1;force dut.mem.address=32'hf001;force dut.mem.write_data=32'd5;
buttons=1;tick;buttons=0;
release dut.mem.write_enable;release dut.mem.address;release dut.mem.write_data;
if(dut.mem.events!=1) $fatal(1,"new event must win");
repeat(3) tick;
if(dut.mem.events!=1) $fatal(1,"event persistence");
''')
    # Compile command-driven simulation used by the GUI; compilation is not gameplay.
    rtl=[p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').glob('*.v')]
    for fw in ['runner','rgb']:
        command(['iverilog','-g2012','-s','bridge_tb',f'-DFW="firmware/{fw}.hex"','-o',f'build/{fw}_bridge.vvp','sim/bridge_tb.v']+rtl)
    (BUILD/'test_results.json').write_text(json.dumps({'generated_at':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'tests':RESULTS,'search_cases':120,'speed_values_checked':65537,'rtl_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'rtl').glob('*.v')}},indent=2))
    print('ALL PASSED',len(RESULTS))

if __name__=='__main__':main()
