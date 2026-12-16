import numpy as np

def generate_dataset(conf, seed):
# unter conf ist data_conf gemeint. damit es leichter lesbar ist, heisst es innerhalb der funktion ein "conf"
    rng = np.random.default_rng(seed)

    # poisson spike trains 
    r = rng.uniform(low=0, high=conf.R_MAX, size=conf.N_PRE)

    s = rng.uniform(-conf.S_MAX, conf.S_MAX, conf.N_PRE)
    silent = np.zeros(conf.N_PRE, dtype=np.int32)
    data = np.zeros((conf.N_PRE, conf.SIM_TIME), dtype=bool)

    for t in range(conf.SIM_TIME):
        spk = (rng.random(conf.N_PRE) < r *conf.DT*1e-3) | (silent >= conf.MAX_SILENCE)
        data[:, t] = spk
        silent = np.where(spk, 0, silent + 1)
        # 1. modify firing rate: dr = r + s *  DT       
        # 2. clip in [0,90] Hz:  dr = np.clip(dr, 0, R_MAX)
        r = np.clip(r + s*conf.DT * 1e-3, 0, conf.R_MAX) #conf.DT * 1e-3 - in Sekunden!
        # 1. modify speed of rate change   s = s + ds  
        # 2.clip in [-1800,1800]
        s = np.clip((s +  rng.uniform(-conf.DS_MAX, conf.DS_MAX, size=conf.N_PRE)), -conf.S_MAX, conf.S_MAX)

    #pattern waehlen und einfuegen
    n_bins = conf.SIM_TIME // conf.PATTERN_L
    n_pattern_bins = int(n_bins * conf.PATTERN_FRACTION)
    chosen_bin_with_pattern = 10 #FIX2: siehe Erklaerung in diary.md unter "FIX2"
    pattern = data[: conf.N_PRE_PATTERN, chosen_bin_with_pattern * conf.PATTERN_L:(chosen_bin_with_pattern + 1) * conf.PATTERN_L].copy()

    chosen = {chosen_bin_with_pattern}

    # zufaellige n_pattern_bins aus n_bins durch Pattern ersetzen
    for bin in rng.permutation(n_bins):
        if len(chosen) >= n_pattern_bins:
            break
        bin = int(bin)
        if bin not in chosen and bin - 1 not in chosen and bin + 1 not in chosen:
            chosen.add(bin)
    pattern_bins = np.array(sorted(chosen))

    #jitter hinfuegen
    p_aff, p_t = np.nonzero(pattern)
    for bin in pattern_bins:
        if conf.JITTER_SD > 0:
         jit = np.rint(rng.normal(0, conf.JITTER_SD, p_t.size)).astype(int) 
        else: jit= 0
        block = np.zeros_like(pattern)
        block[p_aff, np.clip(p_t + jit, 0, conf.PATTERN_L - 1)] = True
        data[:conf.N_PRE_PATTERN, bin * conf.PATTERN_L:(bin + 1) * conf.PATTERN_L] = block

    # 10 Hz Rauschen
    chunk_size = 1000 #um nicht das ganze Zufallsarray auf einmal zu erzeugen
    for t in range(0, conf.SIM_TIME, chunk_size):
        chunk = data[:, t: (t+chunk_size)]
        #chunk ist ein view >  in place Aenderung an data 
        chunk |= rng.random(chunk.shape) < (conf.NOISE_RATE * conf.DT * 1e-3) #in Sekunden!


    #Latenz relativ zum Start des patterns 
    pattern_latency = np.full(conf.SIM_TIME, fill_value= -1) #-1 aka ausserhalb des Patterns
    for bin in pattern_bins:
        pattern_latency[bin*conf.PATTERN_L : bin*conf.PATTERN_L + conf.PATTERN_L] = np.arange(conf.PATTERN_L)

    #print(f"mean firing rate: {data.mean() / conf.DT * 1e-3:.1f} Hz (Paper 64 Hz)")
    #print(f"{len(pattern_bins)} von {n_bins} Bins enthalten das Pattern")
    return data, pattern_latency, pattern_bins