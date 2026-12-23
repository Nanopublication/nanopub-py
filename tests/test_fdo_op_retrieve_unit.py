from unittest.mock import patch, MagicMock
from rdflib import Graph, URIRef
import pytest
from nanopub import Nanopub
from nanopub.fdo.fdo_record import FdoRecord
from nanopub.fdo.retrieve import NanopubConf
from nanopub.fdo.retrieve import (
    resolve_id,
    retrieve_record_from_id,
    retrieve_content_from_id,
    resolve_handle_metadata,
    get_fdo_uri_from_fdo_record,
    resolve_in_nanopub_network
)
from tests.conftest import testsuite_conf

FDO_WITH_DATA_REF_ARTIFACT_CODE = "RA1KlMiWjiJtQiU2R6twcLtvZv93KOqJGoXuk-HjkgiNE"
NANODASH_README_URL = URIRef(
    "https://raw.githubusercontent.com/knowledgepixels/nanodash/refs/heads/master/README.md"
)

@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network")
def test_resolve_id_via_nanopub_network(mock_resolve):
    fake_np = MagicMock()
    fake_np.assertion = Graph()
    mock_resolve.return_value = fake_np

    record = resolve_id("some-iri")
    assert record is not None


@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network", return_value=None)
@patch("nanopub.fdo.retrieve.FdoNanopub.handle_to_nanopub")
def test_resolve_id_with_handle(mock_handle, mock_resolve):
    fake_np = MagicMock()
    fake_np.assertion = Graph()
    mock_handle.return_value = fake_np

    record = resolve_id("21.T11966/abc")
    assert record is not None


@patch("nanopub.fdo.retrieve.FdoNanopub.handle_to_nanopub")
def test_retrieve_record_from_id(mock_handle):
    fake_np = MagicMock()
    fake_np.assertion = Graph()
    mock_handle.return_value = fake_np

    record = retrieve_record_from_id("21.T11966/abc")
    assert record is not None


@patch("nanopub.fdo.retrieve.get_session")
@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network")
def test_retrieve_content_from_id(mock_resolve, mock_get_session, testsuite):
    """The file an FDO nanopub refers to is downloaded and returned."""
    fdo_nanopub = Nanopub(
        conf=testsuite_conf,
        rdf=testsuite.get_by_artifact_code(FDO_WITH_DATA_REF_ARTIFACT_CODE).path,
    )
    mock_resolve.return_value = fdo_nanopub
    mock_get = mock_get_session.return_value.get
    mock_get.return_value.content = b"fake content"

    assert FdoRecord(assertion=fdo_nanopub.assertion).get_data_ref() == NANODASH_README_URL

    content = retrieve_content_from_id(FDO_WITH_DATA_REF_ARTIFACT_CODE)

    mock_get.assert_called_once_with(str(NANODASH_README_URL))
    assert content == b"fake content"


@patch("nanopub.fdo.retrieve.get_session")
@patch("nanopub.fdo.retrieve.resolve_id")
def test_retrieve_content_from_id_multiple_datarefs(mock_resolve_id, mock_get_session, tmp_path):
    """Every file an FDO refers to is downloaded and returned, in order."""
    contents_by_file_name = {"first.txt": b"first", "second.txt": b"second", "third.txt": b"third"}
    record = FdoRecord(profile_uri="https://example.org/profile")
    for file_name, content in contents_by_file_name.items():
        (tmp_path / file_name).write_bytes(content)
        record.set_data_ref(f"https://example.org/{file_name}")

    def respond_with_local_file(url):
        """Answer a request for a URL with the local file of the same name."""
        return MagicMock(content=(tmp_path / url.rsplit("/", 1)[-1]).read_bytes())

    mock_resolve_id.return_value = record
    mock_get_session.return_value.get.side_effect = respond_with_local_file

    assert retrieve_content_from_id("21.T11966/fake") == list(contents_by_file_name.values())


