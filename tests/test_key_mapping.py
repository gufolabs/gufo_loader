# ---------------------------------------------------------------------
# Gufo Loader: Public key mapping tests (encode_key / decode_key)
# ---------------------------------------------------------------------
# Copyright (C) 2022-26, Gufo Labs
# ---------------------------------------------------------------------

# Python modules
import sys

# Third-party modules
import pytest

# Gufo Loader modules
from gufo.loader import Loader

from .keymap.base import BasePlugin
from .subclass.base import BasePlugin as SubclassBase

KEYMAP_BASE = "tests.keymap.primary"
SUBCLASS_BASES = ["tests.subclass.primary", "tests.subclass.secondary"]
LoaderType = Loader[type[BasePlugin]]


def mangle_key(name: str) -> str:
    """Map a dotted public key to a flat module name (NOC-like).

    The mapping is irreversible: "A.B" -> "a__b", but "a__b" -> "a____b".
    """
    return name.lower().replace("_", "__").replace(".", "__")


class MangleLoader(LoaderType):
    """Loader mapping public keys to module names (decode_key is identity)."""

    def encode_key(self, name: str) -> str:
        return mangle_key(name)


class ReversibleLoader(MangleLoader):
    """Loader with a reversible key mapping."""

    def decode_key(self, name: str) -> str:
        return name.upper().replace("__", ".")


def test_identity_regression() -> None:
    """Default hooks are identity: 3.0.0 behavior is preserved."""
    loader = Loader[type[SubclassBase]](bases=SUBCLASS_BASES)
    # Default hooks are identity
    assert loader.encode_key("a") == "a"
    assert loader.decode_key("a") == "a"
    # get()
    kls = loader.get("a")
    assert kls is not None
    assert issubclass(kls, SubclassBase)
    # keys()
    assert "a" in list(loader.keys())
    # values()
    assert any(kls is v for v in loader.values())
    # exclude (get)
    excluded = Loader[type[SubclassBase]](bases=SUBCLASS_BASES, exclude=["a"])
    with pytest.raises(RuntimeError, match="excluded"):
        excluded.get("a")
    # exclude (keys)
    assert "a" not in list(excluded.keys())


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("A.B", "a__b"),
        ("X.Y", "x__y"),
    ],
)
def test_encode_get(name: str, expected: str) -> None:
    """get() / __getitem__() accept public keys."""
    loader = MangleLoader(base=KEYMAP_BASE)
    kls = loader.get(name)
    assert kls is not None
    assert issubclass(kls, BasePlugin)
    item = kls()
    assert item.get_name() == expected
    assert loader[name] is kls


@pytest.mark.parametrize("name", ["a__b", "x__y"])
def test_module_name_is_not_a_key(name: str) -> None:
    """Encoded (module) names are not valid public keys."""
    loader = MangleLoader(base=KEYMAP_BASE)
    assert loader.get(name) is None
    with pytest.raises(KeyError):
        loader[name]


@pytest.mark.parametrize(
    ("exclude", "key", "expect_error"),
    [
        (["A.B"], "A.B", True),  # public key
        (["a__b"], "A.B", False),  # encoded name, no effect
    ],
)
def test_exclude_key_space(
    exclude: list[str], key: str, expect_error: bool
) -> None:
    """Exclude takes public keys, compared before encode_key()."""
    loader = MangleLoader(base=KEYMAP_BASE, exclude=exclude)
    if expect_error:
        with pytest.raises(RuntimeError, match="excluded"):
            loader.get(key)
        assert key not in list(loader.keys())
    else:
        assert loader.get(key) is not None


def test_cache_no_reimport() -> None:
    """Repeated get() with the same public key hits the cache."""
    loader = MangleLoader(base=KEYMAP_BASE)
    module_name = f"{KEYMAP_BASE}.a__b"
    kls1 = loader.get("A.B")
    assert kls1 is not None
    assert module_name in sys.modules
    del sys.modules[module_name]
    kls2 = loader.get("A.B")
    assert kls1 is kls2
    # No re-import: served from the cache
    assert module_name not in sys.modules


def test_encode_collision() -> None:
    """Two public keys encoding to one module share one cache slot."""
    loader = MangleLoader(base=KEYMAP_BASE)
    module_name = f"{KEYMAP_BASE}.a__b"
    # "A.B" and "a.B" both mangle to "a__b"
    kls1 = loader.get("A.B")
    assert kls1 is not None
    del sys.modules[module_name]
    kls2 = loader.get("a.B")
    assert kls1 is kls2
    assert module_name not in sys.modules


def test_reversible_decode_keys() -> None:
    """keys() reports decoded public keys; values() / items() work."""
    loader = ReversibleLoader(base=KEYMAP_BASE)
    assert list(loader.keys()) == ["A.B", "X.Y"]
    assert list(iter(loader)) == ["A.B", "X.Y"]
    values = list(loader.values())
    assert len(values) == 2
    assert {v().get_name() for v in values} == {"a__b", "x__y"}
    assert dict(loader.items()) == {
        "A.B": loader.get("A.B"),
        "X.Y": loader.get("X.Y"),
    }


def test_identity_decode_irreversible_encode() -> None:
    """NOC case: identity decode_key, irreversible encode_key.

    keys() reports module names as public keys (documented behavior).
    values() / items() re-encode them, which fails for a non-idempotent
    mapping, so they yield nothing (documented behavior).
    """
    loader = MangleLoader(base=KEYMAP_BASE)
    assert list(loader.keys()) == ["a__b", "x__y"]
    assert list(loader.values()) == []
    assert list(loader.items()) == []
