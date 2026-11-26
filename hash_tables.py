"""Separate chaining for a library and open addressing for a firewall."""

from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum, auto

from hashing import Compression, MAD, next_prime, polynomial_hash, prime_near_half


@dataclass(frozen=True, slots=True)
class Book:
    isbn: str
    title: str
    author: str
    is_available: bool = True


class SeparateChainingHash:
    def __init__(
        self,
        capacity: int = 11,
        compression: Compression = Compression.MAD,
        *,
        fixed_capacity: bool = False,
    ):
        self._compression = compression
        self._fixed_capacity = fixed_capacity
        self._buckets: list[list[Book]] = []
        self._size = 0
        self._configure(next_prime(max(3, capacity)))

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    def __len__(self) -> int:
        return self._size

    def load_factor(self) -> float:
        return self._size / self.capacity

    def _configure(self, capacity: int) -> None:
        self._mad = MAD(capacity) if self._compression is Compression.MAD else None
        self._buckets = [[] for _ in range(capacity)]

    def _bucket(self, isbn: str) -> list[Book]:
        code = polynomial_hash(isbn)
        index = self._mad.index(code) if self._mad else code % self.capacity
        return self._buckets[index]

    @staticmethod
    def _search(bucket: list[Book], isbn: str) -> tuple[int | None, int]:
        for position, book in enumerate(bucket):
            if book.isbn == isbn:
                return position, position + 1
        return None, len(bucket)

    def lookup(self, isbn: str) -> tuple[Book | None, int]:
        """Return the book and the number of ISBN comparisons."""
        bucket = self._bucket(isbn)
        position, probes = self._search(bucket, isbn)
        return (bucket[position] if position is not None else None), probes

    def find_by_isbn(self, isbn: str) -> Book | None:
        return self.lookup(isbn)[0]

    def insert(self, book: Book) -> bool:
        bucket = self._bucket(book.isbn)
        position, _ = self._search(bucket, book.isbn)
        if position is not None:
            return False
        bucket.append(book)
        self._size += 1
        if not self._fixed_capacity and self._size >= self.capacity:
            self._rehash(next_prime(2 * self.capacity + 1))
        return True

    def remove(self, isbn: str) -> bool:
        bucket = self._bucket(isbn)
        position, _ = self._search(bucket, isbn)
        if position is None:
            return False
        del bucket[position]
        self._size -= 1
        if not self._fixed_capacity and self.capacity > 3 and 4 * self._size < self.capacity:
            self._rehash(prime_near_half(self.capacity))
        return True

    def _rehash(self, capacity: int) -> None:
        old_buckets = self._buckets
        self._configure(capacity)
        for bucket in old_buckets:
            for book in bucket:
                self._bucket(book.isbn).append(book)

    def max_chain_length(self) -> int:
        return max(map(len, self._buckets))


class ProbeMode(Enum):
    LINEAR = auto()
    QUADRATIC = auto()


class SlotStatus(Enum):
    ACTIVE = auto()
    EMPTY = auto()
    DELETED = auto()


@dataclass(frozen=True, slots=True)
class _Slot:
    status: SlotStatus
    key: str | None = None


_EMPTY = _Slot(SlotStatus.EMPTY)
_DELETED = _Slot(SlotStatus.DELETED)


class OpenAddressingHash:
    def __init__(
        self,
        capacity: int = 11,
        mode: ProbeMode = ProbeMode.QUADRATIC,
        *,
        fixed_capacity: bool = False,
    ):
        self._mode = mode
        self._fixed_capacity = fixed_capacity
        self._slots = [_EMPTY] * next_prime(max(3, capacity))
        self._size = 0

    @property
    def capacity(self) -> int:
        return len(self._slots)

    def __len__(self) -> int:
        return self._size

    def load_factor(self) -> float:
        return self._size / self.capacity

    def _positions(self, key: str) -> Iterator[int]:
        capacity = self.capacity
        index = polynomial_hash(key) % capacity
        if self._mode is ProbeMode.LINEAR:
            for _ in range(capacity):
                yield index
                index = (index + 1) % capacity
        else:
            # For odd prime N, offsets i² give (N + 1) // 2 distinct positions.
            yield index
            for step in range(1, (capacity + 1) // 2):
                index = (index + 2 * step - 1) % capacity
                yield index

    def _locate(self, key: str) -> tuple[int | None, bool, int]:
        """Return a matching or reusable index, whether it matches, and probes."""
        first_deleted = None
        probes = 0
        for probes, index in enumerate(self._positions(key), start=1):
            slot = self._slots[index]
            if slot.status is SlotStatus.EMPTY:
                return (index if first_deleted is None else first_deleted), False, probes
            if slot.status is SlotStatus.DELETED:
                if first_deleted is None:
                    first_deleted = index
            elif slot.key == key:
                return index, True, probes
        return first_deleted, False, probes

    def contains(self, ip: str) -> tuple[bool, int]:
        _, found, probes = self._locate(ip)
        return found, probes

    def insert(self, ip: str) -> bool:
        index, found, _ = self._locate(ip)
        if found or index is None:
            return False
        self._slots[index] = _Slot(SlotStatus.ACTIVE, ip)
        self._size += 1
        if not self._fixed_capacity and 2 * self._size > self.capacity:
            self._rehash(next_prime(2 * self.capacity + 1))
        return True

    def remove(self, ip: str) -> bool:
        index, found, _ = self._locate(ip)
        if index is None or not found:
            return False
        self._slots[index] = _DELETED
        self._size -= 1
        return True

    def _rehash(self, capacity: int) -> None:
        old_slots = self._slots
        self._slots = [_EMPTY] * capacity
        for slot in old_slots:
            if slot.status is SlotStatus.ACTIVE:
                assert slot.key is not None
                index, _, _ = self._locate(slot.key)
                assert index is not None
                self._slots[index] = slot

    def max_cluster_length(self) -> int:
        """Return the longest circular run of slots that are not EMPTY."""
        try:
            empty_index = self._slots.index(_EMPTY)
        except ValueError:
            return self.capacity

        longest = run = 0
        for offset in range(1, self.capacity):
            slot = self._slots[(empty_index + offset) % self.capacity]
            run = 0 if slot.status is SlotStatus.EMPTY else run + 1
            longest = max(longest, run)
        return longest
