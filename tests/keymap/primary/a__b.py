# ---------------------------------------------------------------------
# Gufo Loader: a__b plugin class
# ---------------------------------------------------------------------
# Copyright (C) 2022-26, Gufo Labs
# ---------------------------------------------------------------------


from ..base import BasePlugin


class ABPlugin(BasePlugin):
    name = "a__b"

    def get_name(self) -> str:
        return self.name
