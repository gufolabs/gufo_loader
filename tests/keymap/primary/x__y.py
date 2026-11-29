# ---------------------------------------------------------------------
# Gufo Loader: x__y plugin class
# ---------------------------------------------------------------------
# Copyright (C) 2022-26, Gufo Labs
# ---------------------------------------------------------------------


from ..base import BasePlugin


class XYPlugin(BasePlugin):
    name = "x__y"

    def get_name(self) -> str:
        return self.name
