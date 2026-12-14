# Exercise 2: Workflows. Notes and Thoughts
FYI:
I work through the exercises sequentially and like to keep separate versions
of the files like for  Snakefile (local, failure, sbatch, failure_hash, executor, profile).
This makes it easier for me to go back and understand what I did at each step. The main Snakefile contains the final workflow with wildcards, as it was the last one.

# Tasks 1/2 

Snakemake determines dependencies through the inputand output files. The dry run reports the reasons
for executing each rule.
Automatically realizes what needs to be recomputed and what not, if everything is up to date. (very nice)

# Task 3: Explore dependencies

One always gets a reason for why certain jobs are rerun depending on which input or output files are missing:
- Missing PDF > plotting only (`Missing output files`).
- Modified plotting script > plotting only (`Updated input files`).
- Modified calculation script > both rules
  (`Input files updated by another job` for plotting).

# Task 3.1: Failure and recovery

A nonzero exit status prevents dependent rules from running. I used "exit 1" to simulate that in a separate snakemake file: 
snakemake -s Snakefile_failure --cores 1 
However snakemake of course does not detect if the results are correct, so if the code runs, it will not throw an error and produce wrong results.

#Task 4: sbatch 

`--wait` ensures that Snakemake waits for confirmation of completion of the calculation, otherwise it immediately takes the submission as a signal. It also returns the exit status
of the Slurm job, so Snakemake knows whether it succeeded or failed.

exitcodes and what they mean (notes for me):
- 0 → successful execution; proceed to the next rule.
- Nonzero → failed execution; do not start dependent rules.

Ran:
snakemake --cores 2 --forceall #forceall reruns all jobs even though output might alrready be there

Checked the generated logs with `ls -lt *.log` and monitored job status,execution times and CPU allocation with:
sacct -j 697,698 --format=JobID,State,Start,End,AllocCPUS,ExitCode

With `afterok`, Slurm manages dependencies through job IDs, whereas Snakemake manages dependencies through input and output files.

No difference in terms of parallelization. Both jobs still received 1 CPU each, since we defined this in sbatch.
What I understood: with --cores 4 we give Snakemake more room to run jobs in parallel locally, but that does not change the resources
requested from Slurm. And of course plotting still has to wait for the calculation anyway, no matter how many cores are available.

#Task 5: modules and local rules, md5sum check 

Created a second Snakefile in data/ and used the same curl commands as in the Makefile to download the files.

For the checksum verification I used e.g. for Model.csv:

hash=$(grep 'Model.csv$' {input} | cut -d ' ' -f1)
echo "$hash  {output}" | md5sum --check

grep finds the corresponding line in md5sums.txt, cut extracts only the expected hash and md5sum --check compares it to the actual checksum of the downloaded file.
If they don't match > nonzero exit status > rule fails.
cave: Checksums are only checked when the rule actually runs!
So if the file already exists and is up to date, Snakemake does not automatically verify its checksum again.

Tested a wrong checksum for Model.csv using separate
Snakefile_failure_hash files with:
snakemake -s Snakefile_failure_hash --cores 1 --force ../data/Model.csv

Returned:
- non-zero exit status 1
- Error in rule download_model
- Removing output files of failed job since they might be corrupted

Very useful: Snakemake automatically removes potentially corrupted files so they are not used in downstream analyses!

Why localrule: True for downloading?
Compute nodes may not always have internet access and downloading does not require much computational power. Submitting a Slurm job would just
add unnecessary queueing overhead. 
With localrule: True, downloading and checksum verification stay local even when using the Slurm executor later on.


#Task 6: slurm executor

Instead of writing the sbatch commands ourselves, one can define the resources directly in the rules (threads, mem_mb, runtime in minutes).
Ran:
snakemake --executor slurm --jobs 1 --default-resources slurm_partition=standard
Had some issues with the Slurm account not being found, but it also worked without specifying one.
Again checked the resources with sacct:
sacct -j 702,703 --format=JobID,State,AllocCPUS,ReqMem,Timelimit,ExitCode

The plugin handles job submission,cresource requests and job monitoring. The rules themselves are
no longer Slurm-specific, so we can use the same Snakefile locally or on the cluster by just changing how we call Snakemake.
Downloads still happen locally (localrule: True).

Question in the task description: Increasing --jobs allows more Slurm jobs to run simultaneously, but similiar to before  this does not change our dependencies. Executor just adds 
nice implementability and easier handling 

 
# Task 7: Profiles

Instead of specifying all the arguments in the command line, we can define them in a yaml file and reuse these settings.
General syntax:
- default-resources > general resource settings
- set-resources > resources for individual rules
- set-threads > number of threads for individual rules

snakemake --profile profiles/slurm

Questions to be answered in the t ask: 
Calculation/plotting- should they have same resources? > No. Calculation (depending on the analysis) probably more resource-intensive.
Where should a tool's thread count or memory requirements that scale with input size be recorded? directly in the rules probably? are dependent on analysis 
Generally speaking, I think keeping  cluster specific settings (account, partition, executor)  would make sense in the profile and the computational requirements in the rules.
This way we only need to adapt the profile when changing clusters 

# Task 8: wildcards

use {cohort} as a wildcard.
should look like the following:
output:
    "compare_dependency-{cohort}.tsv"

expand() generates the requested filenames for both cohorts:
expand("compare_dependency-{cohort}.tsv", cohort=["BRCA", "LUSC"])

We can then access the respective cohort in the shell command
with {wildcards.cohort}:
python3 compare_dependency.py {wildcards.cohort} KRAS PIK3CA --workers {threads}

threads: 2 > two CPUs per comparison job
--workers {threads} > two gene fits in parallel
jobs: 2 in the profile > up to two Slurm jobs simultaneously

Ran:
snakemake --profile profiles/slurm --forcerun compare_dependency

Unlike calculation and plotting, the two cohort comparisons are independent of each other and can therefore run in parallel.
Deleting the BRCA table only triggers calculation and plotting for BRCA like expected. 
