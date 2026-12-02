---
name: python-to-fortran
description: Port numerical code from a Python oracle to Fortran. Use for Python-first numerical work destined for Fortran, or when the user asks for parity between the two implementations.
---

# Python to Fortran

**Project rules first.** If the repo has a `PROJECT-MANAGEMENT/` folder, read its `README.md` (none: list the folder) and every file there on code style, Python helpers, and testing before anything else; those rules win over this skill.

New or changed math (a formula, kernel, operator, or algorithm) goes Python-first. Plumbing (I/O, switches, allocation, wiring) goes straight into Fortran.

## 1. Build the oracle

Write the smallest Python that computes what the Fortran routine must compute, with the routine's future interface: same inputs, outputs, names, units, and array shapes. Search the repo for a reference module that already covers part of it, and extend that one.

Done when the oracle runs on one real input.

## 2. Prove the idea

Use proof-table rows that check the oracle against an independent reference (an analytic solution, a limit case, a reference model, or a published result) and its invariants (such as symmetry and conservation). Pre-register any missing rows, then run only the oracle rows with `prove-it`.

Done when the oracle rows PASS. Resolve failures or report the blocker before porting.

## 3. Freeze golden cases

Pick a typical case, the edges (zero, limits, sign changes), and the step 2 cases. Cover every algorithm branch. Save inputs and oracle outputs to one fixture file at round-trip precision (`%.17g` for binary64).

Done when every branch is reached by at least one case and the fixture is saved.

## 4. Port

Translate routine by routine, keeping the oracle's names, structure, and operation order, in the style of the surrounding Fortran (source form, kinds, includes). The port adds no behaviour: an improvement goes into the oracle first, is re-proven, then ported. When the project gates new behaviour behind switches, add one, off by default, so existing results stay identical. Check every line against the traps below.

Done when every oracle routine has its Fortran twin and the project's build compiles it without new warnings.

## 5. Parity gate

Run the Fortran on the golden inputs and compare each output with the oracle's: `abs(f - p) <= atol + rtol * abs(p)`, so outputs near zero do not fail on relative error alone. Reuse the repo's parity harness if it has one (search for `parity`); otherwise take the smaller fit:

- a standalone Fortran driver, built with the project's compiler and flags, that reads the fixture, calls the routine, and writes the outputs;
- a dump switch inside the host program, for routines that run only there.

Pre-register the parity row with the plan's tolerances, then run that row with `prove-it`. Base tolerances on the algorithm's precision, scale, and accumulation or solver error. Handle nonfinite values explicitly if any case expects them.

On a FAIL, dump intermediates on both sides at the same points and fix the first quantity that diverges.

Done when the parity row has status PASS with evidence for every golden case.

## 6. Hand off

Keep the oracle, fixture, and parity check through live verification when applicable. Retain them as regression tests if integrated into the suite. Otherwise mark them temporary under the project's rules. Hand off to `prove-it` for the full proof table.

Done when the handoff names the oracle, fixture, parity check, and which artifacts are temporary.

## Traps

| Python | Fortran | Fix |
|---|---|---|
| floats and literals typically use binary64 | default `real` and literals such as `0.1` commonly use binary32 | use the project's double-precision kind for variables, literals (`0.1_dp`), and conversions (`real(n, dp)`) |
| `1/2` is `0.5` and `//` floors | integer division truncates toward zero | make one operand real for true division. For floor division, use a quotient and remainder with a sign correction when needed |
| `a % b` takes the sign of `b` | `mod(a, b)` takes the sign of `a` | `modulo(a, b)` |
| `range(n)` and `a[i:j]` stop before the end | `do i = 1, n` and `a(i:j)` include it; indices start at 1 | shift indices once, at the interface |
| [NumPy `tofile`](https://numpy.org/doc/stable/reference/generated/numpy.ndarray.tofile.html) writes in C order | array storage is column-major | agree on the file's axis order and test with a nonsquare array |
| a misspelt name raises `NameError` | a misspelt name becomes a new implicitly typed variable | `implicit none` in every new routine |
| `and` / `or` short-circuit | `.and.` / `.or.` may evaluate both sides | nest the `if` when the second test needs the first |
| rebinding an argument stays local | assigning to an argument changes the caller's variable | `intent(in)` on every input |
| locals start fresh each call | locals start undefined; an initialiser in the declaration makes them `save` | assign at run time, not in the declaration |
| `math.sqrt(x)` raises for `x < 0` | real `sqrt(x)` requires a nonnegative argument | validate the domain and enable invalid-operation traps in the test build |
