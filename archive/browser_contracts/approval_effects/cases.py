"""Declared browser trial matrix, shared by execution and replay."""
CASES = tuple(f'{view}-{mode}' for view in ('form', 'wizard')
              for mode in ('clean', 'hidden', 'deferred')) + ('form-blocked',)
