import io
import zipfile

import pytest

from retrosheetpy import Cache, Product, SeasonNotFoundError, resolve


def decade_zip() -> bytes:
    """A tiny stand-in for 2010seve.zip: two seasons, two teams, rosters, plus a nested trap."""
    files = {
        "TEAM2010": b"ANA,A,Los Angeles,Angels\n",
        "TEAM2011": b"ANA,A,Los Angeles,Angels\n",
        "2010ANA.EVA": b"id,ANA201004050\n",
        "2010ARI.EVN": b"id,ARI201004050\n",
        "2011ANA.EVA": b"id,ANA201104050\n",
        "ANA2010.ROS": b"abc,A,B,R,R,ANA,x\n",
        "ANA2011.ROS": b"abc,A,B,R,R,ANA,x\n",
        "sub/2010XXX.EVA": b"nested",
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


class Fake:
    def __init__(self):
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        return decade_zip()


@pytest.fixture
def fake():
    return Fake()


@pytest.fixture
def cache(tmp_path, fake):
    return Cache(tmp_path / "home", fetch=fake)


def test_season_unpacks_only_that_year(cache):
    s = cache.season(2010)
    assert s.event_files() == ["2010ANA.EVA", "2010ARI.EVN"]
    assert s.team_file == b"ANA,A,Los Angeles,Angels\n"
    assert s.read("ANA2010.ROS") is not None
    assert s.read("ANA2011.ROS") is None  # another season's roster is not unpacked
    assert not (s.path / "sub").exists()  # nested members are ignored


def test_second_call_does_not_download_again(cache, fake):
    cache.season(2010)
    cache.season(2010)
    assert len(fake.calls) == 1


def test_other_season_in_same_decade_reuses_the_zip(cache, fake):
    cache.season(2010)
    cache.season(2011)
    assert len(fake.calls) == 1
    assert cache.seasons() == [2010, 2011]


def test_refresh_downloads_again(cache, fake):
    cache.season(2010)
    cache.season(2010, refresh=True)
    assert len(fake.calls) == 2


def test_missing_season_raises_and_leaves_nothing(cache):
    with pytest.raises(SeasonNotFoundError):
        cache.season(2015)  # the fake zip has no 2015 files
    assert cache.seasons() == []
    assert not cache.season_path(2015).exists()
    assert not [p for p in (cache.home / "seasons").iterdir()]  # no staging folder left behind


def test_half_unpacked_folder_is_not_a_season(cache):
    cache.season_path(2010).mkdir(parents=True)
    assert cache.seasons() == []


def test_verify_reports_a_tampered_zip(cache):
    art = cache.client.download(resolve(Product.EVENTS_DECADE, 2010))
    assert cache.verify() == []
    art.local_path.write_bytes(b"tampered")
    assert len(cache.verify()) == 1


def test_clear_removes_only_our_folders(cache):
    cache.season(2010)
    keep = cache.home / "notes.txt"
    keep.write_text("mine")
    cache.clear()
    assert keep.read_text() == "mine"
    assert cache.seasons() == []


def test_home_comes_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("RETROSHEETPY_HOME", str(tmp_path / "x"))
    assert Cache().home == tmp_path / "x"
