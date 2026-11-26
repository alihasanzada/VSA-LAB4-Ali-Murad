"""Reproducible collision and search-probe measurements for Lab 4."""

from argparse import ArgumentParser
from csv import writer
from dataclasses import dataclass
from pathlib import Path
from random import Random

from hash_tables import Book, OpenAddressingHash, ProbeMode, SeparateChainingHash
from hashing import Compression, MAD, polynomial_hash

CAPACITY = 10007
SEED = 42
SAMPLE_SIZE = 5000
LOAD_PERCENTAGES = (25, 50, 75, 90)


@dataclass(frozen=True, slots=True)
class Metrics:
    method: str
    inserted: int
    failed: int
    max_length: int
    average_hit_probes: float
    average_miss_probes: float

    @property
    def load(self) -> float:
        return self.inserted / CAPACITY


def generate_isbns(count: int) -> list[str]:
    """Generate unique synthetic ISBN-13 strings, including check digits."""
    keys = []
    for number in Random(SEED).sample(range(10**9), count):
        prefix = f"978{number:09d}"
        checksum = sum(
            int(digit) * (1 if position % 2 == 0 else 3)
            for position, digit in enumerate(prefix)
        )
        keys.append(prefix + str((-checksum) % 10))
    return keys


def collision_counts(keys: list[str], base: int) -> tuple[int, int]:
    """Count consecutive keys sharing an already used home bucket."""
    mad = MAD(CAPACITY)
    division_used = [False] * CAPACITY
    mad_used = [False] * CAPACITY
    division_collisions = mad_collisions = 0
    for key in keys:
        code = polynomial_hash(key, base)
        division_index = code % CAPACITY
        mad_index = mad.index(code)
        division_collisions += division_used[division_index]
        mad_collisions += mad_used[mad_index]
        division_used[division_index] = True
        mad_used[mad_index] = True
    return division_collisions, mad_collisions


def measure(keys: list[str], misses: list[str]) -> list[Metrics]:
    """Measure the three methods using the same keys and division compression."""
    chaining = SeparateChainingHash(
        CAPACITY, compression=Compression.DIVISION, fixed_capacity=True
    )
    for isbn in keys:
        chaining.insert(Book(isbn, "", ""))

    results = [
        Metrics(
            "Separate Chaining",
            len(chaining),
            0,
            chaining.max_chain_length(),
            sum(chaining.lookup(key)[1] for key in keys) / len(keys),
            sum(chaining.lookup(key)[1] for key in misses) / len(misses),
        )
    ]

    for mode, label in (
        (ProbeMode.LINEAR, "Linear Probing"),
        (ProbeMode.QUADRATIC, "Quadratic Probing"),
    ):
        table = OpenAddressingHash(CAPACITY, mode, fixed_capacity=True)
        inserted = []
        for key in keys:
            if table.insert(key):
                inserted.append(key)
        results.append(
            Metrics(
                label,
                len(table),
                len(keys) - len(table),
                table.max_cluster_length(),
                sum(table.contains(key)[1] for key in inserted) / len(inserted),
                sum(table.contains(key)[1] for key in misses) / len(misses),
            )
        )
    return results


def load_target(percent: int) -> int:
    """Return the nearest whole key count for a target percentage."""
    return (CAPACITY * percent + 50) // 100


def write_csv(path: Path, rows: list[tuple[str, int, Metrics]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        output = writer(file)
        output.writerow((
            "target", "target_keys", "method", "inserted", "load",
            "max_length", "average_hit_probes", "average_miss_probes", "failed",
        ))
        for label, count, result in rows:
            output.writerow((
                label, count, result.method, result.inserted, result.load,
                result.max_length, result.average_hit_probes, result.average_miss_probes,
                result.failed,
            ))


def main() -> None:
    parser = ArgumentParser(description="Lab 4 benchmark")
    parser.add_argument("--csv", type=Path, metavar="PATH", help="write search metrics as CSV")
    args = parser.parse_args()

    max_count = load_target(LOAD_PERCENTAGES[-1])
    dataset = generate_isbns(max_count + SAMPLE_SIZE)
    keys, misses = dataset[:max_count], dataset[max_count:]

    print(f"Seed = {SEED} | Cədvəl ölçüsü = {CAPACITY} | {SAMPLE_SIZE} açar")
    print()
    print(f"{'Polinom sabiti':<17}{'Sadə qalıq':>13}{'MAD':>10}")
    for base in (1, 37):
        division, mad = collision_counts(keys[:SAMPLE_SIZE], base)
        print(f"{base:<17}{division:>13}{mad:>10}")

    print()
    print(
        f"{'Hədəf':<8}{'Üsul':<20}{'Açar':>6}{'λ':>9}{'Maks.':>7}"
        f"{'Tapılan':>10}{'Tapılmayan':>12}{'Uğursuz əlavə':>16}"
    )
    sizes = [("5000", SAMPLE_SIZE)]
    sizes.extend((f"{percent / 100:.2f}", load_target(percent)) for percent in LOAD_PERCENTAGES)
    rows = [
        (label, count, result)
        for label, count in sizes
        for result in measure(keys[:count], misses)
    ]
    for label, _, result in rows:
        print(
            f"{label:<8}{result.method:<20}{result.inserted:>6}{result.load:>9.4f}"
            f"{result.max_length:>7}{result.average_hit_probes:>10.3f}"
            f"{result.average_miss_probes:>12.3f}{result.failed:>16}"
        )
    if args.csv is not None:
        write_csv(args.csv, rows)


if __name__ == "__main__":
    main()
