from app.config import Settings


def make_settings(url: str) -> Settings:
    return Settings(database_url=url, secret_key="test")


def test_hosted_url_gets_psycopg_driver():
    url = "postgresql://user:pw@host:5432/db"
    assert make_settings(url).database_url == "postgresql+psycopg://user:pw@host:5432/db"
    assert make_settings("postgres://u@h/d").database_url == "postgresql+psycopg://u@h/d"


def test_url_with_driver_is_kept():
    url = "postgresql+psycopg://car_rental:car_rental@localhost:5432/car_rental"
    assert make_settings(url).database_url == url
