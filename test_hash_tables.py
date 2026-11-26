import unittest

from hash_tables import Book, OpenAddressingHash, ProbeMode, SeparateChainingHash, SlotStatus
from hashing import Compression, MAD, is_prime, polynomial_hash


class HashFunctionTests(unittest.TestCase):
    def test_horner_and_mad(self):
        self.assertEqual(polynomial_hash("ABC", 1), 65 + 66 + 67)
        self.assertEqual(polynomial_hash("ABC"), 65 * 37**2 + 66 * 37 + 67)
        mad = MAD(11)
        self.assertTrue(is_prime(mad.prime))
        self.assertGreater(mad.prime, 11)
        self.assertTrue(1 <= mad.multiplier < mad.prime)
        self.assertTrue(0 <= mad.offset < mad.prime)
        code = polynomial_hash("9781234567897")
        self.assertEqual(mad.index(code), ((mad.multiplier * code + mad.offset) % mad.prime) % 11)


class SeparateChainingTests(unittest.TestCase):
    def test_growth_and_shrink_preserve_books_in_both_modes(self):
        for compression in Compression:
            with self.subTest(compression=compression):
                table = SeparateChainingHash(5, compression)
                books = [Book(str(i), f"Kitab {i}", "Müəllif", False) for i in range(5)]
                for book in books[:4]:
                    self.assertTrue(table.insert(book))
                self.assertEqual(table.capacity, 5)
                self.assertTrue(table.insert(books[4]))
                self.assertEqual(table.capacity, 11)
                self.assertEqual(len(table), 5)
                self.assertFalse(table.insert(books[4]))
                self.assertFalse(table.remove("missing"))
                for book in books[:2]:
                    self.assertTrue(table.remove(book.isbn))
                self.assertEqual(table.capacity, 11)
                self.assertTrue(table.remove(books[2].isbn))
                self.assertEqual(table.capacity, 5)
                self.assertAlmostEqual(table.load_factor(), 0.4)
                self.assertIsNone(table.find_by_isbn(books[2].isbn))
                for book in books[3:]:
                    self.assertEqual(table.find_by_isbn(book.isbn), book)

    def test_collision_and_probe_counts(self):
        table = SeparateChainingHash(5, Compression.DIVISION)
        self.assertTrue(table.insert(Book("a", "Birinci", "Müəllif")))
        second = Book("f", "İkinci", "Müəllif")
        self.assertTrue(table.insert(second))
        self.assertEqual(table.max_chain_length(), 2)
        self.assertEqual(table.lookup("f"), (second, 2))
        self.assertEqual(table.lookup("k"), (None, 2))


class OpenAddressingTests(unittest.TestCase):
    def test_tombstone_preserves_lookup_and_allows_reuse(self):
        for mode in ProbeMode:
            with self.subTest(mode=mode):
                table = OpenAddressingHash(7, mode)
                for key in ("a", "h", "o"):
                    self.assertTrue(table.insert(key))
                self.assertEqual(table.contains("o"), (True, 3))
                self.assertTrue(table.remove("a"))
                self.assertEqual(table.contains("o"), (True, 3))
                self.assertFalse(table.insert("o"))
                self.assertFalse(table.remove("a"))
                self.assertTrue(table.insert("v"))
                self.assertEqual(table.contains("v"), (True, 1))

    def test_quadratic_positions_and_full_sequence_at_fixed_capacity(self):
        table = OpenAddressingHash(7, ProbeMode.QUADRATIC, fixed_capacity=True)
        self.assertEqual(list(table._positions("a")), [6, 0, 3, 1])
        for key in ("a", "h", "o", "v"):
            self.assertTrue(table.insert(key))
        self.assertEqual(table.contains("}"), (False, 4))
        self.assertFalse(table.insert("}"))
        self.assertTrue(table.remove("a"))
        self.assertTrue(table.insert("}"))
        self.assertEqual(table.contains("}"), (True, 1))

    def test_quadratic_search_crosses_several_deleted_slots(self):
        table = OpenAddressingHash(7, ProbeMode.QUADRATIC, fixed_capacity=True)
        for key in ("a", "h", "o", "v"):
            self.assertTrue(table.insert(key))
        for key in ("a", "h", "o"):
            self.assertTrue(table.remove(key))

        self.assertEqual(table.contains("v"), (True, 4))
        self.assertFalse(table.insert("v"))
        self.assertTrue(table.insert("}"))
        self.assertEqual(table.contains("}"), (True, 1))
        self.assertEqual(table.contains("v"), (True, 4))
        self.assertEqual(len(table), 2)

    def test_growth_purges_deleted_slots(self):
        for mode in ProbeMode:
            with self.subTest(mode=mode):
                table = OpenAddressingHash(5, mode)
                self.assertTrue(table.insert("a"))
                self.assertTrue(table.insert("f"))
                self.assertEqual(table.capacity, 5)
                self.assertTrue(table.remove("a"))
                self.assertTrue(table.insert("b"))
                self.assertTrue(table.insert("c"))
                self.assertEqual(table.capacity, 11)
                self.assertEqual(len(table), 3)
                self.assertTrue(all(slot.status is not SlotStatus.DELETED for slot in table._slots))
                self.assertTrue(all(table.contains(key)[0] for key in ("f", "b", "c")))
                self.assertFalse(table.contains("a")[0])

    def test_linear_cluster_wraps_around_the_end(self):
        table = OpenAddressingHash(7, ProbeMode.LINEAR)
        for key in ("a", "h", "o"):
            table.insert(key)
        self.assertEqual(table.max_cluster_length(), 3)


if __name__ == "__main__":
    unittest.main()
