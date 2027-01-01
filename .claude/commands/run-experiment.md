Run a benchmark experiment suite for the apriori_window project.

Steps:
1. Read experiments/README.md and the requested paper's reproduction guide.
2. Resolve the requested track and configuration in experiments/configs/. Ask only
   if the requested experiment or parameters cannot be determined from the task.
3. Use the track's entry point: experiments/run/ for AROB/DSAA,
   experiments/thesis/ for thesis measurements, or experiments/iccde/ for ICCDE.
   experiments/taimma/ remains a shared dependency of ICCDE.
4. Create a new run ID under runs/ and use the runner's snapshot and environment
   checks. Do not mix fresh measurements into a frozen historical run.
5. Save reports under experiments/reports/ and update the experiment registry
   through the track's reporting command. Distinguish failures from zero results.
6. Report measured timing, memory and applicable exactness/accuracy metrics.

For the current thesis, main A/B/C correspond to archived A2/B/E. Archived A1/C
are supplements and archived D is outside the manuscript scope. Figure-only
requests should use the saved reports instead of starting new measurements.
