from collections.abc import Sequence
from copy import copy

import pandas as pd


class AliasedDataFrame:
    def __init__(self, data, aliases=None, rename_columns=True):
        if aliases is None:
            aliases = {}
        self.aliases = aliases
        self.rename_columns = rename_columns
        if self.rename_columns:
            tmp = copy(list(data.keys()))
            for key in tmp:
                if key in self.aliases:
                    data[self.aliases[key]] = data.pop(key)
        self.df = pd.DataFrame(data)

    def __getitem__(self, names: str | Sequence[str]):
        if self.rename_columns:
            if isinstance(names, str):
                return self.df[self.aliases.get(names, names)]
            if isinstance(names, Sequence):
                df = self.df[[self.aliases.get(name, name) for name in names]]
                df.columns = list(names)
                return df
        else:
            return self.df[names]
        return None

    @property
    def index(self):
        return self.df.index

    def get(self, names: str | Sequence[str]):
        if self.rename_columns:
            if isinstance(names, str):
                return self.df.get(self.aliases.get(names, names))
            if isinstance(names, Sequence):
                return self.df.get([self.aliases.get(name, name) for name in names])
        else:
            return self.df.get(names)
        return None
