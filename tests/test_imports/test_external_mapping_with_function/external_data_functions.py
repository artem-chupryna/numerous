import numpy as np
from numba import njit

array = np.arange(100) + 100


@njit
def h_test(q):
    return array[int(q)] + 1
