## Woche 1
*[29. Oktober - 5. November]*

**29. Oktober [1. Meeting mit Johannes]:**
ich habe konzeptionell ein Leaky Integrate and Fire Modul (mit **Delta** Synapse) vorgestellt. Grob: 
```
V_mem(t) = V_mem (t-1) * Zerfallskonstante + I_ext(t)*
V_mem(t) > V_threshold?
  - JA: V_mem(t)  = 0, Spike = 1
  - NEIN: Spike = 0

*I_ext wird in einem anderen Modul berechnet, erstmal irrelevant, wo die Daten herkommen.
```
Wir haben vereinbart, dass ich bis naechsten Meeting (13. November, in 2 Wochen):
1. Leaky Integrate and Fire Modullogik schreibe
2. Den mit Testbenches verifiziere (I_ext wird ueber Testbenches gesetzt)

Noch meinte Johannes, dass es spaeter wichtig wird, die Daten von ARM SoC an FPGA zu schicken und hat vorgeschlagen, dass ich jetzt schon versuche das "einzurichten". Deswegen sollte ich noch:
3. Versuchen die Daten auf FPGA von ARM zu laden


### First steps: Einrichten 
Ich habe eine sehr hilfreiche Anleitung zu PYNQ Z2 gefunden!
https://pynq.tue.nl/general/getting-started/

### Verbindung aufbauen
#### manuell IP vergeben
```
IPv4: 192.168.2.24 (*IP des Pynq: 192.168.2.99)
Subnetzmaske: 255.255.255.0
Gateway: 192.168.2.0
DNS:
```
#### ssh
```
Login: xilinx@pynq
Pwd: xilinx
```

#### scp cheatsheet:
```
scp C:\Users\Dascha\Desktop\fpga-pa\pynq\datei.c xilinx@pynq:dascha/datei.c
```

#### PYNQ richtig ausschalten: 
```
1. sudo halt [Linux runterfahren]
2. Schalter OFF
3. Kabel rausziehen
```

#### env (Windows)
Im python_referenzmodell Ordner:
```
python 3.12 -m venv .snn-fpga
.snn-fpga\Scripts\Activate.ps1
pip install -r requirements.txt
```

#### Wichtige Links auf Doku:
- AXI: https://docs.amd.com/r/en-US/pg144-axi-gpio/Introduction
https://docs.amd.com/v/u/en-US/ug1037-vivado-axi-reference-guide
- PYNQ-Z2 Reference Manual: https://www.mouser.com/datasheet/2/744/pynqz2_user_manual_v1_0-1525725.pdf?srsltid=AYCX9vLy_TG5D1ChoYkouw3WfLflT5sgX5-wBN5sKCOHyVdKwESgY1UC



## Woche 2:
*[6. November - 12. November]* bin krank geworden 

- [x] Leaky Integrate and Fire Modul (LIF) mit Delta Synapse geschrieben 
- [x] Bitgenaues Python Modell von LIF Modul
+ [x] LIF Testbench. Funktioniert.

### DATEN UEBER AXI laden
Ich habe:
1. ein Dummy Modul geschrieben, der a + b addiert. 

```
module add_test (
    input  logic        clk,
    input  logic [31:0] a,
    input  logic [31:0] b,
    output logic [31:0] result
);
    always_ff @(posedge clk)
        result <= a + b;  
endmodule
```
2. Verilog Wrapper fuers Modul erstellt (da ich anscheinend in Block Design nur .Verilog Bloecke verbinden kann (???))

3. IP Integrate > Create Block Design
Add wrapper, add AXI GPIO
*Idee:* a und b sollen von ARM kommen, das Ergebnis soll zurueck in den Register geschrieben werden
### Generate Bitstream erfolgreich
Wenn Linux auf ARM Chip die Daten zur Laufzeit auf FPGA laedt, brauche ich nur .bit (Bitstream) und .hwh (Hradwarebeschreibung) Datei.

| Datei | Pfad im Projektordner |
| --- | --- |
| Bitstream | <projekt>.runs\impl_1\design_1_wrapper.bit |
| Hardware-Beschreibung | <projekt>.gen\sources_1\bd\design_1\hw_handoff\design_1.hwh |


- DATEIEN GLEICH BENENNEN: PYNQ sucht die .hwh-Datei anhand des Namens der .bit-Datei. Beide müssen deshalb denselben Namen haben, nur mit anderer Endung (add_test.bit, add_test.hwh)

In Jupyter Notebook http://192.168.2.99:9090:

1. Neuen Folder add_test erstellt, add_test.bit, add_test.hwh uploadet  
2. Folgenden Code ausgefuehrt:
```
from pynq import Overlay

ol = Overlay("/home/xilinx/jupyter_notebooks/add_test/add_test.bit")

for name, info in ol.ip_dict.items():
    print(name, hex(info['phys_addr']))
    gpio_ab  = ol.axi_gpio_2   # a,b
gpio_res = ol.axi_gpio_1   # result

gpio_ab.mmio.write(0x0, 5)  
gpio_ab.mmio.write(0x8, 35)   

print(gpio_res.mmio.read(0x0))  
```
Als Ergebnis habe ich 40 bekommen.

