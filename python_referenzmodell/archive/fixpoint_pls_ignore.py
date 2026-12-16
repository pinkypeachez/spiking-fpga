# Fixpoint inference only

import math
import numpy as np
from python_referenzmodell.common.configs import DatasetConf, SNNConf
from python_referenzmodell.float_implementation.snn_dynamics import run_simulation, normalization, run_sim_fixp
from python_referenzmodell.common.dataset_generation import generate_dataset

# Constraints:
# 1. Threshold muss mit demselben Skalierungsfaktor wie Gewicht skaliert werden
# 2. und Threshold bestimmt die Bitbreite von Vmem! 
def f_scale_factor (w_w, W_MIN, W_MAX):
    range = 2**w_w-1
    scale_factor = range // (W_MAX-W_MIN) 
    return  scale_factor

def next_bitwidth(number):
    v_w = math.ceil(math.log2(number))
    return v_w 

if __name__ == "__main__":
    data_conf = DatasetConf()
    snn_conf = SNNConf()

    weights = np.load("weights_float_0.npy")
    w_signed = False

    #--------------------------------- Datensatz generieren 
    # TODO seed number aus dem Dateinamen von weights rauslesen
    #Simulationszeit ueberschreiben um laengeren Datensatz mit demselben Pattern (seed)zu generieren
    # sodass Lernen auf "ungesehenen" Daten getestet werden kann
    object.__setattr__(data_conf, "SIM_TIME",80_000) 
    data,pattern_latency, pattern_bins = generate_dataset(data_conf, 0)

    # Bitbreite der Gewichte ist der Starting Point
    W_W = 4

    # Berechne Skalierungsfaktor relativ zu range der Gewichte [0,1]
    scale_factor = f_scale_factor(W_W, snn_conf.W_MIN, snn_conf.W_MAX)

    #Skaliere Threshold mit dem Skalierungsfaktor
    v_th_scaled = snn_conf.THRESHOLD * scale_factor
    object.__setattr__(snn_conf, "THRESHOLD", v_th_scaled)

                       
    #Welche Bitbreite muss Vmem sein damit Threshold da reinpasst?
    V_W = next_bitwidth(v_th_scaled)
    I_W = next_bitwidth(v_th_scaled) # DAS IST IRGENDWIE DUMM!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!


    # Gewichte umscalen
    weights *= scale_factor
    weights = np.ceil(weights)

   # post_times, _ = run_simulation(snn_conf, data_conf, data, weights, learn=False)
   # das macht keinen Sinn wegen skalierten threshold
    post_times, _ = run_sim_fixp(snn_conf, data_conf, data, weights, learn=False)


    """
    v_mem = 0
    i_syn = 0
    # weights = np.full(data_conf.N_PRE, fill_value=snn_conf.W_INIT) WERDEN EINGEFROREN UEBERGEBEN
    decay_mem = np.exp(-data_conf.DT / snn_conf.TAU_MEM)
    decay_syn = np.exp(-data_conf.DT / snn_conf.TAU_SYN)
    K_EPSP = normalization(decay_mem, decay_syn)
    scaled_threshold = math.ceil(v_th_scaled / K_EPSP)

    pre_last_spike = np.full(data_conf.N_PRE,  -np.inf)  
    pre_last_last_spike = np.full(data_conf.N_PRE,  -np.inf)  

    post_last_spike = -np.inf #da M zu 1 Architektur 

    post_times = []

    refractory = False

    for t in range(data_conf.SIM_TIME):
        pre = data[:, t]

        # LIF: exponentielle Synapse + Leck + akkumulation
        i_syn = i_syn * decay_syn + weights[pre].sum()
        v_mem = v_mem * decay_mem + i_syn


        if v_mem > scaled_threshold:
            if refractory == False: 
                v_mem = snn_conf.V_RESET
                i_syn = 0.0          # Paper "Such postsynaptic spike events cause all the EPSPs to be flushed" ?????????? alternativ: Refraktaerzeit erhoehen?
                post_times.append(t)

                refractory = True
        else:
            # Neuron kann in diesem Zeitschritt nicht spiken, refractory fuer den naechsten Schritt zuruecksetzen
            refractory = False
    """
    post_times = np.array(post_times, dtype=int)
    lat_pattern_start = pattern_latency[post_times]
    print(f"\n {len(post_times)} POST Spikes insgesamt: ")

    BLOCK = 5000 #statistik in 5s bins
    starts = pattern_bins * data_conf.PATTERN_L
    for t0 in range(0, data_conf.SIM_TIME, BLOCK):
        idx_mask = (post_times >= t0) & (post_times < t0 + BLOCK)
        in_pat = lat_pattern_start[idx_mask] >= 0 #-1 bedeutet neuron hat "ausserhalb" des Patterns gefeuert
        n_total_pat = np.sum((starts >= t0) & (starts < t0 + BLOCK)) #N patterns in diesem Block (5s)
        n_hit_unique = len(np.unique(post_times[idx_mask][in_pat] // data_conf.PATTERN_L))#neuron hat mindestend 1 mal im pattern gefeuert

        print(f"{t0 * data_conf.DT:5.0f}-{(t0 + BLOCK) * data_conf.DT:3.0f} s: {idx_mask.sum():4d} Spikes, "
            f"Treffer {n_hit_unique}/{n_total_pat} Pattern, Fehlalarme {np.sum(~in_pat)} ")
