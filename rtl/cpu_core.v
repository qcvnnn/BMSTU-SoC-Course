module CPU_Core(input clk,reset,input [31:0] instruction,read_data,
  output [31:0] pc,address,write_data,output write_enable,halted,
  output reg fault,output reg [31:0] retired);
reg [31:0] ir;
wire execute;
wire [7:0] op=ir[31:24];
wire [3:0] rd=ir[23:20],rs=ir[19:16],rt=ir[15:12];
wire [31:0] signed_imm={{16{ir[15]}},ir[15:0]};
wire pair_read=(op==12 || op==14 || op==15 || op==16);
wire [31:0] a,b,alu_result,delay_ms;
reg [31:0] result,next_pc;
reg valid,reg_write;
wire active=execute && !halted;
Control_Unit cu(clk,reset,!valid || op==255,execute,halted);
Program_Counter counter(clk,reset,active && valid && op!=255,next_pc,pc);
Register_File rf(clk,reset,active && valid && reg_write,rd,
  pair_read ? rd : rs, pair_read ? rs : rt,result,a,b);
ALU alu(op,a,b,ir[4:0],alu_result);
Speed_Accel accelerator(a,delay_ms);
assign address=(op==12 ? b : a)+signed_imm;
assign write_data=a;
assign write_enable=active && valid && op==12;
always @* begin
  valid=1; reg_write=0; result=0; next_pc=pc+1;
  case(op)
    0: ;
    1: begin reg_write=1;result={16'd0,ir[15:0]};end
    2: begin reg_write=1;result={ir[15:0],16'd0};end
    3,4,5,6,7,8,9,10: begin reg_write=1;result=alu_result;end
    11: begin reg_write=1;result=read_data;end
    12: ;
    13: next_pc={16'd0,ir[15:0]};
    14: if(a==b) next_pc={16'd0,ir[15:0]};
    15: if(a!=b) next_pc={16'd0,ir[15:0]};
    16: if(a<b) next_pc={16'd0,ir[15:0]};
    17: begin reg_write=1;result=a+signed_imm;end
    18: begin reg_write=1;result=delay_ms;end
    255: ;
    default: valid=0;
  endcase
  // Reject invalid register encodings instead of silently aliasing them.
  if(reg_write && rd>7) valid=0;
  if((op>=3 && op<=12 || op>=14 && op<=18) && rs>7) valid=0;
  if((op>=3 && op<=7) && rt>7) valid=0;
  if(pair_read && rd>7) valid=0;
end
always @(posedge clk) begin
  if(reset) begin ir<=0;fault<=0;retired<=0;end
  else if(!halted) begin
    if(!execute) ir<=instruction;
    else begin retired<=retired+1; if(!valid) fault<=1;end
  end
end
endmodule