@patch("nanopub.fdo.retrieve.get_session")
def test_resolve_handle_metadata(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {"values": []}
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value.get.return_value = mock_response

    result = resolve_handle_metadata("21.T11966/abc")
    assert isinstance(result, dict)


def test_get_fdo_uri_from_fdo_record_returns_subject():
    g = Graph()
    uri = "https://example.org/fdo"
    g.add((URIRef(uri), URIRef("http://www.w3.org/1999/02/22-rdf-syntax-ns#type"), URIRef("https://w3id.org/fdo#FAIRDigitalObject")))
    result = get_fdo_uri_from_fdo_record(g)
    assert str(result) == uri

@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network", return_value=None)
@patch("nanopub.fdo.retrieve.FdoNanopub.handle_to_nanopub")
def test_resolve_id_with_hdl_prefix(mock_handle, mock_resolve):
    fake_np = MagicMock()
    fake_np.assertion = Graph()
    mock_handle.return_value = fake_np
    record = resolve_id("https://hdl.handle.net/21.T11966/test")
    assert isinstance(record, FdoRecord)
    mock_handle.assert_called_with("21.T11966/test")


@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network", return_value=None)
@patch("nanopub.fdo.retrieve.FdoNanopub.handle_to_nanopub")
def test_resolve_id_with_doi_prefix(mock_handle, mock_resolve):
    fake_np = MagicMock()
    fake_np.assertion = Graph()
    mock_handle.return_value = fake_np
    record = resolve_id("https://doi.org/10.3535/ZJX-6N5-A5C")
    assert isinstance(record, FdoRecord)
    mock_handle.assert_called_with("10.3535/ZJX-6N5-A5C")


@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network", return_value=None)
@patch("nanopub.fdo.retrieve.looks_like_handle", return_value=False)
def test_resolve_id_not_found(mock_looks_like_handle, mock_resolve):
    with pytest.raises(ValueError):
        resolve_id("nonexistent")


@patch("nanopub.fdo.retrieve.resolve_in_nanopub_network", side_effect=RuntimeError("boom"))
def test_resolve_id_exception_path(mock_resolve):
    with pytest.raises(ValueError) as excinfo:
        resolve_id("broken-id")
    assert "Could not resolve FDO" in str(excinfo.value)


@patch("nanopub.fdo.retrieve.Nanopub")
def test_resolve_in_nanopub_network_test_server_mode(mock_np):
    conf = NanopubConf(use_test_server=True)
    mock_np.return_value = "np-instance"
    result = resolve_in_nanopub_network("some-iri", conf=conf)
    assert result == "np-instance"
    mock_np.assert_called_once()


@patch("nanopub.fdo.retrieve.NanopubClient._query_api_parsed", return_value=None)
def test_resolve_in_nanopub_network_no_data(mock_query):
    result = resolve_in_nanopub_network("id")
    assert result is None


@patch("nanopub.fdo.retrieve.get_session")
@patch("nanopub.fdo.retrieve.resolve_id")
def test_retrieve_content_from_id_list_case(mock_resolve_id, mock_get):
    mock_record = MagicMock()
    mock_record.get_data_ref.return_value = [
        URIRef("https://example.org/file1"),
        URIRef("https://example.org/file2"),
    ]
    mock_resolve_id.return_value = mock_record
    mock_resp = MagicMock(content=b"abc", raise_for_status=lambda: None)
    mock_get.return_value.get.return_value = mock_resp
    content_list = retrieve_content_from_id("some-id")
    assert content_list == [b"abc", b"abc"]


@patch("nanopub.fdo.retrieve.resolve_id")
def test_retrieve_content_from_id_no_data_ref(mock_resolve_id):
    mock_record = MagicMock()
    mock_record.get_data_ref.return_value = None
    mock_resolve_id.return_value = mock_record
    with pytest.raises(ValueError):
        retrieve_content_from_id("id")


@patch("nanopub.fdo.retrieve.resolve_id")
def test_retrieve_content_from_id_unexpected_type(mock_resolve_id):
    mock_record = MagicMock()
    mock_record.get_data_ref.return_value = 12345
    mock_resolve_id.return_value = mock_record
    with pytest.raises(TypeError):
        retrieve_content_from_id("id")


def test_get_fdo_uri_from_fdo_record_fallback_subjects():
    g = Graph()
    uri = URIRef("https://example.org/other")
    g.add((uri, URIRef("p"), URIRef("o")))
    assert get_fdo_uri_from_fdo_record(g) == uri


def test_get_fdo_uri_from_fdo_record_none_case():
    g = Graph()
    assert get_fdo_uri_from_fdo_record(g) is None
