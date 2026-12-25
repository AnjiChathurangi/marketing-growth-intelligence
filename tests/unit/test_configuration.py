"""Unit tests for project configuration."""

from pathlib import Path

from datetime import date

import pytest

from config import paths

from config import settings


def test_project_root_exists():

    assert paths.PROJECT_ROOT.is_dir()


def test_project_root_type():

    assert isinstance(
        paths.PROJECT_ROOT,
        Path
    )


def test_data_directory_path():

    assert paths.DATA_DIR == (
        paths.PROJECT_ROOT / "data"
    )


def test_database_directory_exists():

    assert paths.DATABASE_DIR.is_dir()


def test_environment_template_exists():

    assert (
        paths.PROJECT_ROOT / ".env.example"
    ).is_file()


def test_company_name():

    assert settings.COMPANY_NAME.strip()


def test_random_seed():

    assert isinstance(
        settings.RANDOM_SEED,
        int
    )

    assert settings.RANDOM_SEED >= 0


def test_simulation_dates():

    assert isinstance(
        settings.DATA_START_DATE,
        date
    )

    assert isinstance(
        settings.DATA_END_DATE,
        date
    )

    assert (
        settings.DATA_START_DATE
        <= settings.DATA_END_DATE
    )


def test_postgres_port():

    assert 1 <= settings.POSTGRES_PORT <= 65535


def test_database_name():

    assert settings.POSTGRES_DATABASE.strip()


def test_configuration_validation():

    settings.validate_settings()


def test_invalid_date_range(monkeypatch):

    monkeypatch.setattr(
        settings,
        "DATA_START_DATE",
        date(2026, 1, 1)
    )

    monkeypatch.setattr(
        settings,
        "DATA_END_DATE",
        date(2025, 1, 1)
    )

    with pytest.raises(
        ValueError,
        match="Start date"
    ):

        settings.validate_settings()


def test_invalid_database_port(monkeypatch):

    monkeypatch.setattr(
        settings,
        "POSTGRES_PORT",
        70000
    )

    with pytest.raises(
        ValueError,
        match="Invalid PostgreSQL port"
    ):

        settings.validate_settings()


def test_negative_random_seed(monkeypatch):

    monkeypatch.setattr(
        settings,
        "RANDOM_SEED",
        -1
    )

    with pytest.raises(
        ValueError,
        match="Random seed"
    ):

        settings.validate_settings()