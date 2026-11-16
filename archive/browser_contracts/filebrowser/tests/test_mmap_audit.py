import unittest

from ..observation.mmap_audit import audit


class MmapAuditTests(unittest.TestCase):
    def test_tracks_shared_file_mapping_protection_and_remap(self):
        text='\n'.join([
            '7 1.000 mmap(NULL, 4096, PROT_READ, MAP_SHARED, 6</opaque>, 0) = 0x1000',
            '7 1.001 mprotect(0x1000, 4096, PROT_READ|PROT_WRITE) = 0',
            '7 1.002 mremap(0x1000, 4096, 8192, MREMAP_MAYMOVE) = 0x3000',
            '7 1.003 mprotect(0x3000, 8192, PROT_READ|PROT_WRITE) = 0',
            '7 1.004 msync(0x3000, 8192, MS_SYNC) = 0'])
        result=audit(text)
        self.assertEqual(result['successful_mmaps'],1)
        self.assertEqual(result['shared_file_mmaps'],1)
        self.assertEqual(result['initially_writable_shared_file_mmaps'],0)
        self.assertEqual(result['successful_writable_mprotect'],2)
        self.assertEqual(result['writable_mprotect_overlaps_shared_file_map'],2)
        self.assertEqual(result['mremap_old_range_overlaps_shared_file_map'],1)
        self.assertEqual(result['successful_msync'],1)

    def test_private_and_anonymous_maps_do_not_count_as_shared_file_maps(self):
        text='\n'.join([
            '3 2.000 mmap(NULL, 4096, PROT_READ|PROT_WRITE, MAP_PRIVATE, 4</opaque>, 0) = 0x2000',
            '3 2.001 mmap(NULL, 4096, PROT_READ|PROT_WRITE, MAP_SHARED|MAP_ANONYMOUS, -1, 0) = 0x3000',
            '3 2.002 mmap(NULL, 4096, PROT_READ|PROT_WRITE, MAP_SHARED, 5</opaque>, 0) = 0x4000'])
        result=audit(text)
        self.assertEqual(result['successful_mmaps'],3)
        self.assertEqual(result['file_backed_mmaps'],2)
        self.assertEqual(result['shared_file_mmaps'],1)
        self.assertEqual(result['initially_writable_shared_file_mmaps'],1)

    def test_reassembles_unfinished_mapping_before_auditing(self):
        text='\n'.join([
            '3 3.000 mmap(NULL, 4096, PROT_READ, MAP_SHARED, 5</opaque>, <unfinished ...>',
            '3 3.001 <... mmap resumed>0) = 0x5000'])
        result=audit(text)
        self.assertEqual(result['successful_mmaps'],1)
        self.assertEqual(result['shared_file_mmaps'],1)


if __name__ == '__main__':
    unittest.main()