**TODO Next:** C Code/ AXI Stream

### Reset Logic
https://stitt-hub.com/crafting-clean-reset-logic/

## Woche 3
*[13. November - 19. November]*
- [x] Leaky Integrate and Fire Modul (LIF) mit **exponentieller** Synapse (CUBA LIF) geschrieben 
- [x] Bitgenaues Python Modell von LIF CUBA 
+ [x] LIF CUBA Testbench. Funktioniert.

TODO: Timing Probleme bei CUBA LIF:
- WNS -0.049
- TNS -0.197

**19. Oktober [2. Meeting mit Johannes]:**

TODO's bis zum naechsten Meeting:
- [ ] Timing Problem in CUBA LIF Modul loesen: 
Worst Negative Slack: -0.049, 
Total negative Slack -0.197
*(an welcher Stelle entsteht das? ist das eine valide Option einen kleineren Talt zu benutzen? Wenn ich dieses SNN mit echten neuronalen Daten benutzen will, ist 100MHz sowieso unnoetig schnell)*
timing.xdc die ich verwendet habe:
```
create_clock -period 10  -name clk [get_ports clk]
```
 - [ ] Worst Path in Vivado anschauen (`report_timing_summary`)
 ------------------------------------------------------------
- [x] Testbench fuer snn_layer.sv + bitgenaue Python version dazu, um zu validieren, dass Synapse + Neuron richtig implementiert worden sind
 - [ ] Selbstpruefende Testbench (`assert` statt manuelle Vegleich waere nice)
  ------------------------------------------------------------
- [x] Python Golden Model: nach Masquelier Paper 2008: NUR PYTHON
1. ein 2000 ZU 1 Netz mit STDP trainieren (wie im Paper), float Variante
2. das selbe in Fixpoint
3. (Fixed weights, inference auf FPGA (wobei..davor sollte AXI Stream stehen, um 2000 Datenpunkte zu streamen, vllt ist das eher ein TODO fuer uebernaechstes Meeting)
- [ ]  Wenn die Zeit bleibt: AXI Stream


## Woche 4
### Top-Layer-Testbench
Ich habe Top Layer Testbench geschrieben. [SystemVerilog](../hdl/tb/tb_snn_layer.sv) & [Python Fixpoint](../python_referenzmodell/top_level_sv_vergleich.py)
Die Werte stimmen ueberein. Ich war faul einen vernuenftigen automatischen Testbench zu schreiben.. TODO!!!!!!!!!

Ansonsten habe ich Masquelier et al Paper von 2008 in Python implementiert. 

**30.11.2026**

Ich habe gerade Python Float Variante von Masquelier Paper 2008 fertig, 2000-zu-1 Architektur. Das LIF Neuron erkennt das Pattern.
Ich habe mit STDP trainierte Gewichte in .npy exportiert.
Dann wollte ich inference-only ausprobieren - Neuron soll das selbe Pattern in anderen zufaellig generierten Daten erkennen (dieselbe Statistik wie Pattern!). 

**Inference-only-Test:** ich habe STDP Teil aus der Schleife entfernt, um die Performance mit gefrorenen Gewichten zu testen
**Beobachtung:**

Mit demselben Seed und derselben SIM_TIME - Volltreffer.
Wenn ich SIM_TIME auch minimal veraendere - keine Spikes. ABER WARUM?

Es lag daran, dass wenn ich SIM_TIME aendere, aendere ich auch den Pattern Bin. 
```python
n_bins = SIM_TIME // PATTERN_L
n_pattern_bins = int(n_bins * PATTERN_FRACTION)
chosen_bin_with_pattern = int(rng.integers(n_bins))  # <---- der schuldige
```

STDP hat die Gewichte fuer *ein* Pattern gelernt, im Test wurde ein anderes praesentiert...logisch, dass die Performance am Boden ist

**Fix:** Ich ziehe den Pattern nicht mehr zufaellig, sondern nehme immer den festen bin.
```python
#FIX2:
n_bins = SIM_TIME // PATTERN_L
n_pattern_bins = int(n_bins * PATTERN_FRACTION)
chosen_bin_with_pattern = 10 #FIX2: siehe diary.md FIX2
pattern = data[: N_PRE_PATTERN, chosen_bin_with_pattern * PATTERN_L:(chosen_bin_with_pattern + 1) * PATTERN_L].copy()
```
Jetzt ist Pattern nicht mehr von SIM_TIME abhaengig. (? lasse ich das so ? wirkt unsauber.)

**3. Dezember [3. Meeting mit Johannes]:**
- spannende Diskussion ueber arithmetische Ops mit Two's Complement in Fixed-Point-Format. 
- habe bei mir ein paar Verstaendnisluecken entdeckt - NACHSTUDIEREN!

**TODOs:**
 - [ ] Masquelier et al 2008 Paper in Fixed-Point implementieren.
 - [ ] Implementierung fuer die unterschiedliche Gewicht/ Membranpotential/ Strom Bitbreiten, Vergleich der Performance
 Das Ziel: mich auf die Bitbreiten festlegen, um FPGA Module dementsprechend anzupassen & sie fuer inference-only FPGA run vorzubereiten 

## Woche 4
