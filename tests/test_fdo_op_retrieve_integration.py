import pytest
from rdflib import URIRef
from nanopub.fdo.retrieve import (
    resolve_id,
    retrieve_record_from_id,
    retrieve_content_from_id,
    resolve_handle_metadata,
)

HANDLE_IRI = "https://hdl.handle.net/21.T11966/82045bd97a0acce88378"
HANDLE_PID = "21.T11975/7fcfec59-f27e-45a7-a9d1-8c9e0c64b064"
FDO_NANOPUB_IRI = "https://w3id.org/np/RAsSeIyT03LnZt3QvtwUqIHSCJHWW1YeLkyu66Lg4FeBk/nanodash-readme"
HANDLE_PID_WITH_MULTIPLE_DATAREFS = '21.T11975/1686b432-dd80-4ec8-b8d7-be7fe1d06318'

# These tests resolve FDOs against live services: the Nanopub Query servers and
# the handle system (hdl.handle.net). Both return transient errors from time to
# time - a query that comes back empty makes resolve_id() fall back to the
# handle API, which then answers e.g. 520 - and that is not a defect in the code
# under test. Rerun such a failure a couple of times before believing it.
retry_on_transient_network_error = pytest.mark.flaky(max_runs=3)


@retry_on_transient_network_error
@pytest.mark.network
def test_resolve_id_with_handle():
    record = resolve_id(HANDLE_PID)
    assert record.get_profile() is not None
    assert isinstance(record.get_data_ref(), URIRef)


@retry_on_transient_network_error
@pytest.mark.network
def test_resolve_id_with_handle_multiple_datarefs():
    """A handle record listing several files yields one reference per file."""
    record = resolve_id(HANDLE_PID_WITH_MULTIPLE_DATAREFS)
    assert len(record.get_data_ref()) == 3


@retry_on_transient_network_error
@pytest.mark.network
def test_retrieve_record_from_id():
    record = retrieve_record_from_id(HANDLE_PID)
    assert record.get_profile() is not None


@retry_on_transient_network_error
@pytest.mark.network
def test_retrieve_content_from_fdo_nanopub_id():
    content = retrieve_content_from_id(FDO_NANOPUB_IRI)
    assert isinstance(content, bytes)
    assert b"nanodash" in content


@retry_on_transient_network_error
@pytest.mark.network
def test_resolve_handle_metadata():
    result = resolve_handle_metadata(HANDLE_PID)
    assert "values" in result
