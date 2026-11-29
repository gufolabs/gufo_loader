# ---------------------------------------------------------------------
# Gufo Loader: Base plugin class for key mapping tests
# ---------------------------------------------------------------------
# Copyright (C) 2022-26, Gufo Labs
# ---------------------------------------------------------------------


class BasePlugin:
    name: str

    def get_name(self) -> str:
        raise NotImplementedError
