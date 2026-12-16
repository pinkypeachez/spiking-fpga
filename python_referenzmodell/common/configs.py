# Diese Parameter wurden 1 zu 1 aus dem Paper von Masquelier et al
# "STDP finds the start of repeating patterns in continuous spike trains" 2008 uebernommen
#
# 2000 zu 1 Architektur mit den Parametern aus dem Paper wird als Referenz und Ground Truth 
# fuer die SNN Implementierung auf FPGA benutzt

from dataclasses import dataclass

@dataclass(frozen=True)
class DatasetConf:
    #----------------------------------Simulationsparameter
    DT: int = 1 #1ms timestep
    SIM_TIME: int=50_000 #50s (450s im paper) 
    PATTERN_L: int=50 #ms
 
    #Datensatz Statistik
    R_MAX: float = 90.0    #"firing rate in [0,90] Hz interval"
    DS_MAX: float = 360.0  #Hz/s speed of rate change [0, 360]
    S_MAX: float = 1800.0  # Hz/s clip interval: [-1800, 1800]
    MAX_SILENCE: int = 50          #nach 50ms Stille wird ein Spike erzwungen
    PATTERN_FRACTION: float = 0.25   # 1/4 der Bins sollen durch Pattern ersetzt werden
    JITTER_SD: float = 1.0  #in ms, Standardabweichung, 0 kein Jitter 
    NOISE_RATE: float = 10.0  #Hz Zusatzrauschen auf allen PRE Neuronen
 
    # Layer Architektur
    N_PRE: int = 2000
    N_POST: int = 1
    N_PRE_PATTERN: int= 1000 #die Haelfte der PRE Neuronen ist am Pattern beteiligt

@dataclass(frozen=True)
class SNNConf:
    #----------------------------------- SNN Parameter
    THRESHOLD: float = 500.0 #wie im Paper
    W_INIT: float = 0.475
    TAU_MEM: int = 10 #ms 
    V_RESET: float = 0.0
    TAU_SYN: float = 2.5 #ms

    #Lernen: STDP Parameter
    A_PLUS: float = 0.03125 #learning ratio
    A_MINUS_RATIO: float = 0.85 #depression ratio
    TAU_PLUS: float = 16.8 #16.8ms
    TAU_MINUS: float = 33.7 #33.7ms
 
    W_MIN: float = 0.0
    W_MAX: float = 1.0

    @property
    def A_MINUS(self):
        return self.A_MINUS_RATIO * self.A_PLUS #als property da feld nicht auf das andere Feld zugreifen kann
    
    @property
    def DW_ZERO(self):
        return 0.5 * (self.A_PLUS + (-self.A_MINUS)) #wenn PRE und  POST im selben Zeitschritt spiken


#TODO NEXT: config fuer fixpoint