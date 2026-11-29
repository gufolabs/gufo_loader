# ---------------------------------------------------------------------
# Gufo Loader: Loader implementation
# ---------------------------------------------------------------------
# Copyright (C) 2022-26, Gufo Labs
# ---------------------------------------------------------------------

"""Loader implementation."""

# Python modules
import importlib
import inspect
from collections.abc import Callable, Iterable, Iterator
from enum import Enum
from pkgutil import iter_modules
from threading import RLock
from types import ModuleType
from typing import Any, Generic, TypeVar, cast, get_args, get_origin, overload

T = TypeVar("T")
_SENTINEL = object()


class ModulePolicy(Enum):
    """Define policies for matching members to their origin module.

    Attributes:
        STRICT: Only accept members defined in the module being inspected.
        RELAXED: Allow members imported from other modules.
    """

    STRICT = "strict"
    RELAXED = "relaxed"


class Loader(Generic[T]):
    """
    Generic loader. Used as singleton instantiated from generic.

    Args:
        base: Plugins package name.
        bases: Iterable of plugin package names.
        attribute: Name of the module attribute to load. If specified,
            only this attribute is considered.
        strict: Ignore missed plugin packages if set to False, Fail otherwise.
        exclude: Iterable of names to be excluded from plugins lists.
        module_policy: Policy for matching members to their origin module.
            Defaults to `ModulePolicy.STRICT`, which only accepts members
            defined in the inspected module.
            `ModulePolicy.RELAXED` also allows members
            imported from other modules.

    Note:
        `base` and `bases` parameters are mutually exclusive.
        Either `base` or `bases` must be provided.

        The public surface (`get()`, `__getitem__`, `keys()`, `exclude`)
        operates in key space: public keys passed by the user are mapped
        to module names with `encode_key()` and back with `decode_key()`.
        The internal state (item cache, module discovery) works in module
        space. Both hooks are identity by default, so public keys and
        module names coincide.

    """

    def __init__(  # noqa: PLR0913
        self,
        base: str | None = None,
        bases: Iterable[str] | None = None,
        attribute: str | None = None,
        strict: bool = False,
        exclude: Iterable[str] | None = None,
        module_policy: ModulePolicy = ModulePolicy.STRICT,
    ) -> None:
        # Pass to generic
        super().__init__()
        self._attribute = attribute
        self._strict = strict
        self._validate: Callable[[Any], bool] | None = None
        self._module_policy = module_policy
        # Check settinngs
        if base is not None and bases is None:
            self._bases = [base]
        elif base is None and bases is not None:
            self._bases = list(bases)
        else:
            msg = "Either base or bases should be set"
            raise RuntimeError(msg)
        # Map bases to physical paths
        self._paths = list(self._iter_paths(self._bases))
        if not self._paths:
            msg = "No valid bases"
            raise RuntimeError(msg)
        self._classes: dict[str, T] = {}  # name -> class
        self._lock = RLock()
        self._exclude: set[str] = set(exclude or [])

    def _get_item_type(self) -> T:
        """
        Get type passed to generic.

        Returns:
            Item type.

        Note:
            Internal method. Must not be used directly.
        """
        # Instantiated generic, i.e. Loader[type[Base]](...)
        orig_class = getattr(self, "__orig_class__", None)
        # Plain subclass of an instantiated generic, i.e.
        # class MyLoader(Loader[type[Base]]): ...
        if orig_class is None:
            orig_bases = getattr(type(self), "__orig_bases__", ())
            orig_class = next(
                (b for b in orig_bases if get_args(b)),
                None,
            )
        return get_args(orig_class)[0]  # type: ignore

    def _get_validator(self) -> Callable[[Any], bool]:
        """
        Get item validator function depending of instance type.

        Returns:
            Validation callable accepting one argument and returning boolean.

        Note:
            Internal method. Must not be used directly.
        """
        if self._validate is not None:
            return self._validate
        item_type = self._get_item_type()
        if self._is_type(item_type):
            # Type[Class]
            self._validate = self._is_subclass_validator(
                get_args(item_type)[0]
            )
        else:
            self._validate = self._is_instance_validator(item_type)
        return self._validate

    @staticmethod
    def _is_instance_validator(
        t: Any,  # noqa: ANN401
    ) -> Callable[[Any], bool]:
        """
        Instance validator.

        Check if the item is the instance of given type.
        Used for subclass and protocol plugin schemes. i.e.

        ``` py
        Loader[BaseClass](...)
        ```

        Args:
            t: Arbitrary object from module to check.

        Returns:
            Validation callable accepting one argument and returning boolean.

        Note:
            Internal method. Must not be used directly.
        """

        def inner(x: Any) -> bool:  # noqa: ANN401
            return isinstance(x, t)

        return inner

    @staticmethod
    def _is_subclass_validator(
        t: Any,  # noqa: ANN401
    ) -> Callable[[Any], bool]:
        """
        Instance validator.

        Check if the item is subclass of generic class.
        Used for subclass scheme. i.e.

        ``` py
        Loader[type[BaseClass]](...)
        ```

        Args:
            t: Arbitrary object from module to check.

        Returns:
            Validation callable accepting one argument and returning boolean.

        Note:
            Internal method. Must not be used directly.
        """

        def inner(x: Any) -> bool:  # noqa: ANN401
            return inspect.isclass(x) and issubclass(x, t)

        return inner

    @staticmethod
    def _is_type(x: Any) -> bool:  # noqa: ANN401
        """
        Check if the type is the typing.Type generic.

        Args:
            x: Arbitrary object from module to check.

        Returns:
            true if `x` is the `typing.Type` generic.

        Note:
            Internal method. Must not be used directly.
        """
        return get_origin(x) is type

    def _iter_paths(self, bases: Iterable[str]) -> Iterable[str]:
        """
        Iterate over all paths.

        Iterate all existing and importable paths for each
        `bases` item.

        Args:
            bases: Iterable of python packages name.

        Returns:
            Iterable of resolved paths.

        Note:
            Internal method. Must not be used directly.
        """
        for base in bases:
            try:
                module = importlib.import_module(base)
                paths = getattr(module, "__path__", None)
                if paths:
                    yield paths[0]
            except (ModuleNotFoundError, TypeError) as e:
                if self._strict:
                    msg = f"Module '{base}' is not found"
                    raise RuntimeError(msg) from e

    def __getitem__(self, name: str) -> T:
        """
        Get plugin by name.

        Returns plugin item depending on generic type.

        Args:
            name: Name of plugin.

        Returns:
            Plugin item depending on generic type.

        Raises:
            KeyError: if plugin is missed.

        Note:
            `name` is a public key. It is mapped to a module name
            with `encode_key()` before the lookup.
        """
        kls = self.get(name)
        if kls is None:
            raise KeyError(name)
        return kls

    def __iter__(self) -> Iterator[str]:
        """
        Iterate over plugin public keys.

        Iterate over all existing plugin public keys.
        Shortcut for

        ``` py
        loader.keys()
        ```

        Returns:
            Iterable of plugin public keys.
        """
        return iter(self.keys())

    @overload
    def get(self, name: str) -> T | None: ...
    @overload
    def get(self, name: str, default: T) -> T: ...
    def get(self, name: str, default: T | None = None) -> T | None:
        """
        Get plugin by name.

        Return `default` value if plugin is missed.

        Args:
            name: Name of plugin.
            default: Default value, if plugin is missed.

        Returns:
            Plugin item if found, otherwise the explicit default value.
            If default is omitted, returns None when plugin is missing.

        Note:
            `name` is a public key. It is mapped to a module name
            with `encode_key()` before the lookup.
        """
        kls = self._get_item(name)
        if kls is not None:
            return kls
        if default is not None:
            return default
        return None

    def encode_key(self, name: str) -> str:
        """
        Map a public key to a module name.

        Public keys are the names users pass to `get()` and `__getitem__()`.
        Module names are the names of python modules in plugin packages.
        By default they coincide, so this method is an identity.

        Override this method in subclasses to support public keys that
        differ from module names, e.g. dot-separated logical names
        ("Cisco.IOS") mapped to flat module names ("cisco__ios").

        Contract:

        * `get()` and `__getitem__()` call this method exactly once,
            before the cache lookup. Everything downstream (item cache,
            module import) works in module space.
        * The item cache is indexed by module names. Two distinct public
            keys encoding to the same module name correctly share the
            same cache slot and return the same item.

        Args:
            name: Public key.

        Returns:
            Module name.
        """
        return name

    def decode_key(self, name: str) -> str:
        """
        Map a module name to a public key.

        Reverse mapping of `encode_key()`, used by `keys()` to report
        public keys instead of module names. By default this method is
        an identity, so `keys()` reports module names.

        If `decode_key()` is not overridden (identity) or is overridden
        irreversibly, `keys()`, `values()` and `items()` operate with
        module names as public keys, which is acceptable as long as
        `encode_key()` is idempotent on module names.

        Args:
            name: Module name.

        Returns:
            Public key.
        """
        return name

    def _get_item(self, name: str) -> T | None:
        """
        Get plugin by name.

        Search all the packages and get plugin named by `name`.

        Args:
            name: Plugin name

        Returns:
            Item found or None

        Note:
            Internal method. Must not be used directly.
        """
        # Public keys are compared before the mapping
        if name in self._exclude:
            msg = "Trying to import excluded name"
            raise RuntimeError(msg)
        # Everything downstream works in module space
        name = self.encode_key(name)
        with self._lock:
            kls = self._classes.get(name)
            if kls is not None:
                return kls
            for b in self._bases:
                kls = self._find_item(f"{b}.{name}")
                if kls is not None:
                    self._classes[name] = kls
                    return kls
        return None

    def iter_members(self, module: ModuleType) -> Iterable[tuple[str, object]]:
        """Iterate over members of a module.

        Override this method to implement custom member discovery or filtering.

        Args:
            module: Module to inspect.

        Yields:
            Tuples containing member names and their corresponding objects.
        """
        # Attribute discovery
        if self._attribute is not None:
            member = getattr(module, self._attribute, _SENTINEL)
            if member is not _SENTINEL:
                yield self._attribute, member
            return
        # Discover module members
        for name, member in inspect.getmembers(module):
            if name.startswith("__") and name.endswith("__"):
                continue
            yield name, member

    def _find_item(self, name: str) -> T | None:
        """
        Get plugin item from module `name`.

        Args:
            name: Module name.

        Returns:
            Item found or None

        Note:
            Internal method. Must not be used directly.
        """
        try:
            module = importlib.import_module(name)
        except ImportError:
            return None
        is_valid = self._get_validator()
        for _name, member in self.iter_members(module):
            # Check member is originated from same module
            if (
                self._module_policy is ModulePolicy.STRICT
                and hasattr(member, "__module__")
                and member.__module__ != module.__name__
            ):
                continue
            # Check member is valid
            if not is_valid(member):
                continue
            # Cast member to proper type
            return cast(T, member)
        return None

    def keys(self) -> Iterable[str]:
        """
        Iterate over plugin names.

        Iterable yielding all existing plugin names as public keys.
        Module names are deduplicated in module space and then
        mapped to public keys with `decode_key()`.

        Returns:
            Iterable of strings with all plugin public keys.

        Note:
            `keys()` do not force plugin module loading and instantiation.
        """
        seen: set[str] = set()
        for mi in iter_modules(self._paths):
            if (
                mi.name not in seen
                and self.decode_key(mi.name) not in self._exclude
            ):
                seen.add(mi.name)
        yield from sorted(self.decode_key(n) for n in seen)

    def values(self) -> Iterable[T]:
        """
        Iterate all found plugin items.

        Returns:
            Iterable of plugin items.

        Note:
            `values()` will force plugin module loading and instantiation.
        """
        for name in self:
            item = self.get(name)
            if item is not None:
                yield item

    def items(self) -> Iterable[tuple[str, T]]:
        """
        Iterate the (`name`, `item`) tuples for all plugin items.

        Return:
            Iterable of tuples of (`name`, `item`)

        Note:
            `items()` will force plugin module loading and instantiation.
        """
        for name in self:
            item = self.get(name)
            if item is not None:
                yield name, item
