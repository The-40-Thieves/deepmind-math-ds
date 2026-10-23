import os
import sys
import time
import tempfile
import subprocess
from pathlib import Path
from typing import Optional

from fastmcp import FastMCP

# Configurable paths via environment variables with local defaults
ALPHAGEOMETRY_DIR = Path(
    os.environ.get("ALPHAGEOMETRY_DIR", r"E:\Developer Box\DeepMind\alphageometry")
)
if ALPHAGEOMETRY_DIR.exists() and str(ALPHAGEOMETRY_DIR) not in sys.path:
    sys.path.insert(0, str(ALPHAGEOMETRY_DIR))

ELAN_HOME = Path(
    os.environ.get("ELAN_HOME", str(Path.home() / ".elan"))
)
LEAN_BIN = Path(
    os.environ.get(
        "LEAN_BIN",
        str(ELAN_HOME / "bin" / ("lean.exe" if os.name == "nt" else "lean")),
    )
)
LAKE_BIN = Path(
    os.environ.get(
        "LAKE_BIN",
        str(ELAN_HOME / "bin" / ("lake.exe" if os.name == "nt" else "lake")),
    )
)
PYTHON_BIN = Path(sys.executable)
DEFAULT_GCP_PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", "")

mcp = FastMCP(
    "deepmind-math-ds",
    instructions=(
        "Unified DeepMind Math, Formal Verification, Graph Theory, and Data Science MCP Server. "
        "Provides AlphaGeometry DD+AR deductive closure, Lean 4 formal proof verification, "
        "Combinatorial & Graph solvers (OR-Tools CP-SAT, Z3, PySAT, CVXPY, igraph, rustworkx), "
        "BigQuery TimesFM 2.0 (AI.FORECAST), and FunSearch program evaluation."
    ),
)

_AG_CACHE = {"defs": None, "rules": None}


def _load_alphageometry():
    import problem as pr

    if _AG_CACHE["defs"] is None:
        _AG_CACHE["defs"] = pr.Definition.from_txt_file(
            str(ALPHAGEOMETRY_DIR / "defs.txt"), to_dict=True
        )
    if _AG_CACHE["rules"] is None:
        _AG_CACHE["rules"] = pr.Theorem.from_txt_file(
            str(ALPHAGEOMETRY_DIR / "rules.txt"), to_dict=True
        )
    return _AG_CACHE["defs"], _AG_CACHE["rules"]


def _format_ag_solution(g, p, ddar_mod, pt_mod) -> str:
    setup, aux, proof_steps, refs = ddar_mod.get_proof_steps(
        g, p.goal, merge_trivials=False
    )

    def nl_stmt(logical_statement):
        names = [a.name.upper() for a in logical_statement.args]
        names = [(n[0] + "_" + n[1:]) if len(n) > 1 else n for n in names]
        return pt_mod.pretty_nl(logical_statement.name, names)

    def step_str(proof_step, last_step: bool):
        premises, [conclusion] = proof_step
        premises_nl = " & ".join(
            [nl_stmt(prem) + f" [{refs[prem.hashed()]:02d}]" for prem in premises]
        )
        if not premises:
            premises_nl = "similarly"
        refs[conclusion.hashed()] = len(refs)
        conclusion_nl = nl_stmt(conclusion)
        if not last_step:
            conclusion_nl += f" [{refs[conclusion.hashed()]:02d}]"
        return f"{premises_nl} => {conclusion_nl}"

    r2name = {
        "r32": "(SSS)",
        "r33": "(SAS)",
        "r34": "(Similar Triangles)",
        "r35": "(Similar Triangles)",
        "r36": "(ASA)",
        "r37": "(ASA)",
        "r38": "(Similar Triangles)",
        "r39": "(Similar Triangles)",
        "r40": "(Congruent Triangles)",
        "a00": "(Distance chase)",
        "a01": "(Ratio chase)",
        "a02": "(Angle chase)",
    }

    lines = ["=== AlphaGeometry DD+AR Proof ===", "* From theorem premises:"]
    premises_nl = []
    for premises, [points] in setup:
        if not premises:
            continue
        premises_nl += [
            nl_stmt(prem) + f" [{refs[prem.hashed()]:02d}]" for prem in premises
        ]
    lines.extend(premises_nl)

    if aux:
        lines.append("\n* Auxiliary Constructions:")
        for premises, [points] in aux:
            for prem in premises:
                lines.append(nl_stmt(prem) + f" [{refs[prem.hashed()]:02d}]")

    lines.append("\n* Proof Steps:")
    for i, step in enumerate(proof_steps):
        _, [con] = step
        nl = step_str(step, last_step=(i == len(proof_steps) - 1))
        rule_name = r2name.get(con.rule_name, "")
        nl = nl.replace("=>", f"{rule_name} =>")
        lines.append(f"{i + 1:03d}. {nl}")

    return "\n".join(lines)


