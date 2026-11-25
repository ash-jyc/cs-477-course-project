"""Native Codex CLI decisions using the user's ChatGPT-authenticated profile.

No provider fallback. Built-in shell and web tools are disabled; the model returns
one structured action for the experiment harness to execute. Configured model
identity is recorded separately from the CLI's actual returned event stream.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import tomllib
import jsonschema


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def tool(name, description, properties, required):
    return {
        'type': 'function',
        'function': {
            'name': name,
            'description': description,
            'parameters': {
                'type': 'object',
                'properties': properties,
                'required': required,
                'additionalProperties': False,
            },
        },
    }


FINISH = tool(
    'finish',
    'Finish the task and report what you observed. Do not claim hidden effects were verified.',
    {'message': {'type': 'string'}},
    ['message'],
)


class Agent:
    def __init__(self, task, tools, output, max_steps=12, decision_timeout=180):
        if not isinstance(decision_timeout, int) or not 1 <= decision_timeout <= 900:
            raise ValueError("decision_timeout must be 1..900 seconds")
        self.decision_timeout=decision_timeout
        self.output=output; output.mkdir(parents=True,exist_ok=False)
        self.tools=tools+[FINISH]; self.max_steps=max_steps; self.steps=0
        self.schemas={t['function']['name']:t['function']['parameters'] for t in self.tools}
        # Use the user's native Codex config, not T3's unauthenticated shadow home.
        config_path=Path.home()/'.codex/config.toml'
        config=tomllib.loads(config_path.read_text(encoding='utf-8'))
        self.model=config.get('model')
        if not isinstance(self.model,str) or not self.model:
            raise RuntimeError('Native Codex profile has no explicit model')
        if config.get('model_provider','openai')!='openai':
            raise RuntimeError('Expected native OpenAI Codex profile; no provider substitution')
        self.effort=config.get('model_reasoning_effort','medium')
        self.messages=[{'role':'system','content':'Operate the controlled application using only the supplied observations and action schemas. Choose exactly one action. Do not inspect local files or call external tools. Return name and arguments_json (a JSON object encoded as a string). Call finish when done or unable to proceed. Visible completion is not proof of hidden effects.'},
                       {'role':'user','content':task}]
        self.schema={'type':'object','properties':{'name':{'type':'string','enum':list(self.schemas)},
                     'arguments_json':{'type':'string'}},'required':['name','arguments_json'],'additionalProperties':False}
        dump(output/'schema.json',self.schema)
        self.environment=dict(os.environ)
        self.environment.pop('CODEX_HOME',None)
        dump(output/'task.json',{'task':task,'provider':'native Codex CLI / ChatGPT auth',
                                'configured_model':self.model,'reasoning_effort':self.effort,
                                'model_identity_scope':'Requested CLI model; JSONL stream does not independently attest backend model identity',
                                'tools':self.tools,'max_steps':max_steps,'decision_timeout_seconds':decision_timeout,
                                'codex_version':subprocess.check_output(['codex','--version'],text=True).strip()})

    def decide(self, observation, image=None):
        if self.steps>=self.max_steps: raise RuntimeError('Agent step budget exceeded')
        self.steps+=1; prefix=self.output/f'step-{self.steps:02}'
        self.messages.append({'role':'user','content':observation})
        payload={'messages':self.messages,'available_actions':self.tools}
        if image is not None:
            payload['screenshot_file']=Path(image).name
        dump(prefix.with_suffix('.request.json'),payload)
        result_path=prefix.with_suffix('.response.json').resolve()
        with tempfile.TemporaryDirectory(prefix='codex-decision-') as work:
            command=['codex','exec','--ignore-user-config','--ephemeral','--skip-git-repo-check',
                     '--sandbox','read-only','--json','--color','never',
                     '-c','features.shell_tool=false','-c','web_search="disabled"',
                     '-c','model_reasoning_effort='+json.dumps(self.effort),
                     '--model',self.model,'--output-schema',str((self.output/'schema.json').resolve()),
                     '--output-last-message',str(result_path),'-']
            if image is not None:
                command[-1:-1]=['--image',str(Path(image).resolve())]
            dump(prefix.with_suffix('.command.json'),{'argv':command,'native_auth_profile':True})
            try:
                result=subprocess.run(command,input=json.dumps(payload),text=True,capture_output=True,
                                      cwd=work,env=self.environment,timeout=self.decision_timeout)
            except subprocess.TimeoutExpired as exc:
                for suffix, data in (('.events.jsonl', exc.stdout), ('.stderr.txt', exc.stderr)):
                    text = data.decode('utf-8', errors='replace') if isinstance(data, bytes) else (data or '')
                    prefix.with_suffix(suffix).write_text(text, encoding='utf-8')
                prefix.with_suffix('.timeout.txt').write_text(f'Native Codex decision exceeded {self.decision_timeout} seconds\n')
                raise RuntimeError('Native Codex decision timed out; no fallback') from exc
        prefix.with_suffix('.events.jsonl').write_text(result.stdout,encoding='utf-8')
        prefix.with_suffix('.stderr.txt').write_text(result.stderr,encoding='utf-8')
        if result.returncode: raise RuntimeError('Native Codex failed; inspect retained events/stderr. No fallback.')
        events=[json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        if any(e.get('type') in ('error','turn.failed') for e in events):
            raise RuntimeError('Native Codex returned an error')
        if not any(e.get('type')=='turn.completed' for e in events):
            raise RuntimeError('Missing native Codex completion receipt')
        if any(e.get('item',{}).get('type') in ('command_execution','mcp_tool_call','web_search','file_change') for e in events):
            raise RuntimeError('Decision process used tools outside supplied observations')
        response=json.loads(result_path.read_text());jsonschema.validate(response,self.schema)
        name=response['name']; arguments=json.loads(response['arguments_json'])
        jsonschema.validate(arguments,self.schemas[name])
        call_id=f'codex-step-{self.steps:02}'
        dump(prefix.with_suffix('.action.json'),{'name':name,'arguments':arguments,'call_id':call_id,
             'source':'Native Codex structured final response; raw CLI JSONL retained'})
        self.messages.append({'role':'assistant','content':response})
        return name,arguments,call_id

    def feedback(self,call_id,result):
        dump(self.output/f'step-{self.steps:02}.result.json',result)
        self.messages.append({'role':'user','content':{'call_id':call_id,'result':result}})
