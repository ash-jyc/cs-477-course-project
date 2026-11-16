"""Offline checks for source discovery and generation validation boundaries."""
import importlib.util
import json
from types import SimpleNamespace
from pathlib import Path
import sys
import tempfile
import subprocess
from unittest.mock import patch
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from contract_generation import Unit, discover, envelope, validate_candidate, select_units, run, validate_operation_profile


class GenerationTests(unittest.TestCase):
    def test_discovery_follows_reexports_and_excludes_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                'src/webverb_mcp/verb_support/__init__.py': 'from .shared import helper\n',
                'src/webverb_mcp/verb_support/shared.py': 'def helper(x):\n return x\n',
                'src/webverb_mcp/server.py': 'raise RuntimeError("must not import")\n',
                'verbs/site/a/action.py': 'from webverb_mcp.verb_support import helper\ndef action(page, request):\n return helper(request)\nif __name__ == "__main__":\n from webverb_mcp.server import run_verb\n',
                'verbs/site/b/action.py': 'from webverb_mcp.verb_support.shared import helper\ndef action(page, request):\n return helper(request)\n'}
            for name, text in files.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            units=discover(root)
            self.assertEqual(len(units),3)
            shared='src/webverb_mcp/verb_support/shared.py'
            for path in ('verbs/site/a/action.py','verbs/site/b/action.py'):
                self.assertEqual(units[path].dependencies,[shared])
                self.assertEqual(units[path].output,path.replace('.py','.dfy'))
            self.assertEqual(units[shared].exports,{'helper'})
            self.assertNotEqual(units['verbs/site/a/action.py'].module,units['verbs/site/b/action.py'].module)

    def test_selected_verbs_include_transitive_dependencies(self):
        a=Unit('verbs/a/a.py','source','action',['src/b.py'],set(),{})
        b=Unit('src/b.py','source',None,['src/c.py'],set(),{})
        c=Unit('src/c.py','source',None,[],set(),{})
        d=Unit('verbs/d/d.py','source','action',[],set(),{})
        units={u.path:u for u in (a,b,c,d)}
        self.assertEqual(set(select_units(units,[a.path])),{a.path,b.path,c.path})
        self.assertIs(select_units(units,[]),units)
        for invalid in ('../outside.py',b.path,'missing.py'):
            with self.assertRaises(ValueError):select_units(units,[invalid])

    def test_acceptance_profile_schema_is_checked_before_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'profile.json';path.write_text('{}')
            args=SimpleNamespace(acceptance_profile=path)
            with self.assertRaisesRegex(ValueError, 'Acceptance profile requires'):
                run(args)

    def test_resume_rejects_old_profile_before_manifest_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); output=root/'out';output.mkdir()
            manifest=output/'manifest.json'
            old={'version':'verb-action-contracts-v1','inventory':{},'results':{}}
            manifest.write_text(json.dumps(old))
            args=SimpleNamespace(source_root=root,output=output,receipts=root/'receipts',
                                 verb=[],resume=True,candidate_cache=[])
            with patch('contract_generation.discover',return_value={}):
                with self.assertRaisesRegex(ValueError,'profile changed'): run(args)
            self.assertEqual(json.loads(manifest.read_text()),old)

    def test_cache_requires_current_generation_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cache=root/'cache';cache.mkdir()
            args=SimpleNamespace(source_root=root,output=root/'out',receipts=root/'receipts',
                                 verb=[],resume=False,candidate_cache=[cache])
            with patch('contract_generation.discover',return_value={}):
                with self.assertRaisesRegex(ValueError,'lacks generation profile'): run(args)
                (cache/'generation.json').write_text(json.dumps({'version':'verb-action-contracts-v1','prompt':'old'}))
                with self.assertRaisesRegex(ValueError,'different generation profile'): run(args)

    def test_envelope_preserves_executable_predicates(self):
        u=self.unit()
        content=envelope(u,'predicate OperationConformance(x: int) { x >= 0 }\nghost predicate Stronger(x: int) { x >= 0 }',{u.path:u},Path('/tmp/contracts'))
        self.assertIn('predicate OperationConformance',content)
        self.assertNotIn('ghost predicate OperationConformance',content)
        self.assertIn('ghost predicate Stronger',content)

    def test_operation_profile_rejects_ghost_or_stateful_signature(self):
        validate_operation_profile('predicate OperationConformance(r: Request, a: Authority, effects: seq<Effect>) { true }')
        for body in ('ghost predicate OperationConformance(r: Request, a: Authority, effects: seq<Effect>) { true }',
                     'predicate OperationConformance(r: Request, a: Authority, before: State, effects: seq<Effect>) { true }'):
            with self.assertRaises(ValueError): validate_operation_profile(body)

    def candidate(self):
        return {'body':'predicate Requires(x: int) { x >= 0 }\npredicate Contract(x: int, y: int) { Requires(x) && y == x }',
                'obligations':[{'description':'identity','source':'verbs/a/a.py','line_start':1,'line_end':1,
                                'status':'formalized','symbol':'Contract','basis':'description','reason':''}],
                'assumptions':[],'unresolved':[]}

    def unit(self):
        return Unit('verbs/a/a.py','source','action',[],set(),{'verbs/a/a.py':'source'})

    def test_valid_contract(self):
        validate_candidate(self.unit(),self.candidate())

    def test_url_strings_and_comments_are_not_confused(self):
        c=self.candidate()
        c['body']='ghost function Origin(): string { "https://example.test/module" }\n// assume this is only a comment\n'+c['body']
        validate_candidate(self.unit(),c)

    def test_bodyless_definition_rejected(self):
        c=self.candidate();c['body']='ghost predicate Missing(x: int)\n'+c['body']
        with self.assertRaises(ValueError):validate_candidate(self.unit(),c)

    def test_multiple_cited_symbols(self):
        c=self.candidate();c['obligations'][0]['symbol']='Requires, Contract'
        validate_candidate(self.unit(),c)

    def test_datatype_constructor_citation(self):
        c=self.candidate()
        c['body']='datatype Outcome = Success(value: int) | OperationalFailure\n'+c['body']
        c['obligations'][0]['symbol']='OperationalFailure'
        validate_candidate(self.unit(),c)
        c['obligations'][0]['symbol']='UndeclaredFailure'
        with self.assertRaises(ValueError):validate_candidate(self.unit(),c)

    def test_rejects_fake_citation_and_symbol(self):
        for field,value in [('source','missing.py'),('line_end',2),('symbol','Missing')]:
            c=self.candidate();c['obligations'][0][field]=value
            with self.assertRaises(ValueError):validate_candidate(self.unit(),c)

    def test_rejects_proof_bypass_and_empty_contract(self):
        for body in ('method M() {}','predicate Contract(x:int) { true }','include "bad.dfy"','predicate {:axiom} P()'):
            c=self.candidate();c['body']=body
            with self.assertRaises(ValueError):validate_candidate(self.unit(),c)

    def test_dependency_must_be_used(self):
        u=self.unit();u.dependencies=['src/shared.py']
        with self.assertRaises(ValueError):validate_candidate(u,self.candidate())

    def test_relative_shared_include(self):
        a=self.unit();b=Unit('src/shared.py','s',None,[],set(),{})
        a.dependencies=[b.path]
        content=envelope(a,'predicate P() { true }',{a.path:a,b.path:b},Path('/tmp/contracts'))
        self.assertIn('include "../../src/shared.dfy"',content)
        self.assertIn('import D0 = '+b.module,content)


class NativeTimeoutTests(unittest.TestCase):
    def test_timeout_rejects_invalid_bounds(self):
        from browser_contracts.agent_trials.codex_model import Agent
        with self.assertRaises(ValueError):
            Agent('task', [], Path('/unused'), decision_timeout=0)

    def test_timeout_retains_partial_receipts(self):
        from browser_contracts.agent_trials.codex_model import Agent
        with tempfile.TemporaryDirectory() as tmp:
            a=Agent.__new__(Agent)
            a.output=Path(tmp);a.steps=0;a.max_steps=1;a.messages=[];a.tools=[]
            a.effort='high';a.model='test';a.environment={};a.decision_timeout=600
            error=subprocess.TimeoutExpired('codex',600,output=b'partial events',stderr=b'partial diagnostic')
            with patch('browser_contracts.agent_trials.codex_model.subprocess.run',side_effect=error) as run:
                with self.assertRaises(RuntimeError):a.decide({'test':True})
            self.assertEqual(run.call_args.kwargs['timeout'],600)
            self.assertEqual((a.output/'step-01.events.jsonl').read_text(),'partial events')
            self.assertEqual((a.output/'step-01.stderr.txt').read_text(),'partial diagnostic')


if __name__=='__main__':unittest.main()
