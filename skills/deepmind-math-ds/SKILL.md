---
name: deepmind-math-ds
description: Unified skill for Google DeepMind Mathematics (AlphaGeometry DD+AR, AlphaProof/Lean 4, FunSearch), DeepMind Graph Theory & Algorithmic Reasoning (CLRS, Jraph, PGMax, Talk-Like-a-Graph), Combinatorial Solvers (OR-Tools CP-SAT, Z3, PySAT, CVXPY, igraph, rustworkx, PyG, JAX), and Google Research Data Science / ML Engineering Agents (DS-STAR, MLE-STAR, BigQuery TimesFM 2.0).
---

# DeepMind Math, Graph Theory & Data Science Stack

Use this skill whenever the user asks to:
- Prove Olympiad/Euclidean geometry theorems (**AlphaGeometry DD+AR**)
- Formally verify mathematical proofs (**AlphaProof / Lean 4**)
- Discover extremal combinatorics constructions, Ramsey graphs, cap sets, or heuristics (**FunSearch**)
- Solve graph theory, neural algorithmic reasoning, factor graph inference, SAT/SMT, MILP, or SDP problems (**CLRS, Jraph, PGMax, OR-Tools CP-SAT, Z3, PySAT, CVXPY, igraph, rustworkx**)
- Run end-to-end data science or Kaggle-style ML engineering pipelines (**DS-STAR**, **MLE-STAR**, **TimesFM 2.0**)

---

## 1. Unified MCP Server (`deepmind-math-ds`)

The `deepmind-math-ds` MCP server (`E:\Developer Box\mcps\deepmind-math-ds\server.py`) provides 5 native tools:

1. **`solve_alphageometry_ddar(problem_or_name, auxiliary_constructions="", max_level=1000, timeout=120)`**
   - Runs DeepMind's symbolic Deductive Database + Algebraic Rules (`DD+AR`) engine from `E:\Developer Box\DeepMind\alphageometry`.
   - Pass a benchmark name (`imo_2000_p1`, `imo_2015_p4`, etc.) or a JGEX problem string (`<premises> ? <goal>`).
   - **AlphaGeometry Hybrid Loop:** If `solve_alphageometry_ddar` returns `SATURATED_UNSOLVED`, propose auxiliary geometric point constructions (using definitions in `E:\Developer Box\DeepMind\alphageometry\defs.txt`) via `auxiliary_constructions` and re-run until `SOLVED`.

2. **`verify_lean4(lean_code, timeout=60)`**
   - Compiles and formally verifies Lean 4 (`v4.35.0` at `E:\Developer Box\Lean4\bin\lean.exe`) proofs.
   - **AlphaProof Loop:** Formulate conjectures in Lean 4, run `verify_lean4`, inspect compiler tactic states/errors, and refine until `status == "VALID_PROOF"`.

3. **`solve_combinatorics_and_graphs(python_code, timeout=120)`**
   - Runs Python 3.13 with all C/Rust solvers and DeepMind graph libraries pre-installed:
     - **DeepMind Graph & Algorithmic Reasoning:** `clrs` (`dm-clrs` 30 classical graph/algorithmic reasoning trajectories), `jraph` (JAX `GraphsTuple` GNNs), `pgmax` (JAX loopy belief propagation on factor graphs), `haiku` (`dm-haiku`), `chex`
     - **SAT / SMT / CP-SAT:** `ortools.sat.python.cp_model`, `z3`, `pysat` (`Glucose3`, `Cadical195`)
     - **Convex / SDP (Lovász $\vartheta$):** `cvxpy` (with `CLARABEL`, `SCS`, `OSQP`, `HIGHS`)
     - **Graph Theory:** `igraph` (VF2 isomorphism, clique number $\omega(G)$, independence number $\alpha(G)$, girth, motifs), `rustworkx`, `networkx`, `torch_geometric`
     - **Symbolic & Numerical:** `sympy`, `scipy`, `numpy`, `jax`, `flax`, `optax`
     - **Tabular ML & DataFrames:** `polars`, `pandas`, `statsmodels`, `lightgbm`, `xgboost`, `catboost`

4. **`run_funsearch_eval(candidate_function_code, evaluator_harness_code, timeout=30)`**
   - Evaluates a candidate `@funsearch.evolve` priority/construction function against an evaluation harness in an isolated subprocess with strict timeout.
   - Reference implementations (`cap_set`, `admissible_set`, `bin_packing`, `corner_free_set`, `cyclic_graphs`) are located in `E:\Developer Box\DeepMind\funsearch`.

5. **`forecast_timesfm_bigquery(source_sql_or_table, timestamp_col, data_col, horizon=30, id_cols=None)`**
   - Runs Google Research's **TimesFM 2.0** foundation model zero-shot via BigQuery `AI.FORECAST` on GCP project `th-letter-analytics`.

---

## 2. Local DeepMind & Google Research Repositories (`E:\Developer Box\DeepMind\`)

| Repository | Path | Purpose |
| :--- | :--- | :--- |
| **AlphaGeometry** | `E:\Developer Box\DeepMind\alphageometry` | Symbolic DD+AR theorem prover, `defs.txt`, `rules.txt`, `imo_ag_30.txt`, `jgex_ag_231.txt` |
| **FunSearch** | `E:\Developer Box\DeepMind\funsearch` | Evolutionary program search (`cap_set`, `cyclic_graphs`, `bin_packing`, `admissible_set`) |
| **CLRS (DeepMind)** | `E:\Developer Box\DeepMind\clrs` | Neural Algorithmic Reasoning benchmark across 30 classical CLRS graph/sorting/search algorithms |
| **Jraph (DeepMind)** | `E:\Developer Box\DeepMind\jraph` | DeepMind's Graph Neural Network library in JAX (`GraphsTuple`, message-passing layers) |
| **PGMax (DeepMind)** | `E:\Developer Box\DeepMind\PGMax` | Factor graphs and loopy belief propagation / max-product inference on discrete variables in JAX |
| **Talk Like a Graph** | `E:\Developer Box\DeepMind\talk-like-a-graph` | Google Research graph-to-text encoding and graph reasoning benchmark for LLMs |
| **DS-STAR** | `E:\Developer Box\DeepMind\ds-star` | Multi-agent Data Science (`Analyzer` -> `Planner` -> `Coder` -> `Verifier` -> `Router` -> `Finalyzer`) |
| **MLE-STAR (ADK)** | `E:\Developer Box\DeepMind\mle-star-adk` | Official Google ADK Machine Learning Engineering agent (`initialization`, `refinement`, `ensemble`, `submission`, data-leakage checker) |
| **MLE-STAR Examples** | `E:\Developer Box\DeepMind\mle-star` | Example intermediate outputs and final Kaggle solutions from MLE-STAR |
| **Data-Science (ADK)** | `E:\Developer Box\DeepMind\data-science-adk` | Official Google ADK Data Science agent (`bigquery`, `bqml`, `analytics`, `chase_sql`) |
