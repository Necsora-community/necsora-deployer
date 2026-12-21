from pathlib import Path

import pytest
import yaml

from necsora_deployer.cli import main

GYM = Path(__file__).parent / "fixtures" / "gym"


@pytest.fixture
def compose(tmp_path):
    out = tmp_path / "out"
    code = main([str(GYM / "application.yaml"), "--components", str(GYM / "components"),
                 "-o", str(out)])
    assert code == 0
    return yaml.safe_load((out / "docker-compose.yaml").read_text()), out


def test_one_service_per_component_and_resource(compose):
    doc, _ = compose
    assert set(doc["services"]) == {"db", "bus", "mail", "identity", "notifications", "gym-manager"}


def test_resource_urls_and_config(compose):
    env = compose[0]["services"]["notifications"]["environment"]
    assert env["DB_URL"] == "postgresql://app:app@db:5432/app"
    assert env["BUS_URL"] == "nats://bus:4222"
    assert env["MAIL_URL"] == "smtp://mail:1025"
    assert env["NOTIFICATIONS_DEFAULT_SENDER"] == "info@palestre.example"
    assert env["AUTH_MODE"] == "none"


def test_secret_comes_from_the_environment_not_the_file(compose):
    doc, out = compose
    assert doc["services"]["identity"]["environment"]["IDENTITY_SIGNING_KEY"].startswith("${IDENTITY_SIGNING_KEY:?")
    assert "IDENTITY_SIGNING_KEY=" in (out / ".env.example").read_text()


def test_only_routed_components_are_published(compose):
    services = compose[0]["services"]
    assert services["identity"]["ports"] == ["8080:8080"]
    assert services["gym-manager"]["ports"] == ["8081:8080"]
    assert "ports" not in services["notifications"]


def test_startup_order(compose):
    services = compose[0]["services"]
    assert services["identity"]["depends_on"]["db"] == {"condition": "service_healthy"}
    assert services["gym-manager"]["depends_on"]["identity"] == {"condition": "service_started"}


def test_invalid_application_is_not_generated(tmp_path, capsys):
    doc = yaml.safe_load((GYM / "application.yaml").read_text())
    doc["components"] = [c for c in doc["components"] if c["name"] != "identity"]
    app = tmp_path / "application.yaml"
    app.write_text(yaml.safe_dump(doc))
    (tmp_path / "gym-manager").symlink_to(GYM / "gym-manager")
    code = main([str(app), "--components", str(GYM / "components"), "-o", str(tmp_path / "o")])
    assert code == 1
    assert "requires component 'identity'" in capsys.readouterr().err
    assert not (tmp_path / "o").exists()


def test_unsupported_resource_is_reported(tmp_path, capsys):
    doc = yaml.safe_load((GYM / "application.yaml").read_text())
    doc["resources"].append({"name": "model", "type": "llm"})
    app = tmp_path / "application.yaml"
    app.write_text(yaml.safe_dump(doc))
    (tmp_path / "gym-manager").symlink_to(GYM / "gym-manager")
    code = main([str(app), "--components", str(GYM / "components"), "-o", str(tmp_path / "o")])
    assert code == 1
    assert "llm" in capsys.readouterr().err
