import pytest

from approved_use.bank.activity import activity
from approved_use.cli import TODAY
from approved_use.memos import load
from approved_use.readers import SavedReader
from approved_use.service import ApprovedUse


@pytest.fixture(scope="session")
def events():
    return activity()


@pytest.fixture
def service(events):
    return ApprovedUse(load(), events, SavedReader(), TODAY)
