# Can a compact equation describe the peak?

**Exploratory decision fixed after the calibration and before extracting windows.** A stronger signal at the actual timing marker could still be explained well by a simple centre indicator. The target here is the raw probability of an immediate repeat in a selected window. The original M2-centred contrast continues to answer a different question. The meetings have already contributed to the aggregate findings.

## Selection

Use the same 26 natural meetings and the frozen 150 ms waveform definition. Sort connected components by the SHA-256 of ASCII AMI-equation-1/ followed by the lexicographically first meeting ID. Hold out the first two groups (nine meetings and one meeting), pool the other six (16 meetings) for training, and never refit after comparison. The two held groups differ greatly in size. Keep their scores separate.

Within one speaker run take seven consecutive adjacent pairs centred at a marked pair, spanning eight words. Require all seven pair positions to exist and only the centre to be marked. Scan left to right, rejecting any window sharing a word with an accepted window. For competing events at one word use the closest, then the earlier event. No wrapping. This selects sufficiently long, isolated stretches and can change the measured peak. No window or meeting crosses the split.

Group the pairs by three covariates. Each input code is a fixed numeric representative of a bin.

- d is signed offset in pairs, −3 to +3.
- t is the measured low-energy duration before the resumption in seconds. Intervals [0.15, 0.20), [0.20, 0.30) and [0.30, infinity) receive 0.175, 0.25 and 0.45.
- f is the left word’s relative frequency in the entire meeting prefix **before the eight-word window**. Empty prefixes count as zero. Intervals [0, 0.001), [0.001, 0.01) and [0.01, 1] receive 0.0005, 0.005 and 0.03. This excludes both words of the focal pair from its frequency estimate.

## Fit and decision

Feed all occupied training cells once per attempt. Each target is the raw repeated fraction. Omit empty cells, never assign them zero. Use the same CSV for the three local symbolic engines, seed requests 301211–301213, one process at a time, one numerical thread, no paid services or GPU. Fix the [adapter](../scripts/acoustic_fit.py) in the manifest. Use an outer limit of 240 s per attempt including startup. Native budgets differ. Record incomplete fits and invalid predictions. No speed ranking or substitution. Fit without comparison features or labels. After fitting, seal formulas before evaluating them on the unlabelled feature grid.

Score per-pair Brier loss from the grouped binary counts without clipping. Verify it against the [weighted-cell identity](../proofs/CellLoss.lean). Report the count of occupied test cells absent at training, range violations and separate group results. Compare with training estimates pooled by pair for a constant, the centre indicator alone, prefix frequency alone and centre × frequency. Fall back to the overall training rate in an empty stratum. Also retain the adapter controls. Unequal weighting in symbolic training versus scoring is deliberate and disclosed. This is an end-to-end comparison with simple estimators. It does not isolate the search procedure.

Only a method with all three attempts complete and all outputs in [0,1] can advance. Require its median Brier loss to beat every valid simple control separately in both held groups. No selection of a favourable seed. Otherwise retain the baselines, record the failures and leave the equation unresolved. Two previously observed groups cannot establish transfer or causation.
