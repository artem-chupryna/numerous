from collections.abc import Sequence

import numpy as np
import pandas as pd


class AliasedDataFrame:
    def __init__(self, data, aliases=None, rename_columns=True):
        if aliases is None:
            aliases = {}
        self.aliases = aliases
        self.rename_columns = rename_columns
        if self.rename_columns:
            for key in list(data):
                if key in self.aliases:
                    data[self.aliases[key]] = data.pop(key)
        # History buffers are homogeneous. Build one block after resolving
        # aliases so pandas need not convert each recorded variable separately.
        if isinstance(data, dict) and data and all(
            isinstance(v, np.ndarray) and v.ndim == 1 and v.dtype == np.float64 for v in data.values()
        ):
            self.df = pd.DataFrame(np.stack(list(data.values())).T, columns=list(data))
        else:
            self.df = pd.DataFrame(data)

    def to_numpy(self, names: Sequence[str] | None = None) -> np.ndarray:
        """Gather numeric history columns in the requested alias order."""
        if names is None:
            return self.df.to_numpy()
        if not self.df.columns.is_unique:
            return self[names].to_numpy()
        keys = [self.aliases.get(name, name) for name in names] if self.rename_columns else list(names)
        indices = np.asarray([self.df.columns.get_loc(key) for key in keys], dtype=np.intp)
        return self.df.to_numpy()[:, indices]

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
