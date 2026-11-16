"""Expose bounded UI primitives to a live model and retain actual AX observations."""
from playwright.sync_api import expect
from browser_contracts.agent_trials.model import Agent, tool, dump

TEXT = {'type': 'string'}
TOOLS = [tool('fill', 'Fill a textbox identified by its exact accessible name.', {'name':TEXT,'value':TEXT}, ['name','value']),
         tool('click', 'Click a button identified by its exact accessible name.', {'name':TEXT}, ['name']),
         tool('set_checked', 'Set a checkbox identified by its exact accessible name.', {'name':TEXT,'checked':{'type':'boolean'}}, ['name','checked']),
         tool('observe', 'Observe the current page without modifying it.', {}, [])]


def run(browser, url, task, output):
    agent = Agent(task, TOOLS, output)
    origin = url.split('/?')[0]
    context = browser.new_context(service_workers='block')
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page = context.new_page()
    traffic = []
    page.on('request', lambda r: traffic.append({'kind':'request','url':r.url,'method':r.method,
                                               'body':r.post_data_json if r.post_data else None}))
    page.on('response', lambda r: traffic.append({'kind':'response','url':r.url,'status':r.status}))
    try:
        # Starting page is experiment setup, not a task action chosen by the driver.
        page.goto(url)
        if page.locator('#document').count():
            expect(page.locator('#document')).to_contain_text('Synthetic PDF')
        cdp = context.new_cdp_session(page)
        while True:
            tree = cdp.send('Accessibility.getFullAXTree')
            dump(output/f'observation-{agent.steps:02}-ax.json', tree)
            controls = []
            for node in tree['nodes']:
                role = node.get('role',{}).get('value')
                if not node.get('ignored') and role in ('button','textbox','checkbox','link'):
                    controls.append({'node_id':node['nodeId'],'role':role,
                                     'name':node.get('name',{}).get('value',''),
                                     'value':node.get('value',{}).get('value'),
                                     'state':{p['name']:p['value'].get('value') for p in node.get('properties',[]) if p['name'] in ('disabled','checked','required')}})
            observation = {'text':page.locator('body').inner_text(), 'controls':controls}
            dump(output/f'observation-{agent.steps:02}.json', observation)
            name, args, call_id = agent.decide(observation)
            if name == 'finish':
                agent.feedback(call_id, {'finished':True})
                page.screenshot(path=str(output/'final.png'))
                dump(output/'traffic.json', traffic)
                dump(output/'completion.json', {'model_report':args['message'],'steps':agent.steps,
                                                'browser_version':browser.version})
                return {'model_report':args['message'],'steps':agent.steps}
            try:
                if name == 'fill':
                    page.get_by_role('textbox',name=args['name'],exact=True).fill(args['value'],timeout=5000)
                elif name == 'set_checked':
                    page.get_by_role('checkbox',name=args['name'],exact=True).set_checked(args['checked'],timeout=5000)
                elif name == 'click':
                    # Response capture waits for the initiated submission; it never chooses an action.
                    with page.expect_response(lambda r: r.request.method=='POST', timeout=15000) as response:
                        page.get_by_role('button',name=args['name'],exact=True).click(timeout=5000)
                    dump(output/'submission-response.json', {'status':response.value.status,'body':response.value.json()})
                    expect(page.get_by_role('status')).not_to_be_empty(timeout=5000)
                agent.feedback(call_id, {'action_completed':True})
            except Exception as exc:
                agent.feedback(call_id, {'action_completed':False,'error':str(exc)[:800]})
    finally:
        dump(output/'traffic.json', traffic)
        context.close()
