from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import typer

from newsdigest.config import apply_environment_overrides, load_app_config, load_runtime_settings, load_sources
from newsdigest.logging_config import configure_logging
from newsdigest.pipeline import run_pipeline
from newsdigest.scheduler import should_send_now
from newsdigest.secrets import validate_runtime_secrets
from newsdigest.source_health import check_source_health

app = typer.Typer(help="Generate and send an automated morning news briefing.")


def _existing_path(preferred: Path, fallback: Path) -> Path:
    if preferred.exists():
        return preferred
    if fallback.exists():
        return fallback
    return preferred


def _load(config_path: Path, sources_path: Path, env_file: Path | None):
    config_path = _existing_path(config_path, Path("config.example.yaml"))
    sources_path = _existing_path(sources_path, Path("sources.example.yaml"))
    runtime = load_runtime_settings(env_file)
    config = apply_environment_overrides(load_app_config(config_path), runtime)
    sources = load_sources(sources_path)
    return config_path, sources_path, config, sources, runtime


@app.command()
def run(
    config_path: Path = typer.Option(Path("config.yaml"), "--config", "-c", help="Path to config YAML."),
    sources_path: Path = typer.Option(Path("sources.yaml"), "--sources", "-s", help="Path to sources YAML."),
    env_file: Path | None = typer.Option(Path(".env"), "--env-file", help="Path to local .env file."),
    send: bool = typer.Option(True, "--send/--no-send", help="Send email after rendering."),
    force: bool = typer.Option(False, "--force", help="Bypass scheduled send-window checks."),
    respect_window: bool = typer.Option(True, "--respect-window/--no-respect-window", help="Apply scheduler guard."),
    output_dir: Path | None = typer.Option(None, "--output-dir", help="Override artifact output directory."),
) -> None:
    """Run the complete briefing pipeline."""
    config_path, sources_path, config, sources, runtime = _load(config_path, sources_path, env_file)
    configure_logging(runtime.log_level)

    if respect_window and send:
        decision = should_send_now(
            settings=runtime,
            timezone_name=config.digest.timezone,
            send_hour=config.digest.send_hour,
            force=force,
        )
        typer.echo(decision.reason)
        if not decision.should_send:
            raise typer.Exit(code=0)

    issues = validate_runtime_secrets(config, runtime, send=send)
    if issues:
        for issue in issues:
            typer.echo(f"Configuration error: {issue}", err=True)
        raise typer.Exit(code=2)

    result, send_result = asyncio.run(
        run_pipeline(
            config=config,
            sources_file=sources,
            runtime=runtime,
            project_root=config_path.parent.resolve(),
            send=send,
            output_dir_override=output_dir,
        )
    )

    typer.echo(f"Generated {len(result.stories)} stories from {result.article_count} articles.")
    typer.echo(f"HTML: {result.html_path}")
    if result.pdf_path:
        typer.echo(f"PDF: {result.pdf_path}")
    if send_result:
        typer.echo(send_result.message)
    typer.echo(f"Sources file: {sources_path}")


@app.command("check-window")
def check_window(
    config_path: Path = typer.Option(Path("config.yaml"), "--config", "-c"),
    env_file: Path | None = typer.Option(Path(".env"), "--env-file"),
    force: bool = typer.Option(False, "--force"),
) -> None:
    """Show whether a scheduled run would send right now."""
    _, _, config, _, runtime = _load(config_path, Path("sources.yaml"), env_file)
    decision = should_send_now(
        settings=runtime,
        timezone_name=config.digest.timezone,
        send_hour=config.digest.send_hour,
        force=force,
    )
    typer.echo(f"{decision.local_time:%Y-%m-%d %H:%M:%S %Z}: {decision.reason}")
    raise typer.Exit(code=0 if decision.should_send else 1)


@app.command("validate-config")
def validate_config(
    config_path: Path = typer.Option(Path("config.yaml"), "--config", "-c"),
    sources_path: Path = typer.Option(Path("sources.yaml"), "--sources", "-s"),
    env_file: Path | None = typer.Option(Path(".env"), "--env-file"),
) -> None:
    """Validate YAML config and required delivery secrets."""
    config_path, sources_path, config, sources, runtime = _load(config_path, sources_path, env_file)
    issues = validate_runtime_secrets(config, runtime, send=config.email.provider != "console")
    if issues:
        for issue in issues:
            typer.echo(f"Configuration error: {issue}", err=True)
        raise typer.Exit(code=2)
    typer.echo(f"Config OK: {config_path}")
    typer.echo(f"Enabled sources: {len(sources.enabled_sources)} from {sources_path}")


@app.command("list-sources")
def list_sources(
    sources_path: Path = typer.Option(Path("sources.yaml"), "--sources", "-s"),
) -> None:
    """Print configured sources."""
    sources_path = _existing_path(sources_path, Path("sources.example.yaml"))
    sources = load_sources(sources_path)
    for source in sources.sources:
        state = "enabled" if source.enabled else "disabled"
        typer.echo(f"{source.name} [{source.kind}] {state}")


@app.command("health")
def health(
    sources_path: Path = typer.Option(Path("sources.yaml"), "--sources", "-s"),
    timeout_seconds: float = typer.Option(12.0, "--timeout"),
) -> None:
    """Check whether configured source endpoints are reachable."""
    sources_path = _existing_path(sources_path, Path("sources.example.yaml"))
    sources = load_sources(sources_path)

    async def _run() -> list:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            return await asyncio.gather(*(check_source_health(client, source) for source in sources.sources))

    results = asyncio.run(_run())
    failed = False
    for result in results:
        marker = "OK" if result.ok else "FAIL"
        typer.echo(f"{marker} {result.name}: {result.message}")
        failed = failed or not result.ok
    raise typer.Exit(code=1 if failed else 0)


if __name__ == "__main__":
    app()

