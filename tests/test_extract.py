import pytest

from campaign_roi import config, extract


def test_checksum_mismatch_is_refused(tmp_path):
    fake = tmp_path / "hillstrom.csv.gz"
    fake.write_bytes(b"not the real file")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        extract.download(dest=fake)


def test_pinned_hashes_look_valid():
    assert len(config.SOURCE_SHA256) == 64
    assert len(config.SOURCE_MD5) == 32