@mcp.tool()
def solve_alphageometry_ddar(
    problem_or_name: str,
    auxiliary_constructions: str = "",
    max_level: int = 1000,
    timeout: int = 120,
) -> dict:
    """
    Run DeepMind's symbolic AlphaGeometry DD+AR (Deductive Database + Algebraic Rules) engine.
    - `problem_or_name`: Either a benchmark problem name (e.g. 'imo_2000_p1', 'imo_2015_p4')
      from imo_ag_30.txt, or a full JGEX problem clause string containing '?' before the goal, e.g.:
      'a b c = triangle a b c; h = on_tline h b a c, on_tline h c a b ? perp a h b c'
    - `auxiliary_constructions`: Optional extra JGEX point constructions proposed by an LLM
      (e.g. 'x = midpoint x a b; y = on_line y c x') to insert before '?' in the problem string.
    """
    if not ALPHAGEOMETRY_DIR.exists():
        return {
            "status": "ERROR",
            "error": f"AlphaGeometry directory not found at {ALPHAGEOMETRY_DIR}. Set ALPHAGEOMETRY_DIR env var.",
        }

    t0 = time.time()
    old_cwd = os.getcwd()
    try:
        os.chdir(ALPHAGEOMETRY_DIR)
        import ddar
        import graph as gh
        import problem as pr
        import pretty as pt

        defs, rules = _load_alphageometry()

        if "?" not in problem_or_name:
            problems = pr.Problem.from_txt_file(
                str(ALPHAGEOMETRY_DIR / "imo_ag_30.txt"),
                to_dict=True,
                translate=False,
            )
            if problem_or_name not in problems:
                jgex_problems = pr.Problem.from_txt_file(
                    str(ALPHAGEOMETRY_DIR / "jgex_ag_231.txt"),
                    to_dict=True,
                    translate=False,
                )
                problems.update(jgex_problems)
            if problem_or_name not in problems:
                return {
                    "status": "error",
                    "error": f"Problem '{problem_or_name}' not found in imo_ag_30.txt or jgex_ag_231.txt, and no '?' goal separator was provided.",
                }
            prob_txt = problems[problem_or_name].txt()
        else:
            prob_txt = problem_or_name.strip()

        if auxiliary_constructions.strip():
            pre, goal = prob_txt.split("?", 1)
            aux_clean = auxiliary_constructions.strip().rstrip(";")
            prob_txt = f"{pre.strip()}; {aux_clean} ? {goal.strip()}"

        this_problem = pr.Problem.from_txt(prob_txt, translate=False)
        g, _ = gh.Graph.build_problem(this_problem, defs)
        ddar.solve(g, rules, this_problem, max_level=max_level, timeout=timeout)

        goal_args = g.names2nodes(this_problem.goal.args)
        solved = bool(g.check(this_problem.goal.name, goal_args))
        elapsed = round(time.time() - t0, 3)

        if solved:
            proof_text = _format_ag_solution(g, this_problem, ddar, pt)
            return {
                "status": "SOLVED",
                "elapsed_sec": elapsed,
                "problem_clause": prob_txt,
                "proof": proof_text,
            }
        else:
            return {
                "status": "SATURATED_UNSOLVED",
                "elapsed_sec": elapsed,
                "problem_clause": prob_txt,
                "hint": "DD+AR saturated without reaching the goal. Propose an auxiliary point construction in `auxiliary_constructions` and re-run.",
            }
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}
    finally:
        os.chdir(old_cwd)


