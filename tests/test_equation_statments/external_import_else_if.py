import numpy as np
from numba import njit

array = np.arange(100) + 100


@njit
def h_test(q):
    if q > 0:
        return (array[int(q)] + 1, 1)
    return 0, 1
