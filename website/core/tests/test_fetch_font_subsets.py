"""Testing module for ``fetch-font-subsets.py``.

Loaded by path like ``build-typefaces.py``; every location points at a
temporary tree and the network is replaced, so nothing leaves the machine.
"""

import importlib.util
import json
import pathlib
import urllib.error

import pytest

SCRIPT = pathlib.Path(__file__).parents[2] / "fetch-font-subsets.py"

LATIN = "U+0000-00FF"
LATIN_EXT = "U+0100-02BA"


def _css(family, blocks):
    """Return a css2 answer: `blocks` is [(subset, weight, url, range)]."""
    return "\n".join(
        f"/* {subset} */\n@font-face {{\n  font-family: '{family}';\n"
        f"  font-style: normal;\n  font-weight: {weight};\n  font-display: swap;\n"
        f"  src: url({url}) format('woff2');\n  unicode-range: {urange};\n}}"
        for subset, weight, url, urange in blocks
    )


@pytest.fixture
def fetcher(tmp_path, monkeypatch):
    """The script with its paths under `tmp_path` and a fake network."""
    spec = importlib.util.spec_from_file_location("fetch_font_subsets", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    fonts = tmp_path / "static" / "fonts"
    fonts.mkdir(parents=True)
    (tmp_path / "static" / "css").mkdir()
    pairings = tmp_path / "static" / "css" / "typefaces.json"
    pairings.write_text(json.dumps({"asastats": {"display": "Oswald", "sans": "Nunito"}}))
    monkeypatch.setattr(module, "FONT_DIR", fonts)
    monkeypatch.setattr(module, "PAIRINGS", pairings)
    monkeypatch.setattr(module, "RANGES", fonts / "unicode-ranges.json")
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)

    module.answers = {}
    module.requested = []

    def fake_fetch(url, binary=False):
        module.requested.append(url)
        if binary:
            return url.encode()
        for family, answer in module.answers.items():
            if f"family={family}" in url:
                if isinstance(answer, Exception):
                    raise answer
                return answer.pop(0) if isinstance(answer, list) else answer
        return ""

    monkeypatch.setattr(module, "fetch", fake_fetch)
    module.fonts = fonts
    return module


def _font(module, name):
    (module.fonts / name).write_bytes(b"old")


class TestFetchFontSubsetsHelpers:
    """Testing class for the functions that read the tree and the css2 answer."""

    def test_fetch_font_subsets_families_reads_every_role(self, fetcher):
        assert fetcher.families() == ["Nunito", "Oswald"]

    def test_fetch_font_subsets_weights_on_disk_reads_joined_and_named_variants(
        self, fetcher
    ):
        _font(fetcher, "nunito-v32-latin-regular.woff2")
        _font(fetcher, "oswald-v57-latin-ext-regular_700.woff2")
        _font(fetcher, "readme.txt")

        assert fetcher.weights_on_disk() == {
            "nunito": {"400"},
            "oswald": {"400", "700"},
        }

    def test_fetch_font_subsets_faces_keeps_normal_faces_with_url_and_range(
        self, fetcher
    ):
        fetcher.answers["Oswald"] = _css(
            "Oswald", [("latin", "400", "https://g/s/oswald/v57/a.woff2", LATIN)]
        ) + "\n/* latin */\n@font-face {\n  font-style: italic;\n  font-weight: 400;\n}"

        assert fetcher.faces("Oswald", {"700", "400"}) == [
            ("latin", "400", "https://g/s/oswald/v57/a.woff2", LATIN)
        ]
        assert "family=Oswald%3Awght%40400%3B700" in fetcher.requested[0]

    def test_fetch_font_subsets_plan_joins_weights_sharing_a_url(self, fetcher):
        fetcher.answers["Oswald"] = _css(
            "Oswald",
            [
                ("latin", "400", "https://g/s/oswald/v57/a.woff2", LATIN),
                ("latin", "700", "https://g/s/oswald/v57/a.woff2", LATIN),
                ("latin-ext", "400", "https://g/s/oswald/v57/b.woff2", LATIN_EXT),
                ("latin-ext", "700", "https://g/s/oswald/v57/c.woff2", LATIN_EXT),
                ("greek", "400", "https://g/s/oswald/v57/d.woff2", "U+0370-03FF"),
            ],
        )

        files, ranges = fetcher.plan("Oswald", {"400", "700"})

        assert [name for name, _, _ in files] == [
            "oswald-v57-latin-regular_700.woff2",
            "oswald-v57-latin-ext-regular.woff2",
            "oswald-v57-latin-ext-700.woff2",
        ]
        assert ranges == {"latin": LATIN, "latin-ext": LATIN_EXT}

    def test_fetch_font_subsets_plan_names_version_zero_without_one(self, fetcher):
        fetcher.answers["Oswald"] = _css(
            "Oswald", [("latin", "400", "https://g/s/oswald/a.woff2", LATIN)]
        )

        files, _ = fetcher.plan("Oswald", {"400"})

        assert files[0][0] == "oswald-v0-latin-regular.woff2"


