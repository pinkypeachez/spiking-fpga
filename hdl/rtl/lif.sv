// Modell von CUBA-LIF mit 2 Zustandsvariablen:
// 1) v_mem: Membranpotential (akkumuliert & zerfaellt exponentiell jeden Zeitschritt)
// 2) Current ( zerfaellt exponentiell & wird mit Input_current von der Synapse summiert)
// exponentieller Zerfall wird mit den Bitshifts statt Multiplikation mit dem Zerfallsfaktor modelliert

module lif_neuron
#(
//Qi.f
    parameter V_W = 16, //inklusive Vorzeichenbit
    parameter V_FRAC = 14,
    
    parameter I_W = 16,//inklusive Vorzeichenbit
    parameter I_FRAC = 14,
    
    parameter int V_TH_RAW = 1 << V_FRAC // Default Threshold = 1        
)
(   
    input logic                                    clk,
    input logic signed [I_W-1 :0]                  input_current, 
    output logic                                   spike
);
    
    // LIF Neuron Konstanten
    localparam signed [V_W-1:0] V_RESET = '0;
    localparam signed [V_W-1:0] V_TH =  V_TH_RAW;   

    // Zerfall:  Membranzeitkonstante (tau_mem)
    localparam int V_DECAY_SHIFT_1 = 4;
    localparam int V_DECAY_SHIFT_2 = 5;

    // Zerfall: Synapsenzeitkonstante (tau_syn)
    localparam int I_DECAY_SHIFT_1 = 1;
    localparam int I_DECAY_SHIFT_2 = 3;
    localparam int I_DECAY_SHIFT_3 = 5;
    
    // overflow Schutz Konstanten (Saettigung)
    localparam logic signed [V_W-1:0] MAX = {1'b0, {(V_W-1){1'b1}}};
    localparam logic signed [V_W-1:0] MIN = {1'b1, {(V_W-1){1'b0}}}; 
    
    // ZUSTANDSVARIABLEN
    logic signed [V_W-1:0] v_mem = '0;  //  Membranpotential
    logic signed [I_W-1:0] i_syn = '0;   //Current [CUBA LIF: exponentieller Zerfall von Current]     
    
    // KOmbinatorik
    logic signed [I_W-1:0] i_decayed, i_next;
    logic signed [V_W-1:0] v_decayed, v_next; // updated Membranpotential
    
    logic [0:0] intern_spike;
    
    // Neuron Dynamics (State Variables Updates)
    always_comb begin
      // 1. State Variable: Current: exp Zerfall
      i_decayed =  i_syn - (i_syn >>> I_DECAY_SHIFT_1) -  (i_syn >>> I_DECAY_SHIFT_2) - (i_syn >>> I_DECAY_SHIFT_3);
      i_next = input_current + i_decayed;
       
       // Saettigung bei Overflow 
     if ((input_current[I_W-1] == i_decayed[I_W-1]) && (input_current[I_W-1] != i_next[I_W-1])) begin 
           if (input_current[I_W-1] == 1'b1 ) i_next = MIN; //overflow negativ
           else  i_next = MAX;   //overflow positiv
     end
       
       // 2. State Variable: Membranpotential: exp Zerfall
       v_decayed = v_mem -  (v_mem >>> V_DECAY_SHIFT_1) -  (v_mem >>> V_DECAY_SHIFT_2);
       
     // Integration: Vmem_decayed + (I(t) + I(t-1)_decayed )
       v_next =  v_decayed + i_next;
 
 // IN MEINEM VORHERIGEN CODE HABE ICH EINE ANNAHME GEMACHT, DASS BITBREITEN VON
// V (MEMBRAN) UND I_SYN (CURRENT) VARIABLEN GLEICH SIND
// TODO: FALL SICH DAS AENDERN SOLL - DIESE LOGIK ANPASSEN!!!!!!!!!!!
    
     // Saettigung bei Overflow 
       if ((v_decayed[V_W-1] == i_next[I_W-1]) && (v_decayed[V_W-1] != v_next[V_W-1])) begin 
           if (i_next[I_W-1] == 1'b1 ) v_next = MIN; //overflow negativ
           else  v_next = MAX;   //overflow positiv
       end
       
       intern_spike = (v_next >= V_TH);
     end
       

    always_ff @(posedge clk) begin
        i_syn <= i_next;
        v_mem <= intern_spike ? V_RESET : v_next;
        spike <= intern_spike;
    end
       

endmodule