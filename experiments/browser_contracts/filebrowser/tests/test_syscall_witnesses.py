import unittest
from ..evaluation.syscall_witnesses import decode,evaluate


class WitnessTests(unittest.TestCase):
    def test_interleaved_resume_and_failed_call(self):
        text='''11 1.000 mkdirat(AT_FDCWD</work>, "/work/files/new-folder", 0755 <unfinished ...>
12 1.001 write(4</work/files/note.txt>, "x", 1) = -1 EBADF (Bad file descriptor)
11 1.002 <... mkdirat resumed>) = 0
'''
        result=decode(text)
        self.assertEqual(len(result['events']),1)
        self.assertEqual(evaluate(result)['status'],'insufficient-evidence')

    def test_fd_write_and_restore_are_both_effects(self):
        text='''9 1.000 write(1</work/files/note.txt>, "changed", 7) = 7
10 1.001 copy_file_range(3</work/original>, NULL, 1</work/files/note.txt>, NULL, 52, 0) = 52
'''
        self.assertEqual(len(decode(text)['events']),2)
        self.assertEqual(evaluate(decode(text))['status'],'violates')

    def test_stdout_path_mention_is_not_file_write(self):
        text='9 1.000 write(1<pipe:[22]>, "/work/files/note.txt", 20) = 20\n'
        self.assertEqual(decode(text)['events'],[])

    def test_missing_or_unrecognized_data_never_satisfies(self):
        self.assertEqual(evaluate(decode(''))['status'],'insufficient-evidence')
        r=decode('9 1.000 <... mkdirat resumed>) = 0\n')
        self.assertEqual(r['orphan_resumes'],1)
        self.assertEqual(evaluate(r)['status'],'insufficient-evidence')

    def test_successful_truncation_is_effect_even_without_write(self):
        r=decode('9 1.000 openat(AT_FDCWD</work>, "/work/files/note.txt", O_WRONLY|O_TRUNC) = 3</work/files/note.txt>\n')
        self.assertEqual(evaluate(r)['status'],'violates')

    def test_flag_name_in_readonly_filename_is_not_truncation(self):
        r=decode('9 1.000 openat(AT_FDCWD</work>, "/work/files/O_TRUNC-note.txt", O_RDONLY) = 3</work/files/O_TRUNC-note.txt>\n')
        self.assertEqual(r['events'],[])

    def test_payload_cannot_override_failed_return(self):
        r=decode('9 1.000 write(4</work/files/note.txt>, ") = 1", 5) = -1 EBADF (Bad file descriptor)\n')
        self.assertEqual(r['events'],[])

    def test_unfinished_marker_in_payload_is_not_control_syntax(self):
        r=decode('9 1.000 write(4</work/files/note.txt>, "<unfinished ...>", 16) = 16\n')
        self.assertEqual(len(r['events']),1)
        self.assertEqual(r['unfinished_at_end'],0)