class TestFetchFontSubsetsMain:
    """Testing class for a full run over a small tree."""

    def _answers(self, fetcher):
        fetcher.answers["Oswald"] = _css(
            "Oswald",
            [
                ("latin", "400", "https://g/s/oswald/v57/a.woff2", LATIN),
                ("latin-ext", "400", "https://g/s/oswald/v57/b.woff2", LATIN_EXT),
                ("cyrillic", "400", "https://g/s/oswald/v57/c.woff2", "U+0400-045F"),
            ],
        )
        fetcher.answers["Nunito"] = _css(
            "Nunito", [("latin", "400", "https://g/s/nunito/v32/n.woff2", LATIN)]
        )

    def test_fetch_font_subsets_main_writes_files_ranges_and_drops_old_ones(
        self, fetcher, monkeypatch, capsys
    ):
        _font(fetcher, "oswald-v49-latin-regular.woff2")
        _font(fetcher, "oswald-mono-v1-latin-regular.woff2")
        fetcher.RANGES.write_text('{"oswald-v49-latin-regular.woff2": "U+0"}')
        self._answers(fetcher)
        monkeypatch.setattr("sys.argv", ["fetch-font-subsets.py"])

        assert fetcher.main() == 0

        names = sorted(path.name for path in fetcher.fonts.glob("*.woff2"))
        assert names == [
            "nunito-v32-latin-regular.woff2",
            "oswald-mono-v1-latin-regular.woff2",
            "oswald-v57-cyrillic-regular.woff2",
            "oswald-v57-latin-ext-regular.woff2",
            "oswald-v57-latin-regular.woff2",
        ]
        ranges = json.loads(fetcher.RANGES.read_text())
        assert ranges["oswald-v57-latin-ext-regular.woff2"] == LATIN_EXT
        assert "oswald-v49-latin-regular.woff2" not in ranges
        out = capsys.readouterr().out
        assert "new files: 4, failed families: 0" in out
        assert "no cyrillic in Google Fonts for: Nunito" in out

    def test_fetch_font_subsets_main_keeps_a_file_already_there(
        self, fetcher, monkeypatch, capsys
    ):
        _font(fetcher, "nunito-v32-latin-regular.woff2")
        self._answers(fetcher)
        monkeypatch.setattr("sys.argv", ["fetch-font-subsets.py", "nunito"])

        fetcher.main()

        assert (fetcher.fonts / "nunito-v32-latin-regular.woff2").read_bytes() == b"old"
        assert "new files: 0" in capsys.readouterr().out
        assert not any("oswald" in url for url in fetcher.requested)

    def test_fetch_font_subsets_main_dry_run_writes_nothing(
        self, fetcher, monkeypatch, capsys
    ):
        self._answers(fetcher)
        monkeypatch.setattr("sys.argv", ["fetch-font-subsets.py", "--dry-run"])

        fetcher.main()

        assert not list(fetcher.fonts.iterdir())
        assert "Oswald                   3 files" in capsys.readouterr().out

    def test_fetch_font_subsets_main_retries_an_empty_answer_once(
        self, fetcher, monkeypatch, capsys
    ):
        self._answers(fetcher)
        fetcher.answers["Nunito"] = ["", fetcher.answers["Nunito"]]
        monkeypatch.setattr("sys.argv", ["fetch-font-subsets.py", "nunito"])

        fetcher.main()

        assert (fetcher.fonts / "nunito-v32-latin-regular.woff2").is_file()

    def test_fetch_font_subsets_main_reports_a_family_that_fails(
        self, fetcher, monkeypatch, capsys
    ):
        self._answers(fetcher)
        fetcher.answers["Nunito"] = urllib.error.URLError("down")
        monkeypatch.setattr("sys.argv", ["fetch-font-subsets.py"])

        assert fetcher.main() == 1

        out = capsys.readouterr().out
        assert "Nunito                   FAILED: <urlopen error down>" in out
        assert "failed families: 1" in out


class TestFetchFontSubsetsFetch:
    """Testing class for the one function that reaches the network."""

    @pytest.fixture
    def module(self, monkeypatch):
        spec = importlib.util.spec_from_file_location("fetch_font_subsets", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.opened = []

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return "/* latin */ ž".encode()

        def fake_urlopen(request, timeout):
            module.opened.append((request, timeout))
            return Response()

        monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
        return module

    def test_fetch_font_subsets_fetch_decodes_text_with_the_browser_agent(self, module):
        assert module.fetch("https://example.test/css2") == "/* latin */ ž"

        request, timeout = module.opened[0]
        assert request.full_url == "https://example.test/css2"
        assert request.get_header("User-agent") == module.USER_AGENT
        assert timeout == 60

    def test_fetch_font_subsets_fetch_returns_bytes_when_binary(self, module):
        assert module.fetch("https://example.test/a.woff2", binary=True) == (
            "/* latin */ ž".encode()
        )
