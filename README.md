# deepmind-math-ds

[![deepmind-math-ds project overview](https://the40thieves.dev/og/card/deepmind-math-ds.svg?v=glass-1)](https://the40thieves.dev/deepmind-math-ds/)

Unified **DeepMind Mathematics, Formal Verification, Graph Theory, Neural Algorithmic Reasoning, Combinatorial Optimization, and Data Science** MCP Server built on [FastMCP](https://github.com/jlowin/fastmcp).

[Project page](https://the40thieves.dev/deepmind-math-ds/) · [Getting started](#installation) · [Guides](https://docs.the40thieves.dev/deepmind-math-ds) · [First graph](https://docs.the40thieves.dev/deepmind-math-ds/first-graph) · [Issues](https://github.com/The-40-Thieves/deepmind-math-ds/issues)

No embedded LLM, no hardcoded keys, no telemetry: **the caller is the model**.

---

## Tools Provided

| Tool | Engine / Backend | Purpose |
| :--- | :--- | :--- |
| **`solve_alphageometry_ddar`** | DeepMind [AlphaGeometry](https://github.com/google-deepmind/alphageometry) (`DD+AR`) | Runs Deductive Database + Algebraic Rules (`DD+AR`) symbolic deduction on IMO (`imo_ag_30.txt`), JGEX (`jgex_ag_231.txt`), or custom JGEX geometry clauses, with optional LLM-supplied `auxiliary_constructions` (eliminating the 6.5 GB Meliad checkpoint requirement). |
| **`verify_lean4`** | [Lean 4](https://lean-lang.org/) (`lean` / `elan`) | Compiles and formally verifies mathematical proofs and tactic scripts (`AlphaProof`-style step-by-step verification), flagging any `sorry` axioms. |
| **`solve_combinatorics_and_graphs`** | DeepMind `clrs`, `jraph`, `pgmax`, `dm-haiku` + `ortools` (CP-SAT), `z3-solver`, `python-sat`, `cvxpy`, `igraph`, `rustworkx`, `networkx`, `torch_geometric`, `sympy`, `jax` | Executes combinatorial optimization, SAT/SMT, semidefinite programming (Lovász $\vartheta$), graph isomorphism/invariants, factor graph belief propagation, CLRS algorithmic trajectories, and tabular ML (`polars`, `lightgbm`, `xgboost`, `catboost`) in a subprocess with the server account's permissions. |
| **`run_funsearch_eval`** | DeepMind [FunSearch](https://github.com/google-deepmind/funsearch) | Runs a supplied Python candidate and evaluation harness together in a subprocess with a timeout and the server account's permissions. |
| **`forecast_timesfm_bigquery`** | Google Research **TimesFM 2.0** (`AI.FORECAST`) | Zero-shot foundation time-series forecasting via BigQuery `AI.FORECAST` using Application Default Credentials (ADC) — 0 GB local model weights. |
| **`search_google_developer_knowledge`** | [Google Developer Knowledge API](https://developers.google.com/knowledge) | Sends a documentation query using Application Default Credentials. Google API quota applies. |

---

## Configuration (`mcp_config.json`)

Replace the sample paths with local absolute paths. Omit optional variables for tools you do not use. The [setup guide](docs/getting-started.mdx) includes Windows and Unix examples.

```json
{
  "mcpServers": {
    "deepmind-math-ds": {
      "command": "/path/to/deepmind-math-ds/.venv/bin/python",
      "args": ["/path/to/deepmind-math-ds/server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "ALPHAGEOMETRY_DIR": "/path/to/alphageometry",
        "ELAN_HOME": "/path/to/lean4",
        "GOOGLE_CLOUD_PROJECT": "your-gcp-project-id"
      }
    }
  }
}
```

### Environment Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `ALPHAGEOMETRY_DIR` | Path to cloned `google-deepmind/alphageometry` repo | `E:\Developer Box\DeepMind\alphageometry` |
| `ELAN_HOME` | Path to Lean 4 `elan` home directory | `~/.elan` |
| `LEAN_BIN` | Explicit path to `lean` binary (optional override) | `$ELAN_HOME/bin/lean` |
| `GOOGLE_CLOUD_PROJECT` | Default project for forecasts and fallback for documentation search | ADC default project |
| `GOOGLE_CLOUD_QUOTA_PROJECT` | Quota project for documentation search | `GOOGLE_CLOUD_PROJECT` |

---

## Installation

For a minimal Python 3.11+ installation, see [Connect an MCP client](docs/getting-started.mdx). The requirements file below installs the larger solver and data science stack. For Lean verification, install Lean 4 and set `LEAN_BIN` if the executable is outside the default location. For geometry, point `ALPHAGEOMETRY_DIR` at your own checkout. The linked research projects describe upstream work. This server exposes the functions in [server.py](server.py), including an evaluator that runs caller-supplied code. Use trusted inputs.

```bash
pip install -r requirements.txt
```
