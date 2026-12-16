// noch voll parallel aber parametrisiert

module synapse
#(
  parameter N_PRE = 4, N_POST = 1,
  parameter W_W = 8, W_FRAC = 7,
  parameter I_W = 16, parameter I_FRAC = 14 
  // QFormat ist bei mir immer in TI Stil (*_W beinhaltet das Vorzeichenbit)
)
(
   input logic unsigned [N_PRE-1:0]          bitvector,
   output logic signed [I_W-1 :0]            output_current [N_POST]
    );
    
    localparam int FORMAT_SHIFT = I_FRAC - W_FRAC; // Q1.7 -> Q2.14

    //accumulator kann von anfang an den groesst moeglichen Wert darstellen (BW steht fuer BitWidth)
    localparam int BW_NO_OVERFLOW =  $clog2((2**(W_W - 1)) * N_PRE) + 1; //+1 da signed
    
    // overflow Schutz Konstanten (Saettigung)
    localparam logic signed [I_W-1:0] I_MAX = {1'b0, {(I_W-1){1'b1}}};
    localparam logic signed [I_W-1:0] I_MIN = {1'b1, {(I_W-1){1'b0}}}; 

    logic signed [W_W-1:0] masked_weight;
    logic signed [BW_NO_OVERFLOW-1:0] sum;
    
    // Weight matrix
    // TODO: fuer Inferenz-Teil die Gewichte ueber $readmemh laden!!! 
    logic signed [W_W-1:0] weight_matrix [N_PRE*N_POST];
    
    initial begin
    for (int i = 0; i < N_PRE*N_POST; i++)
      weight_matrix[i] = 8'sb0_1111111;  // voruebergend fuers Testen
    end 

    always_comb begin
     masked_weight = '0;
     sum = '0;

     for (int post = 0; post < N_POST; post++) begin
       sum = '0;
       for (int pre = 0; pre < N_PRE; pre++) begin
         masked_weight = weight_matrix[N_POST*pre + post] & {W_W{bitvector[pre]}};
         sum = sum + masked_weight;
       end

       if ((I_MAX >>> FORMAT_SHIFT) < sum) begin
           output_current[post] = I_MAX; end
       else if ((I_MIN >>> FORMAT_SHIFT) > sum) begin
           output_current[post] = I_MIN; end
       else begin
        output_current[post] = sum <<< FORMAT_SHIFT; end
      end 

     end
   
endmodule

