#!/usr/bin/env python3
import csv
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

### add parser ###
parser = argparse.ArgumentParser() #create a parser
parser.add_argument("cohort") #accept the comparison cohort
args = parser.parse_args() #read the argument from the commandline

COHORT = args.cohort

with open(f"compare_dependency-{COHORT}.tsv", newline="") as source: #generalize input variable here
    rows = list(csv.DictReader(source, delimiter="\t"))
cohort = rows[0]["cohort"]

figure, axis = plt.subplots(figsize=(7, 4))
for i, row in enumerate(rows):
    lower, median, upper = (float(row[key]) for key in ("lower", "median", "upper"))
    axis.hlines(i, lower, upper, color="#2b6481")
    axis.plot(median, i, "o", color="#2b6481")
axis.axvline(color="0.65", linestyle="--")
axis.set_yticks(range(len(rows)), [row["gene"] for row in rows])
axis.invert_yaxis()
axis.set_xlabel(f"{cohort} minus LUAD gene effect (95% credible interval)")
axis.set_title(f"{cohort} vs LUAD")
figure.tight_layout()
figure.savefig(f"plot_dependency-{COHORT}.pdf") #generalize output filename with cohort variable

#from commandline, call with: 
#python plot_dependency_argparse.py BRCA
#python plot_dependency_argparse.py LUSC

# testing plotting dependencies with snakemake, will this run? 
