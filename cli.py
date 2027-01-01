import json
import typer
from evalforge.db import init_db
from evalforge.dataset import ensure_datasets_seeded
from evalforge.runner import run_evaluation
from evalforge.diff import diff_runs
from evalforge.gate import evaluate_gate

app = typer.Typer(help="EvalForge CLI — LLM evaluation, regression diff, and CI eval gate")


@app.command("run")
def cmd_run(
    dataset: str = typer.Option("golden_core", "--dataset", "-d"),
    model: str = typer.Option(None, "--model", "-m"),
    prompt_name: str = typer.Option("default", "--prompt", "-p"),
    system_prompt: str = typer.Option(None, "--system-prompt"),
    limit: int = typer.Option(None, "--limit"),
    baseline: bool = typer.Option(False, "--baseline"),
    use_judge: bool = typer.Option(True, "--judge/--no-judge"),
    use_ragas: bool = typer.Option(True, "--ragas/--no-ragas"),
    sleep: float = typer.Option(2.0, "--sleep"),
):
    init_db()
    ensure_datasets_seeded()
    summary = run_evaluation(
        dataset_name=dataset,
        target_model=model,
        prompt_name=prompt_name,
        system_prompt=system_prompt,
        is_baseline=baseline,
        limit=limit,
        use_judge=use_judge,
        use_ragas=use_ragas,
        sleep_between_cases=sleep,
    )
    typer.echo(json.dumps(summary, indent=2))


@app.command("diff")
def cmd_diff(
    baseline_run: str = typer.Option(..., "--baseline-run"),
    candidate_run: str = typer.Option(..., "--candidate-run"),
):
    init_db()
    result = diff_runs(baseline_run, candidate_run)
    typer.echo(json.dumps(result, indent=2))


@app.command("gate")
def cmd_gate(
    candidate_run: str = typer.Option(..., "--candidate-run"),
    baseline_run: str = typer.Option(None, "--baseline-run"),
    policy: str = typer.Option("default", "--policy"),
):
    init_db()
    result = evaluate_gate(candidate_run, baseline_run_id=baseline_run, policy_name=policy)
    typer.echo(json.dumps(result, indent=2))
    raise typer.Exit(code=result["exit_code"])


@app.command("compare")
def cmd_compare(
    dataset: str = typer.Option("golden_core", "--dataset", "-d"),
    model: str = typer.Option(None, "--model", "-m"),
    baseline_run: str = typer.Option(..., "--baseline-run"),
    prompt_name: str = typer.Option("candidate", "--prompt", "-p"),
    system_prompt: str = typer.Option(None, "--system-prompt"),
    limit: int = typer.Option(None, "--limit"),
    sleep: float = typer.Option(2.0, "--sleep"),
):
    init_db()
    cand = run_evaluation(
        dataset_name=dataset,
        target_model=model,
        prompt_name=prompt_name,
        system_prompt=system_prompt,
        is_baseline=False,
        limit=limit,
        use_judge=True,
        use_ragas=True,
        sleep_between_cases=sleep,
    )
    typer.echo("CANDIDATE RUN:")
    typer.echo(json.dumps(cand, indent=2))

    gate_res = evaluate_gate(cand["run_id"], baseline_run_id=baseline_run)
    typer.echo("\nGATE RESULT:")
    typer.echo(json.dumps(gate_res, indent=2))
    raise typer.Exit(code=gate_res["exit_code"])


if __name__ == "__main__":
    app()