"""Native decision boundary tests with authored CLI responses; no model calls."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from .codex_model import Agent


class CodexDecisionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        (self.root/'.codex').mkdir()
        (self.root/'.codex/config.toml').write_text('model = "test-configured-model"\n')
        with patch('pathlib.Path.home',return_value=self.root), patch('subprocess.check_output',return_value='codex test'):
            self.agent=Agent('Synthetic test',[],self.root/'receipt')
        self.extra=[]; self.returncode=0; self.name='finish'

    def tearDown(self): self.temp.cleanup()

    def invoke(self,command,**kwargs):
        self.command=command
        response={'name':self.name,'arguments_json':'{"message":"done"}'}
        Path(command[command.index('--output-last-message')+1]).write_text(json.dumps(response))
        events=[{'type':'item.completed','item':{'type':'agent_message','text':json.dumps(response)}},
                {'type':'turn.completed'}]+self.extra
        return subprocess.CompletedProcess(command,self.returncode,'\n'.join(json.dumps(e) for e in events),'')

    def test_native_config_and_response_retained(self):
        with patch('subprocess.run',side_effect=self.invoke):
            name,args,call=self.agent.decide({'status':'ready'})
        self.assertEqual((name,args),('finish',{'message':'done'}))
        self.assertIn('features.shell_tool=false',self.command)
        self.assertIn('test-configured-model',self.command)
        self.assertTrue((self.root/'receipt/step-01.events.jsonl').exists())

    def test_failed_cli_has_no_fallback(self):
        self.returncode=1
        with patch('subprocess.run',side_effect=self.invoke) as run, self.assertRaises(RuntimeError):
            self.agent.decide({})
        self.assertEqual(run.call_count,1)

    def test_unexpected_tool_use_rejected(self):
        self.extra=[{'type':'item.completed','item':{'type':'command_execution','command':'cat backend'}}]
        with patch('subprocess.run',side_effect=self.invoke), self.assertRaises(RuntimeError):
            self.agent.decide({})

    def test_unknown_action_rejected(self):
        import jsonschema
        self.name='invented'
        with patch('subprocess.run',side_effect=self.invoke), self.assertRaises(jsonschema.ValidationError):
            self.agent.decide({})
