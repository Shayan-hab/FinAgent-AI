"""Settings safety tests."""

from app.core.config import Settings
from app.core.enums import TransactionChannel, UserRole


def test_str_auto_submit_forced_false() -> None:
    settings = Settings(str_auto_submit=True)
    assert settings.str_auto_submit is False


def test_pakistan_channels_include_raast_and_ibft() -> None:
    assert TransactionChannel.RAAST_P2P.value == "raast_p2p"
    assert TransactionChannel.IBFT.value == "ibft"
    assert UserRole.FRAUD_ANALYST.value == "fraud_analyst"


def test_default_currency_pkr() -> None:
    settings = Settings()
    assert settings.default_currency == "PKR"
