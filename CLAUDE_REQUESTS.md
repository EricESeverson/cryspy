# Asking Claude for code: open a GitHub issue

*Drafted by Claude.*

For your project, Claude can write two kinds of things: working Python code,
and a visualizer that draws a concrete example. You ask for either one by
opening an issue on this repository. Claude's answer comes back as a pull
request into your `project-N` branch, which you read, test and merge.

## Steps

1. On the repository page, open **Issues**, then **New issue**, and choose
   **Request for Claude**.
2. Put your branch in the title, for example `[project-3] Point addition on
   an elliptic curve`.
3. Fill in the sections of the template (below). Delete the grey hints.
4. Submit. The issue gets a number; Claude's pull request will mention it.

## What makes a request Claude can build

Claude needs a design to build from. You decide what the code does and what
the picture shows; Claude does the typing and the testing.

- **Say how it should work.** Function names, inputs, outputs, and the steps
  in order. Pseudocode is perfect. For a visualizer, sketch the picture on
  paper and paste a photo.
- **Give a small example you can check by hand,** with the answer you expect.
  This is how you will know the code is right.
- **Say what you will do with it.** Which numbers you will run it on, and what
  you want to see: a table, a timing, a profile, a plot.
- **Ask for one thing per issue.** Two requests, two issues.

"Suggest some plots" or "give me project ideas" is not a request: Claude would
be making your design decisions. "Plot the gap between consecutive outputs
for these three generators, with n on the x-axis" is.

## An example

A request for the pseudorandomness project, written as an issue:

> **[project-5] The other five generators on my shortlist**
>
> **Branch:** project-5. **Kind:** code
>
> **What it should do.** Implement LFSR, Mersenne twister, Blum Blum Shub,
> a hash-based generator and ChaCha20, plus a function that finds the period
> of a sequence.
>
> **How it should work.** Same shape as my `linear_congruential_generator(seed,
> a, c, m, n)`: a seed, the generator's own parameters, and `n`; returns a
> list of `n` integers. `find_period(values)` returns where the repeating part
> starts and its length.
>
> **A concrete example.** My LCG with `a=5, c=3, m=2**10` should have period
> 1024.
>
> **Experiments and data.** Run each generator through my entropy, n-gram,
> runs and autocorrelation plots and compare them.
>
> **What I already have.** The LCG and the plotting helpers in my project
> notebook.

Eric's own requests look the same: see issues #44 and #45.
