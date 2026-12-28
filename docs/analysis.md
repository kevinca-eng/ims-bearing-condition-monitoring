# Bearing fault detection and maintenance planning

[Project overview](../README.md) · [Reproduction steps](reproduce.md) · [Data notes](../data/README.md) · [Alarm audit](../results/alarm_audit.csv)

The strongest evidence comes from two outer-race faults on the IMS test rig. The same alarm gave 74.5 hours of warning on one run and 41.7 hours on another. Could a maintenance team respond in time? [The policy comparison](#6-what-is-the-warning-worth) shows why the answer depends on the response delay.

The rig used four Rexnord ZA-2115 bearings on one shaft at a nominal 2,000 rpm and 6,000 lb radial load. Accelerometers measured vibration at each housing in snapshots of 20,480 samples. The typical recording interval was ten minutes.

Sections 1 to 4 examine Test 2, bearing 1. Section 5 compares the same alarm across all three tests. The feature replay uses archived time series and spectral summaries. Only a separate [raw-data run](reproduce.md) recomputes the original spectra.

![Health indicators](../results/test2/figures/bearing1_1_health_indicators.png)

## Test 2 findings

| Question | Answer |
|---|---|
| When does the visible signal change begin? | Hour 88.7 of 163.5. The envelope amplitude at the outer-race frequency jumps about 4x within 30 minutes. RMS rises only about 8 % at the same moment. |
| How much warning does a simple alarm give? | 74.5 h (envelope at BPFO), 73.7 h (RMS), 46.7 h (kurtosis), none (crest factor). |
| Which defect fits the signal? | A 236 Hz peak with second and third harmonics supports an outer-race defect. The inner-race and roller peaks are weak. |
| Which bearing? | Bearing 1. Its housing alarms 28 h before any other and reads about 10x higher. This clean separation did not repeat in the other tests. |

For every indicator, the alarm threshold is the mean plus five population standard deviations over the first 24 elapsed hours. The third consecutive reading above that threshold confirms the alarm.

## 1. Why a bearing fails, and what that does to the signal

Repeated rolling contact can initiate cracks below the raceway surface. When a crack reaches the surface, a small flake of metal can break away, leaving a pit called a spall.

Each roller that crosses a spall can generate a short impact. Its repetition rate and its high-frequency content guide the analysis.

1. **Bearing geometry sets the expected impact rate.** For a fixed outer ring, the ball pass frequency of the outer race (BPFO) depends on roller count `n`, roller diameter `d`, pitch diameter `D`, contact angle `φ` and shaft frequency `f_r`.

   ```
   BPFO = (n / 2) · f_r · (1 − (d / D) · cos φ)
   ```

   For the ZA-2115, n = 16, d = 0.331 in, D = 2.815 in, φ = 15.17°, f_r = 2000 / 60 = 33.33 Hz

   | Defect | Formula result | Order (x shaft speed) |
   |---|---|---|
   | Outer race, BPFO | 236.4 Hz | 7.092 |
   | Inner race, BPFI | 296.9 Hz | 8.908 |
   | Roller, 2 x BSF | 279.8 Hz | 8.394 |
   | Cage, FTF | 14.8 Hz | 0.443 |

2. **Each impact can excite a structural resonance.** The signal envelope recovers the repetition rate from bursts of high-frequency vibration.

## 2. Health indicators over the bearing's life

The figure at the top shows four indicators for bearing 1.

- **RMS** measures the overall vibration level. It gives 73.7 hours of warning here, but the increase at onset is only about 8%. A shift in the baseline can matter as much as damage.
- **Kurtosis** reacts to impulsive vibration and triggers about 27 hours later than the outer-race envelope indicator.
- **Crest factor** never gives a confirmed alarm. It depends on one sample per record and is too noisy.
- **Envelope amplitude at BPFO** gives the earliest confirmed warning among these four indicators and connects the observed impacts to a specific mechanical hypothesis.

Between hours 118 and 135, the outer-race amplitude falls before rising again. The cause of the dip is uncertain. This analysis records the first confirmed crossing and makes no decision about clearing alarms.

## 3. Spectral evidence for the outer-race defect

**Step 1, find the resonance.** Comparing the average raw spectrum before and after the alarm shows where the defect put its energy: a comb of lines around 3 to 5 kHz, spaced by the impact rate. The low-frequency region barely changes. The band 2.5 to 5.5 kHz is used for demodulation.

![Resonance band](../results/test2/figures/bearing1_2_resonance_band.png)

**Step 2, isolate the impact rate.** Apply a 2.5–5.5 kHz band-pass filter, take the magnitude of the analytic signal from the Hilbert transform and calculate the envelope spectrum with an FFT. The post-alarm spectrum averages up to 144 records starting at confirmation. That is roughly 24 hours at nominal cadence. This spectral evidence becomes available after the alarm.

![Envelope spectrum](../results/test2/figures/bearing1_3_envelope_spectrum.png)

| Evidence | Value |
|---|---|
| Dominant envelope line | 236.0 Hz (theory 236.4 Hz, −0.2 %) |
| Line height over noise floor | 18.5x at BPFO, 11.3x at 2 x BPFO, 6.6x at 3 x BPFO |
| At BPFI and 2 x BSF | 1.1x, i.e. nothing |
| Growth against healthy baseline | 16x |

An outer-race defect stays in the same part of the load zone. Repeated impacts can produce a strong series of harmonics. An inner-race defect rotates through the load zone and can produce sidebands separated by approximately one shaft frequency.

**Step 3, the same spectrum for every snapshot.** The line becomes visible around hour 88.7.

![Envelope waterfall](../results/test2/figures/bearing1_4_envelope_waterfall.png)

## 4. The alarm, and how far to trust it

The table gives running hours from each confirmed event to the last usable recording.

| k (sigma) | Persistence | RMS | Kurtosis | Crest factor | Envelope at BPFO |
|---|---|---|---|---|---|
| 3 | 1 | 78.2 (early) | 55.7 | 89.0 (early) | 138.5 (early) |
| 3 | 3 | 74.5 | 55.3 | 1.7 | 74.5 |
| 4 | 3 | 74.5 | 48.2 | none | 74.5 |
| **5** | **3** | **73.7** | **46.7** | **none** | **74.5** |
| 6 | 6 | 71.8 | 45.8 | none | 74.0 |
| 8 | 6 | 67.8 | 45.8 | none | 74.0 |

“Early” in this table means before the visually identified change near 88.7 h. The true onset of damage is unknown. A single-snapshot rule gives several early crossings. Across the tested settings with persistence, the envelope warning varies less than the RMS warning.

![All bearings](../results/test2/figures/bearing1_5_all_bearings.png)

Channels on other housings also trigger later in the run. The shared shaft and base transmit vibration from one housing to another. In Test 2, bearing 1 shows the earliest and strongest outer-race response. Test 3 shows why this clue alone cannot reliably locate the damage.

## 5. Applying the same rule to Tests 1 and 3

Test 2 informed the band, baseline length, threshold and persistence. The other tests use the same settings. The review selects the documented bearing, its first channel and the expected defect frequency retrospectively. Running hours count gaps longer than 20 minutes as ten minutes of operation. The archive has no independent stop log to verify this assumption.

**Replay audit.** All 96 first-alarm or no-alarm decisions (16 channels × 6 indicators across the runs) agree with the archived summaries within their published rounding. All 60 sensitivity combinations on the four documented cases also agree. Resetting unfinished alarm streaks after gaps changed none of the 96 first decisions. This is a reproducibility check. Channels sharing a shaft do not provide independent validation samples. The exported audit records the confirming snapshot with a zero-based index, the two lead times and the gap-reset result.

| Test | Documented failure | Run length | Alarm on the expected defect line | Line found vs theory | Line over noise floor | Verdict |
|---|---|---|---|---|---|---|
| 2 | Bearing 1, outer race | 163.5 h | 74.5 h before end | 236.0 Hz vs 236.4 | 18.5x, harmonics 11x and 7x | Detected and diagnosed |
| 3 | Bearing 3, outer race | 1053.2 h | 41.7 h before end | 237.0 Hz vs 236.4 | 21.6x, harmonics 15x and 12x | Detected and diagnosed |
| 1 | Bearing 3, inner race | 345.3 h | 53.0 h before end | 301.2 Hz vs 296.9 | 2.2x after alarm, 3.2x in final 24 h | Sidebands support the diagnosis |
| 1 | Bearing 4, roller | 345.3 h | 303.5 h before end | 283.1 Hz vs 279.8 | 3.0x | Not confirmed |

**What held up**

- **Both documented outer-race cases have clear frequency evidence.** In test 3 the warning time is 41.7 to 41.8 h across the tested thresholds from 3 to 8 sigma with three consecutive readings.
- **The inner-race failure shows the textbook signature.** In the final 24 h the line at 301.1 Hz has sidebands at 267.4 and 334.9 Hz, a spacing of 33.7 and 33.8 Hz, which is the shaft speed. An inner-race defect rotates with the shaft through the load zone, so its impacts are amplitude-modulated once per revolution. Measured as a multiple of the measured shaft line, the defect line is at order 8.909 against 8.908 from the geometry.

![Inner race](../results/test1/figures/bearing3_3b_envelope_spectrum_final_24h.png)

![Test 3](../results/test3/figures/bearing3_1_health_indicators.png)

**What did not hold up**

- **RMS responds to operating changes.** Test 1 has a long acquisition gap near the end of the baseline. All eight RMS channels trigger after the restart, including channels on bearings with no documented fault. In Test 3, RMS on the documented bearing gives 58.8 h of warning, but bearing 4 also triggers hundreds of hours earlier. A large RMS change alone is difficult to interpret.
- **The inner-race alarm is sensitive to the threshold.** With three consecutive readings and at least 5 sigma, the warning is 48 to 53 h. At 3 or 4 sigma it fires 184 to 248 h before the end, well before the later spectral evidence. The line stands only 2 to 3x above the noise floor, against about 20x for the outer-race cases, because the modulation spreads its energy into sidebands.
- **The roller defect is not confirmed.** The 2 x BSF alarm on bearing 4 fires after 42 running hours, fades for more than 100 h and returns. Whether that is early damage or run-in cannot be decided from this data. The spectrum is dominated by the cage frequency (14.9 Hz, 6 to 12x the noise floor), which is the expected modulation for a roller defect, with 2 x BSF at 2.5 to 3x. There is also a line at 238 Hz, where an outer-race defect would be. A single-line picker cannot separate these.
- **Locating the bearing by amplitude is unreliable.** In test 2 the failed housing reads about 10x higher than the others. In test 3 the failed bearing 3 and its healthy neighbour 4 alarm in the same snapshot at nearly the same amplitude (ratio 1.1). In test 1 a channel on healthy bearing 2 alarms at the inner-race line 2.7 h before bearing 3 does.
- **Warning time varies by a factor of almost two** between the two outer-race failures (74.5 h and 41.7 h), on identical bearings under identical load. A maintenance plan cannot assume a fixed lead time.

See the [data notes](../data/README.md) for the discrepancy in the length of Test 3. This analysis keeps 6,323 snapshots through 18 April 2004.

## 6. What is the warning worth?

The model simulates one bearing position on a continuously used bottleneck machine. Each cycle includes uptime and downtime. Annual cost is the ratio of total cost to total cycle time multiplied by 8,760, plus monitoring overhead where applicable.

- **Run to failure** incurs an unplanned stop at the end of each life.
- **Fixed interval** replaces at the selected age or at failure, whichever occurs first. A grid search over the renewal cost selects an age near 18,290 h.
- **Condition-based** replaces after the response delay if a detection occurs and enough life remains. Otherwise the bearing runs to failure.

### Which numbers are assumptions?

The three reviewed warnings are 41.7, 53.0 and 74.5 running hours. The roller case is excluded because its crossing is ambiguous. Assigning a 75% probability of detection is a scenario choice based on the three reviewed cases out of four. It is not a measured plant detection rate. The default model samples uniformly between the endpoints. A second model samples the three observations with equal weight. Both assume the rig warnings transfer to service.

| Assumption | Base value |
|---|---|
| Bearing life | Weibull, L10 of 8,000 h, shape 1.5 |
| Planned replacement | 2 h downtime and 1,500 in job costs |
| Failure replacement | 16 h downtime and 6,000 in job costs |
| Lost contribution per hour | 2,000 currency units |
| Annual monitoring | 1,000 plus 0.5 false alarms at 500 each |
| Alarm to start of work | 24 running hours |

### Results at a 24-hour response time

| Policy | Annual cost | Downtime per year | Unplanned stops per year |
|---|---:|---:|---:|
| Run to failure | 10,281 | 4.33 h | 0.27 |
| Fixed interval | 8,518 | 3.47 h | 0.17 |
| Condition-based, uniform | 4,945 | 1.49 h | 0.07 |

![Modelled annual costs](../results/maintenance/1_policy_costs.png)

The **51.9% reduction** relative to run to failure is a simulation result under the assumptions above. Monitoring is cheapest in 11 of the 12 [scenario comparisons](../results/maintenance/robustness.csv). When monitoring costs five times as much, fixed intervals win.

### How sensitive is that result?

![Two scenarios for the warning distribution](../results/maintenance/4_warning_assumptions.png)

| Response | Uniform warnings | Resampled warnings | Fixed interval |
|---|---:|---:|---:|
| 24 h | 4,945 | 4,945 | 8,518 |
| 48 h | 6,213 | 7,137 | 8,518 |
| **54 h** | **7,419** | **9,333** | **8,518** |
| 60 h | 8,621 | 9,333 | 8,518 |

At 54 h only one of the three observed warnings is long enough to act. A uniform model assigns more probability to longer warnings. The two scenarios recommend different policies at 54, 56 and 58 h on the two-hour grid. This disagreement matters more than the simulation's sampling error. A plant would need more independent warning histories and actual response-time records before choosing a replacement policy.

In the uniform scenario the interpolated crossover is about 59.5 h against fixed interval and 68.3 h against run to failure. At the default 24 h response, the corresponding break-even detection probabilities are about 34% and 14%.

[Response sweep](../results/maintenance/2_cost_vs_response_time.png) · [Detection sweep](../results/maintenance/3_cost_vs_detection.png) · [Resampled warnings](../results/maintenance/sweep_empirical.csv)

The simulation uses 400,000 cycles per scenario with seed 0. The cost standard error describes Monte Carlo variability using the delta method. The run-to-failure and fixed-interval simulations are both within 0.4% of their respective renewal benchmarks (10,277 and 8,491). No shared crews, spares, buffer stocks or production calendars are modelled.

## Limitations

- **Three runs, four documented failures.** The rule was set on test 2 and applied unchanged to tests 1 and 3. That is two clean outer-race detections, one weaker inner-race detection and one unconfirmed roller case, all on one bearing type at one speed and load.
- **Endpoint.** Test 2 ends here at 2004-02-19 06:02:39, after 163.5 running hours. The script discards two trailing low-vibration files as a probable rig stop. The last retained timestamp serves as the endpoint. The actual time to mechanical seizure is unknown.
- **Sampling-rate caveat.** The dataset readme calls each file a 1-second record of 20 480 points and also gives the rate as 20 kHz. Those do not agree. This analysis uses 20 480 Hz, which puts the line at 236.0 Hz. With 20 000 Hz it would be at 230.5 Hz, 2.5 % below theory.
- **Sampling-rate-independent check.** The ratio of the defect line to the shaft line does not depend on the sampling rate. Taking the low-frequency line at 33.7 to 33.8 Hz as shaft speed gives outer-race orders of 6.99 (test 2) and 7.02 (test 3) against 7.09 in theory, 1.1 to 1.4 % low, and an inner-race order of 8.909 against 8.908. The shaft-line identification is supported by the inner-race sideband spacing in test 1 (33.7 Hz), but there is no tachometer signal. Why the outer-race line sits low while the inner-race line does not is not explained here.
- **Scope.** The alarm detects an existing change. It does not estimate remaining useful life. Measured warning times enter the policy simulation only after the experiment.

## References

- H. Qiu, J. Lee, J. Lin, G. Yu. "Wavelet filter-based weak signature detection method and its application on rolling element bearing prognostics." Journal of Sound and Vibration 289 (2006) 1066-1090.
- J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007). IMS, University of Cincinnati. [Bearing Data Set](../data/README.md). NASA Prognostics Data Repository.
- R. B. Randall, J. Antoni. "Rolling element bearing diagnostics: a tutorial." Mechanical Systems and Signal Processing 25 (2011) 485-520.
