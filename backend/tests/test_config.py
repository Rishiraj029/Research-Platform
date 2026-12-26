from pathlib import Path

from app.config import Settings


def test_settings_read_dotenv_from_repository_root() -> None:
    expected_path = Path(__file__).resolve().parents[2] / ".env"

    assert Settings.model_config["env_file"] == expected_path


def test_settings_can_load_semantic_scholar_key_from_env_file(tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "SEMANTIC_SCHOLAR_API_KEY=test-key\nSEMANTIC_SCHOLAR_REQUEST_DELAY_SECONDS=2.5\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.semantic_scholar_api_key == "test-key"
    assert settings.semantic_scholar_request_delay_seconds == 2.5
