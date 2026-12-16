// Two-state, non-pipelined controller: FETCH -> EXECUTE -> FETCH.
module Control_Unit(input clk,reset,stop,output reg execute,output reg halted);
always @(posedge clk) begin
  if(reset) begin execute<=0; halted<=0; end
  else if(!halted) begin
    if(execute && stop) halted<=1;
    else execute<=~execute;
  end
end
endmodule
