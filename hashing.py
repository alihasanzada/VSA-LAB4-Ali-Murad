"""Hash codes, compression functions, and prime table sizes."""

from enum import Enum
from math import isqrt


class Compression(Enum):
    DIVISION = "division"
    MAD = "mad"


def is_prime(number: int) -> bool:
    if number < 2:
        return False
    if number % 2 == 0:
        return number == 2
    return all(number % divisor for divisor in range(3, isqrt(number) + 1, 2))


def next_prime(number: int) -> int:
    """Return the smallest prime greater than or equal to number."""
    number = max(2, number)
    while not is_prime(number):
        number += 1
    return number


def prime_near_half(capacity: int) -> int:
    """Return the prime nearest to capacity / 2, with a minimum of 3."""
    lower = capacity // 2
    while lower >= 3 and not is_prime(lower):
        lower -= 1

    upper = next_prime(max(3, (capacity + 1) // 2))
    if lower >= 3 and capacity - 2 * lower <= 2 * upper - capacity:
        return lower
    return upper


def polynomial_hash(key: str, base: int = 37) -> int:
    """Evaluate the string's polynomial hash from left to right (Horner)."""
    code = 0
    for character in key:
        code = code * base + ord(character)
    return code


class MAD:
    """Deterministic MAD parameters for one table capacity."""

    def __init__(self, capacity: int):
        self.capacity = capacity
        self.prime = next_prime(100 * capacity + 1)
        self.multiplier = 314159 % (self.prime - 1) + 1
        self.offset = 271828 % self.prime

    def index(self, code: int) -> int:
        return ((self.multiplier * code + self.offset) % self.prime) % self.capacity
