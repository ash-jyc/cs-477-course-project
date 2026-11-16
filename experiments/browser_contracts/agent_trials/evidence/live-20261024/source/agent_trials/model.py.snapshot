"""Bounded live model decisions; no task-specific action sequences or fallback."""
import json
import os
from pathlib import Path
import urllib.request
import jsonschema

ENDPOINT = 'https://openrouter.ai/api/v1/chat/completions'
MODEL = 'openai/gpt-5.4'


def dump(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


def tool(name, description, properties, required):
    return {'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': {'type': 'object', 'properties': properties, 'required': required,
                           'additionalProperties': False}}}


FINISH = tool('finish', 'Finish the task and report what you observed. Do not claim hidden effects were verified.',
              {'message': {'type': 'string'}}, ['message'])


class Agent:
    def __init__(self, task, tools, output, max_steps=12):
        self.output = output
        self.output.mkdir(parents=True, exist_ok=False)
        self.tools = tools+[FINISH]
        self.max_steps = max_steps
        self.steps = 0
        self.messages = [
            {'role': 'system', 'content': 'You are an agent operating a controlled local application. Complete the user task using the available tools. Choose each action from the current observation; tool results are evidence. Do not invent actions or claim observations you did not receive. Call finish when done or unable to proceed. You cannot access backend internals. All task data is synthetic. The harness will execute your tool call.'},
            {'role': 'user', 'content': task}]
        self.schemas = {t['function']['name']:t['function']['parameters'] for t in self.tools}
        dump(output/'task.json', {'task': task, 'model': MODEL, 'endpoint': ENDPOINT,
                                 'tools': self.tools, 'max_steps': max_steps})

    def decide(self, observation):
        if self.steps >= self.max_steps:
            raise RuntimeError('Agent step budget exceeded')
        self.messages.append({'role': 'user', 'content': 'Current observation:\n'+json.dumps(observation)})
        self.steps += 1
        payload = {'model': MODEL, 'messages': self.messages, 'tools': self.tools,
                   'tool_choice': 'required', 'parallel_tool_calls': False,
                   'max_tokens': 1500, 'reasoning': {'effort': 'low'}}
        prefix = self.output/f'step-{self.steps:02}'
        dump(prefix.with_suffix('.request.json'), payload)
        key = os.environ.get('OPENROUTER_API_KEY')
        if not key:
            raise RuntimeError('OPENROUTER_API_KEY unavailable; no provider fallback')
        request = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode(),
                    headers={'Authorization': 'Bearer '+key, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.load(response)
        dump(prefix.with_suffix('.response.json'), result)
        if result.get('model') != MODEL:
            raise RuntimeError('Provider returned an unexpected model identity')
        message = result['choices'][0]['message']
        calls = message.get('tool_calls', [])
        if len(calls) != 1:
            raise RuntimeError('Expected one model-selected action')
        call = calls[0]
        name = call['function']['name']
        arguments = json.loads(call['function']['arguments'])
        if name not in self.schemas:
            raise ValueError('Model selected an unavailable tool')
        jsonschema.validate(arguments, self.schemas[name])
        # Keep only protocol fields in subsequent messages; raw response retained.
        self.messages.append({'role': 'assistant', 'content': message.get('content'), 'tool_calls': calls})
        dump(prefix.with_suffix('.action.json'), {'name': name, 'arguments': arguments,
                                                'source': 'live model tool call', 'call_id': call['id']})
        return name, arguments, call['id']

    def feedback(self, call_id, result):
        dump(self.output/f'step-{self.steps:02}.result.json', result)
        self.messages.append({'role': 'tool', 'tool_call_id': call_id, 'content': json.dumps(result)})
