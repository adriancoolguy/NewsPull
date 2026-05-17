from pathlib import Path

import pytest

from newsdigest.config import RuntimeSettings
from newsdigest.models import AppConfig, DigestOptions, EmailOptions, SourceConfig, SourceKind, SourcesFile
from newsdigest.pipeline import run_pipeline


@pytest.mark.asyncio
async def test_pipeline_runs_without_network_for_limited_manual_url(tmp_path: Path) -> None:
    config = AppConfig(
        digest=DigestOptions(
            output_dir=str(tmp_path / "artifacts"),
            storage_path=str(tmp_path / "newsdigest.sqlite"),
            manual_urls_path=str(tmp_path / "manual_urls.txt"),
            max_stories=3,
        ),
        email=EmailOptions(provider="console"),
        interests=["analysis"],
    )
    sources = SourcesFile(
        sources=[
            SourceConfig(
                name="Manual",
                kind=SourceKind.MANUAL_URLS,
                urls=["https://example.com/analysis?utm_source=test"],
                tags=["analysis"],
                limited_access_default=True,
            )
        ]
    )

    result, send_result = await run_pipeline(
        config=config,
        sources_file=sources,
        runtime=RuntimeSettings(),
        project_root=tmp_path,
        send=False,
    )

    assert send_result is None
    assert result.article_count == 1
    assert len(result.stories) == 1
    assert Path(result.html_path).exists()
    assert Path(config.digest.storage_path).exists()