@mcp.tool()
def verify_lean4(lean_code: str, timeout: int = 60) -> dict:
    """
    Verify a formal mathematical proof or tactic script using Lean 4.
    Returns whether the proof compiled cleanly without `sorry` or errors.
    """
    if not LEAN_BIN.exists():
        return {"status": "ERROR", "error": f"Lean 4 binary not found at {LEAN_BIN}"}

    t0 = time.time()
    env = os.environ.copy()
    env["ELAN_HOME"] = str(ELAN_HOME)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".lean", delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(lean_code)
        tmp_path = tmp.name

    try:
        proc = subprocess.run(
            [str(LEAN_BIN), tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        stdout = proc.stdout.strip()
        stderr = proc.stderr.strip()
        output = "\n".join(filter(None, [stdout, stderr]))
        has_sorry = "declaration uses 'sorry'" in output or "sorry" in lean_code
        valid = proc.returncode == 0 and not has_sorry
        return {
            "status": "VALID_PROOF"
            if valid
            else ("VALID_WITH_SORRY" if proc.returncode == 0 else "PROOF_FAILED"),
            "exit_code": proc.returncode,
            "has_sorry": has_sorry,
            "elapsed_sec": round(time.time() - t0, 3),
            "messages": output,
        }
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "timeout_sec": timeout}
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@mcp.tool()
def solve_combinatorics_and_graphs(python_code: str, timeout: int = 120) -> dict:
    """
    Execute combinatorial optimization, SAT/SMT, SDP, graph theory, or data science Python scripts
    with pre-installed:
    - Solvers: `ortools` (CP-SAT), `z3` (Z3 SMT), `pysat` (PySAT), `cvxpy` (Clarabel/SCS/OSQP/HiGHS)
    - Graphs: `igraph`, `rustworkx`, `networkx`, `torch_geometric`
    - Math/DS: `sympy`, `numpy`, `scipy`, `polars`, `pandas`, `statsmodels`, `lightgbm`, `xgboost`, `catboost`, `jax`, `flax`, `optax`
    """
    t0 = time.time()
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(python_code)
        tmp_path = tmp.name

    try:
        proc = subprocess.run(
            [str(PYTHON_BIN), tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return {
            "status": "SUCCESS" if proc.returncode == 0 else "ERROR",
            "exit_code": proc.returncode,
            "elapsed_sec": round(time.time() - t0, 3),
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "timeout_sec": timeout}
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@mcp.tool()
def run_funsearch_eval(
    candidate_function_code: str,
    evaluator_harness_code: str,
    timeout: int = 30,
) -> dict:
    """
    FunSearch evolutionary evaluator: combines a candidate priority/construction function
    with an evaluation harness and runs it in an isolated sandbox subprocess with strict timeout.
    """
    combined = (
        f"# --- CANDIDATE FUNCTION ---\n{candidate_function_code}\n\n"
        f"# --- EVALUATOR HARNESS ---\n{evaluator_harness_code}\n"
    )
    return solve_combinatorics_and_graphs(combined, timeout=timeout)


@mcp.tool()
def forecast_timesfm_bigquery(
    source_sql_or_table: str,
    timestamp_col: str,
    data_col: str,
    horizon: int = 30,
    id_cols: Optional[list[str]] = None,
    confidence_level: float = 0.95,
    project_id: str = "",
) -> dict:
    """
    Run Google Research's TimesFM 2.0 foundation time-series model zero-shot via BigQuery `AI.FORECAST`.
    - `source_sql_or_table`: Either a fully-qualified table name (`project.dataset.table`) or a `(SELECT ...)` subquery.
    - `timestamp_col`: Name of the TIMESTAMP/DATE/DATETIME column.
    - `data_col`: Name of the numeric column to forecast.
    - `horizon`: Number of future time steps to forecast.
    - `id_cols`: Optional list of series identifier columns for multi-series forecasting.
    """
    try:
        from google.cloud import bigquery

        active_project = project_id or DEFAULT_GCP_PROJECT or None
        client = bigquery.Client(project=active_project)
        src = source_sql_or_table.strip()
        if not src.upper().startswith("SELECT") and not src.startswith("("):
            table_expr = f"TABLE `{src.strip('`')}`"
        else:
            table_expr = f"({src.lstrip('(').rstrip(')')})"

        id_clause = ""
        if id_cols:
            quoted_ids = ", ".join(f"'{c}'" for c in id_cols)
            id_clause = f",\n  id_cols => [{quoted_ids}]"

        sql = f"""
SELECT *
FROM AI.FORECAST(
  {table_expr},
  data_col => '{data_col}',
  timestamp_col => '{timestamp_col}',
  model => 'TimesFM 2.0',
  horizon => {int(horizon)},
  confidence_level => {float(confidence_level)}{id_clause}
)
"""
        job = client.query(sql)
        rows = [dict(row.items()) for row in job.result()]
        return {
            "status": "SUCCESS",
            "project": client.project,
            "row_count": len(rows),
            "query": sql.strip(),
            "forecasts": rows[:200],
        }
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}


@mcp.tool()
def search_google_developer_knowledge(
    query: str,
    page_size: int = 5,
    project_id: str = "",
) -> dict:
    """
    Search official Google Developer Knowledge documentation across 20 Google domains
    (antigravity.google, ai.google.dev, adk.dev, cloud.google.com, developer.android.com,
    firebase.google.com, docs.flutter.dev, genkit.dev, geminicli.com, go.dev, web.dev, tensorflow.org)
    using the Google Developer Knowledge API (developerknowledge.googleapis.com).
    """
    try:
        import google.auth
        import google.auth.transport.requests
        import requests

        quota_project = (
            project_id
            or os.environ.get("GOOGLE_CLOUD_QUOTA_PROJECT")
            or DEFAULT_GCP_PROJECT
            or None
        )
        creds, default_proj = google.auth.default(
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
            quota_project_id=quota_project,
        )
        auth_req = google.auth.transport.requests.Request()
        creds.refresh(auth_req)

        headers = {
            "Authorization": f"Bearer {creds.token}",
            "Content-Type": "application/json",
        }
        active_quota = quota_project or default_proj
        if active_quota:
            headers["x-goog-user-project"] = active_quota

        resp = requests.get(
            "https://developerknowledge.googleapis.com/v1alpha/documents:searchDocumentChunks",
            params={"query": query, "pageSize": page_size},
            headers=headers,
            timeout=30,
        )
        resp.raise_for_status()
        return {"status": "SUCCESS", "results": resp.json()}
    except Exception as e:
        return {"status": "ERROR", "error": str(e)}


if __name__ == "__main__":
    mcp.run()
