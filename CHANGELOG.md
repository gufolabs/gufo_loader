---
hide:
    - navigation
---
# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

To see unreleased changes, please see the [CHANGELOG on the master branch](https://github.com/gufolabs/gufo_loader/blob/master/CHANGELOG.md) guide.

## 3.1.0 - 2026-11-29

### Added

* `Loader.encode_key()` / `Loader.decode_key()` public hooks for mapping
  public plugin keys to module names. See the Custom Key Mapping example
  for the key-space vs module-space contract.
* `Loader` subclasses of an instantiated generic (i.e.
  `class MyLoader(Loader[type[Base]])`) can now be instantiated
  directly without re-parameterizing.

## 3.0.0 - 2026-10-28

### Added

* Python 3.15 support.
* `Loader.iter_members()` method to support custom member discovery.
* Support loading plugins by a specific module attribute via the attribute parameter.
* `scripts/run-dev` wrapper to run commands in the devcontainer.
* `Loader.module_policy` option to allow or disallow loading plugins defined in other modules.

### Removed

* Python 3.10 support.

## Changed

* Loader's `strict` attribute made internal.

## 2.0.1 - 2026-07-06

### Added

* Additional checks in subclass schema to increase resilience.

## 2.0.0 - 2026-06-29

### Breaking Changes

* Subclass scheme no longer accepts typing.Type[...]. Use the builtin type[...] syntax instead:

```diff
-loader = Loader[Type[BasePlugin]](base="myapp.plugins")
+loader = Loader[type[BasePlugin]](base="myapp.plugins")
```

### Added

* ImportPathResolver for direct name resolution.

### Changed

* Loader implementation moved to loader.py.

### Removed

* Python 3.9 support.

### Infrastructure

* Ruff 0.15.18
* Mypy 2.1.0

## 1.0.5 - 2026-06-08

### Fixes

* Do not install unexistent `extras` dependency group in CI.

### Changed

* Allow recursive plugin loading.
* Updated FAQ

### Added

* Python 3.14 support.
* docs: Migration from pluggy and raw importlib.
* `AGENTS.md` with agentic instructions.
* Type overrides for `.get()`

### Security

* Install security updates during devcontainer build.

### Infrastructure

* Use python:3.14-slim-trixie as base for devcontainer.
* Codecov integration.
* Ruff 0.14.0
* Mypy 1.18.2
* Pytest 8.4.2
* IPython 9.6.0

## 1.0.4 - 2025-08-24

### Added

* Python 3.13 support.
* docs: Fancy front page.

## Fixes

* Protocol scheme documentation and examples.

## Removed

* Dropping Python 3.8 support

### Infrastructure

* Depencies are moved to pyproject.toml
* devcontainer: Move settings to `customizations.vscode.settings`
* devcontainer: Python 3.13
* Ruff 0.11.2
* mypy 1.13.0
* mkdocs-material 9.5.44
* pytest 8.3.3
* coverage 7.6.4
* IPython 9.4.0

## 1.0.3 - 2022-02-06

### Added

* `py.typed` file for PEP-561 compatibility
* docs: Supported standards
* Loader.__iter__() method.

## Changed

* docs: license.md renamed to LICENSE.md

### Infrastructure

* Adopt ruff
* Use `actions/checkout@v3`
* Use `actions/cache@v3`
* Project structure tests
* CI workflows tests
* Extend licence copyright years
* Dockerfile: Use `set -x` to log RUN commands
* docs: Use common Gufo Labs mkdocs plugins set

## 1.0.2 - 2022-11-06

### Added

* Python 3.11 support
* Add CITATION.cff
* Developer's Common Tasks

### Changed

* Move CHANGELOG.md to the project root

### Infrastructure

* Use Python 3.11 for dev container
* Use mkdocs-material 3.5.8
* Use pytest 7.2.0
* Use python-coverage 6.5.0

## 1.0.1 - 2022-04-15

### Added

* `__version__` attribute.

## 1.0.0 - 2022-03-03

### Added

* Initial implementation.
