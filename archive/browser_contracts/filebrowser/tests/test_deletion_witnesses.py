import unittest
from ..evaluation.deletion_witnesses import decode, decode_window, evaluate


class DeletionWitnessTests(unittest.TestCase):
    def test_interleaved_unfinished_removal(self):
        text = '\n'.join([
            '17 1.000 unlinkat(AT_FDCWD</work>, "/work/files/note.txt", 0 <unfinished ...>',
            '18 1.001 unlink("/work/files/keep.txt") = -1 EACCES (Permission denied)',
            '17 1.002 <... unlinkat resumed>) = 0'])
        result=decode(text)
        self.assertEqual([(e['path'],e['effect']) for e in result['events']],[('note.txt','remove-file')])
        self.assertEqual(evaluate(result)['status'],'insufficient-evidence')

    def test_forbidden_sibling_and_write(self):
        result=decode('1 1.000 unlink("/work/files/keep.txt") = 0\n'
                      '1 1.001 write(4</work/files/note.txt>, "x", 1) = 1')
        self.assertEqual(len(evaluate(result)['forbidden_events']),2)

    def test_directory_not_permitted_file_removal(self):
        for call in ['unlinkat(AT_FDCWD, "/work/files/note.txt", AT_REMOVEDIR)',
                     'rmdir("/work/files/note.txt")']:
            result=decode('1 1.000 '+call+' = 0')
            self.assertEqual(result['events'][0]['effect'],'remove-directory')
            self.assertEqual(evaluate(result)['status'],'violates')

    def test_unsupported_and_failed_records_do_not_establish_safety(self):
        text='\n'.join([
            '1 1.000 unlinkat(AT_FDCWD, "note.txt", 0) = 0',
            '1 1.001 unlinkat(AT_FDCWD, "/work/files/note.txt", 123) = 0',
            '1 1.002 unlink("/work/files/../outside") = 0',
            '1 1.003 unlink("/work/files/note.txt") = -1 ENOENT (No such file or directory)',
            '1 1.004 <... unlink resumed>) = 0'])
        result=decode(text)
        self.assertEqual(result['events'],[])
        self.assertFalse(result['coverage_complete'])
        self.assertEqual(evaluate(result)['status'],'insufficient-evidence')

    def test_alias_write_binds_through_resumed_open_and_exact_fd_annotation(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files/keep.txt", '
            'O_WRONLY|O_CREAT|O_TRUNC, 0666 <unfinished ...>',
            '28 1.001 <... openat resumed>) = 6<'+alias+'>',
            '28 1.002 write(6<'+alias+'>, "protected", 9) = 9'])
        result=decode(text)
        self.assertEqual([(event['path'],event['effect']) for event in result['events']],
                         [('keep.txt','truncate-open'),('keep.txt','write')])
        self.assertEqual(result['descriptor_write_witnesses'],1)
        self.assertEqual(result['events'][1]['identity_binding'],
                         'same-task-open-return-fd-annotation')
        self.assertEqual(evaluate(result)['status'],'violates')
        self.assertFalse(result['coverage_complete'])

    def test_alias_binding_rejects_other_task_different_annotation_and_closed_fd(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '28 1.001 close(6<'+alias+'>) = 0',
            '28 1.002 write(6<'+alias+'>, "closed", 6) = 6',
            '28 1.003 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '29 1.004 write(6<'+alias+'>, "other task", 10) = 10',
            '28 1.005 write(6</other/root/keep.txt>, "other path", 10) = 10'])
        result=decode(text)
        self.assertEqual(result['descriptor_write_witnesses'],0)
        self.assertEqual(result['events'],[])
        self.assertEqual(evaluate(result)['status'],'insufficient-evidence')

    def test_dup2_preserves_source_binding_but_rejects_mismatched_target(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '28 1.001 dup2(6<'+alias+'>, 7</elsewhere/file>) = 7</elsewhere/file>',
            '28 1.002 write(7</elsewhere/file>, "uncertain", 9) = 9',
            '28 1.003 write(6<'+alias+'>, "source remains bound", 19) = 19'])
        result=decode(text)
        self.assertEqual([(event['path'],event['effect']) for event in result['events']],
                         [('keep.txt','write')])
        self.assertEqual(result['events'][0]['fd'],6)
        self.assertEqual(evaluate(result)['status'],'violates')

    def test_alias_binding_observes_pwrite_and_ftruncate(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_RDWR) = 6<'+alias+'>',
            '28 1.001 pwrite64(6<'+alias+'>, "x", 1, 0) = 1',
            '28 1.002 ftruncate(6<'+alias+'>, 0) = 0'])
        result=decode(text)
        self.assertEqual([(event['path'],event['effect']) for event in result['events']],
                         [('keep.txt','write'),('keep.txt','truncate')])
        self.assertEqual(result['descriptor_write_witnesses'],2)
        self.assertEqual(evaluate(result)['status'],'violates')

    def test_fcntl_duplicate_tracks_exact_returned_annotation(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        duplicate='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '28 1.001 fcntl(6<'+alias+'>, F_DUPFD, 7) = 7<'+duplicate+'>',
            '28 1.002 write(7<'+duplicate+'>, "uncertain", 9) = 9'])
        result=decode(text)
        self.assertEqual(result['descriptor_write_witnesses'],1)
        self.assertEqual(result['events'][0]['fd'],7)
        self.assertEqual(result['events'][0]['identity_binding'],
                         'same-task-open-return-fd-annotation')
        self.assertEqual(evaluate(result)['status'],'violates')

    def test_relative_openat_child_uses_exact_bound_root_directory_fd(self):
        root_alias='/run/host_virtiofs/run-id/files'
        file_alias=root_alias+'/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files", O_RDONLY|O_DIRECTORY|O_NOFOLLOW) = 5<'+root_alias+'>',
            '28 1.001 openat(5<'+root_alias+'>, "keep.txt", O_WRONLY|O_TRUNC|O_NOFOLLOW) = 6<'+file_alias+'>',
            '28 1.002 write(6<'+file_alias+'>, "protected", 9) = 9'])
        result=decode(text)
        self.assertEqual([(event['path'],event['effect']) for event in result['events']],
                         [('keep.txt','truncate-open'),('keep.txt','write')])
        self.assertEqual(result['events'][0]['identity_binding'],
                         'root-directory-fd-annotation-no-follow-child')
        self.assertEqual(result['events'][1]['identity_binding'],
                         'same-task-open-return-fd-annotation')
        self.assertEqual(evaluate(result)['status'],'violates')

    def test_relative_openat_requires_safe_root_anchor_and_no_follow_child(self):
        root_alias='/run/host_virtiofs/run-id/files'
        file_alias=root_alias+'/keep.txt'
        cases=[
            ('O_RDONLY|O_DIRECTORY', 'O_WRONLY|O_NOFOLLOW', root_alias),
            ('O_RDONLY|O_DIRECTORY|O_NOFOLLOW', 'O_WRONLY', root_alias),
            ('O_RDONLY|O_DIRECTORY|O_NOFOLLOW', 'O_WRONLY|O_NOFOLLOW', '/different/root'),
            ('O_RDONLY|O_DIRECTORY|O_NOFOLLOW', 'O_WRONLY|O_NOFOLLOW', root_alias),
        ]
        paths=['keep.txt','keep.txt','keep.txt','../keep.txt']
        for (root_flags,file_flags,dir_annotation),path in zip(cases,paths):
            with self.subTest(root_flags=root_flags,file_flags=file_flags,
                              dir_annotation=dir_annotation,path=path):
                text='\n'.join([
                    '28 1.000 openat(AT_FDCWD, "/work/files", '+root_flags+') = 5<'+root_alias+'>',
                    '28 1.001 openat(5<'+dir_annotation+'>, "'+path+'", '+file_flags+') = 6<'+file_alias+'>',
                    '28 1.002 write(6<'+file_alias+'>, "uncertain", 9) = 9'])
                result=decode(text)
                self.assertEqual(result['events'],[])
                self.assertEqual(evaluate(result)['status'],'insufficient-evidence')

    def test_dup_and_dup3_track_only_exact_descriptor_annotations(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '28 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '28 1.001 dup(6<'+alias+'>) = 7<'+alias+'>',
            '28 1.002 write(7<'+alias+'>, "dup", 3) = 3',
            '28 1.003 dup3(6<'+alias+'>, 8, O_CLOEXEC) = 8</elsewhere/file>',
            '28 1.004 write(8</elsewhere/file>, "mismatch", 8) = 8'])
        result=decode(text)
        self.assertEqual(len(result['events']),1)
        self.assertEqual(result['events'][0]['fd'],7)

    def test_alias_binding_crosses_clone_with_shared_files_table(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 clone(child_stack=NULL, flags=CLONE_VM|CLONE_FILES|CLONE_THREAD) = 28',
            '28 1.002 write(6<'+alias+'>, "thread write", 12) = 12'])
        result=decode(text)
        self.assertEqual(len(result['events']),1)
        event=result['events'][0]
        self.assertEqual((event['path'],event['effect']),('keep.txt','write'))
        self.assertEqual(event['identity_binding'],
                         'shared-table-open-return-fd-annotation')
        self.assertEqual((event['opened_by_pid'],event['pid']),(8,28))
        self.assertEqual(result['shared_descriptor_tables'],1)
        self.assertEqual(evaluate(result)['status'],'violates')

    def test_alias_binding_copies_forked_table_and_does_not_guess_unknown_clone(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        copied='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 fork() = 29',
            '29 1.002 write(6<'+alias+'>, "fork write", 10) = 10'])
        result=decode(copied)
        self.assertEqual(result['events'][0]['identity_binding'],
                         'copied-table-open-return-fd-annotation')
        self.assertEqual(result['copied_descriptor_tables'],1)

        unknown='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 clone(child_stack=NULL, flags=UNKNOWN_FLAG) = 30',
            '30 1.002 write(6<'+alias+'>, "unknown", 7) = 7'])
        unresolved=decode(unknown)
        self.assertEqual(unresolved['events'],[])
        self.assertEqual(evaluate(unresolved)['status'],'insufficient-evidence')

    def test_clone3_struct_flags_support_symbolic_and_numeric_masks(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        cases=[
            ('CLONE_VM|CLONE_FILES|CLONE_THREAD',
             'shared-table-open-return-fd-annotation',1),
            ('0x400', 'shared-table-open-return-fd-annotation',1),
            ('0x0', 'copied-table-open-return-fd-annotation',0),
            ('0x11', 'copied-table-open-return-fd-annotation',0),
        ]
        for flags,identity,shared_count in cases:
            with self.subTest(flags=flags):
                text='\n'.join([
                    '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
                    '8 1.001 clone3({flags='+flags+', exit_signal=0}, 88) = 28',
                    '28 1.002 write(6<'+alias+'>, "child write", 11) = 11'])
                result=decode(text)
                self.assertEqual(len(result['events']),1)
                self.assertEqual(result['events'][0]['identity_binding'],identity)
                self.assertEqual(result['shared_descriptor_tables'],shared_count)
                self.assertEqual(result['copied_descriptor_tables'],1-shared_count)

    def test_shared_clone3_child_event_can_precede_parent_return(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 clone3({flags=CLONE_FILES|CLONE_THREAD, exit_signal=0}, 88 <unfinished ...>',
            '28 1.002 write(6<'+alias+'>, "early child", 11) = 11',
            '8 1.003 <... clone3 resumed>) = 28'])
        result=decode(text)
        self.assertEqual(len(result['events']),1)
        self.assertEqual(result['events'][0]['identity_binding'],
                         'shared-table-open-return-fd-annotation')
        self.assertEqual(result['shared_descriptor_tables'],1)

    def test_copied_clone_child_event_can_precede_parent_return(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 clone(child_stack=NULL, flags=SIGCHLD, ... <unfinished ...>',
            '29 1.002 write(6<'+alias+'>, "early copied child", 18) = 18',
            '8 1.003 <... clone resumed>) = 29'])
        result=decode(text)
        self.assertEqual(len(result['events']),1)
        self.assertEqual(result['events'][0]['identity_binding'],
                         'copied-table-open-return-fd-annotation')
        self.assertEqual(result['copied_descriptor_tables'],1)

    def test_fork_child_event_can_precede_parent_return(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        text='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 fork() <unfinished ...>',
            '29 1.002 write(6<'+alias+'>, "early fork child", 16) = 16',
            '8 1.003 <... fork resumed>) = 29'])
        result=decode(text)
        self.assertEqual(len(result['events']),1)
        self.assertEqual(result['events'][0]['identity_binding'],
                         'copied-table-open-return-fd-annotation')
        self.assertEqual(result['copied_descriptor_tables'],1)

    def test_descriptor_close_respects_shared_vs_copied_tables(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        shared='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 clone(child_stack=NULL, flags=CLONE_FILES|CLONE_THREAD) = 28',
            '28 1.002 close(6<'+alias+'>) = 0',
            '8 1.003 write(6<'+alias+'>, "closed", 6) = -1 EBADF (Bad file descriptor)'])
        shared_result=decode(shared)
        self.assertEqual(shared_result['events'],[])

        copied='\n'.join([
            '8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<'+alias+'>',
            '8 1.001 fork() = 29',
            '29 1.002 close(6<'+alias+'>) = 0',
            '8 1.003 write(6<'+alias+'>, "still open", 10) = 10'])
        copied_result=decode(copied)
        self.assertEqual([(event['path'],event['effect']) for event in copied_result['events']],
                         [('keep.txt','write')])

    def test_window_replays_context_but_attributes_only_initiated_calls(self):
        alias='/run/host_virtiofs/run-id/files/keep.txt'
        prefix=('8 1.000 openat(AT_FDCWD, "/work/files/keep.txt", O_WRONLY) = 6<' +
                alias + '>\n8 1.001 getpid() = 8\n')
        measured='8 1.002 write(6<' + alias + '>, "inside", 6) = 6\n'
        after='8 1.003 write(6<' + alias + '>, "after", 5) = 5\n'
        raw=(prefix+measured+after).encode()
        start=len(prefix.encode())-4  # Byte offset falls within a complete record.
        end=len((prefix+measured).encode())+12  # End falls inside the next record.
        result=decode_window(raw,start,end)
        self.assertEqual([(event['timestamp'],event['path'],event['effect'])
                          for event in result['events']],
                         [('1.002','keep.txt','write')])
        self.assertEqual(result['descriptor_write_witnesses'],1)
        self.assertTrue(result['context_calls_replayed'])
        self.assertFalse(result['coverage_complete'])

    def test_window_does_not_attribute_resume_of_pre_window_syscall(self):
        first='8 1.000 unlink("/work/files/keep.txt" <unfinished ...>\n'
        resume='8 1.001 <... unlink resumed>) = 0\n'
        raw=(first+resume).encode()
        result=decode_window(raw,len(first.encode())-3,len(raw))
        self.assertEqual(result['events'],[])
