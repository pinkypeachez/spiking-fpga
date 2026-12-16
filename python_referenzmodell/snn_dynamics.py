
import numpy as np
import math

def normalization(decay_mem, decay_syn):
    #Paper: "and K is a multiplicative constant chosen so that the maximum value of the kernel is 1"
    #= Verbindung mit Gewicht 1 soll bei 1 Spike aus dem Ruhezustand einen EPSP Peak von 1 erzeugen (aka Normierung)
    #es macht das Gewicht direkt als EPSP Hoehe lesbar
    v_k, i_k, peak = 0.0, 1.0, 0.0
    for _ in range(100):
        v_k = v_k * decay_mem + i_k
        i_k *= decay_syn
        peak = max(peak, v_k)
    K_EPSP = 1.0 / peak
    return K_EPSP


def run_simulation(snn_conf, data_conf, data, weights, learn):
    v_mem = 0.0
    i_syn = 0.0

    decay_mem = np.exp(-data_conf.DT / snn_conf.TAU_MEM)
    decay_syn = np.exp(-data_conf.DT / snn_conf.TAU_SYN)
        
    K_EPSP = normalization(decay_mem, decay_syn)
    scaled_threshold = snn_conf.THRESHOLD / K_EPSP

    pre_last_spike = np.full(data_conf.N_PRE,  -np.inf)  
    post_last_spike = -np.inf #da M zu 1 Architektur 

    post_times = []

    refractory = False

    for t in range(data_conf.SIM_TIME):
        pre = data[:, t]

        # LIF: exponentielle Synapse + Leck + akkumulation
        i_syn = i_syn * decay_syn + weights[pre].sum()
        v_mem = v_mem * decay_mem + i_syn

        if learn:
        # -- LTD: hat pre NACH post gefeuert?
            ltd = pre & (pre_last_spike < post_last_spike) #Maske fuer LTD-Kandidaten

            # Hat PRE Neuron in diesem Zeitschritt t gefeuert? Schreibe t in pre_last_spike
            pre_last_spike[pre] = t
            delta = t - post_last_spike
            weights[ltd] -= snn_conf.A_MINUS * np.exp(-delta*data_conf.DT/snn_conf.TAU_MINUS) #gewichte schwaechen
        else: pre_last_spike[pre] = t


        if v_mem > scaled_threshold:
         if refractory == False: 
            v_mem = snn_conf.V_RESET
            i_syn = 0.0          # Paper "Such postsynaptic spike events cause all the EPSPs to be flushed" ?????????? alternativ: Refraktaerzeit erhoehen?
            post_times.append(t)

            if learn:
                # --LTP: Welche PREs haben NACH dem letzten feuern des POSTs gefeuert?
                # in anderen Worten, welche "neue" PREs waren noch nicht in LTP beteiligt? 
                ltp_idx = (post_last_spike - pre_last_spike) < 0 #aka LTP Maske
                post_last_spike = t

                # aufteilen: PRE war vor POST (delta_t > 0) / IM SELBEN Schritt (delta_t = 0) -- sonst hat SNN nichts gelernt
                past = ltp_idx & (pre_last_spike < t)
                same = ltp_idx & (pre_last_spike == t)

                weights[past] += snn_conf.A_PLUS * np.exp(-(t - pre_last_spike[past]) *data_conf.DT/ snn_conf.TAU_PLUS)
                weights[same] += snn_conf.DW_ZERO
      
            refractory = True
        else:
            # Neuron kann in diesem Zeitschritt nicht spiken, refractory fuer den naechsten Schritt zuruecksetzen
            refractory = False
        if learn:
            np.clip(weights, snn_conf.W_MIN, snn_conf.W_MAX, out=weights)

    return post_times, weights
