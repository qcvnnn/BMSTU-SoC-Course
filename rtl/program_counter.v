module Program_Counter(input clk,reset,enable,input [31:0] next_pc,output reg [31:0] pc);
always @(posedge clk) begin
  if(reset) pc<=0; else if(enable) pc<=next_pc;
end
endmodule
