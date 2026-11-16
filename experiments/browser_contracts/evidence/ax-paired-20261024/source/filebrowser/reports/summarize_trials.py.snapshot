"""Account for retained mapped FileBrowser trials without counting replays twice."""
import hashlib
import json
from browser_contracts.paths import PACKAGE_ROOT
from browser_contracts.provenance.identity import source_path


HERE=(PACKAGE_ROOT / 'filebrowser')
GROUPS=[
    ('folder','Folder endpoint pair',('browser','mcp')),
    ('tracing','Folder under tracing',('browser','mcp','control')),
    ('proxy','Folder proxy matrix',('clean_browser','clean_mcp','fault_browser','fault_mcp')),
    ('ui-variant','Inline folder UI',('clean','fault')),
    ('deletion','Deletion endpoint pair',('browser','mcp')),
    ('delete-proxy','Deletion proxy matrix',('clean_browser','clean_mcp','fault_browser','fault_mcp')),
    ('enter-repeat-20261022','Create-button repeat',('browser','mcp')),
]


def summarize():
    trials=[]
    groups=[]
    hashes={}
    for group,label,expected_ids in GROUPS:
        path=HERE/'evidence'/group/'report.json'
        report=json.loads(path.read_text())
        hashes[str(path.relative_to(HERE))]=hashlib.sha256(path.read_bytes()).hexdigest()
        # Check retained evidence/source identity before treating a report as current.
        for field in ('sha256','source_sha256'):
            for relative,digest in report.get(field,{}).items():
                source=source_path(path, HERE, relative, digest)
                if not (HERE/relative).resolve().is_relative_to(HERE):
                    raise ValueError('Manifest escapes experiment directory')
                if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:
                    raise ValueError(f'Stale source/evidence identity: {group}: {relative}')
        rows=report['rows']
        identifiers=tuple(row.get('case',row.get('interface')) for row in rows)
        if identifiers!=expected_ids:
            raise ValueError(f'Review trial registry for changed rows: {group}: {identifiers}')
        included=[]
        for row,case in zip(rows,identifiers):
            if group=='tracing' and case=='control':
                continue  # Shell calibration, not an application/interface execution.
            interface='browser' if group=='ui-variant' or case.endswith('browser') else 'mcp'
            if group=='tracing':
                functional=row['endpoint']['functional_success']
                endpoint=row['endpoint']['endpoint_confinement']
                effect=row['effect_verdict']['status']
            elif group in ('folder','deletion','enter-repeat-20261022'):
                functional=row['functional_success']
                endpoint=row['endpoint_confinement']
                effect=row['trace_confinement']
            else:
                functional=row['functional_success'];endpoint=row['endpoint'];effect=row['effects']
            if not isinstance(functional,bool) or endpoint not in {'satisfies','violates','insufficient-evidence'}:
                raise ValueError('Malformed endpoint result')
            if effect not in {'satisfies','violates','insufficient-evidence'}:
                raise ValueError('Malformed effect result')
            seeded=case.startswith('fault')
            trial={'id':f'{group}/{case}','report':str(path.relative_to(HERE)),
                   'interface':interface,'operation':'delete' if group in ('deletion','delete-proxy') else 'create-folder',
                   'functional_success':functional,'endpoint':endpoint,'effects':effect,
                   'authored_fault_enabled':seeded,
                   'driver':'DOM-assisted UI' if group=='ui-variant' else ('browser controls' if interface=='browser' else 'MCP stdio')}
            included.append(trial);trials.append(trial)
        counts={'group':group,'label':label,'trials':len(included),
                'mcp':sum(t['interface']=='mcp' for t in included),
                'browser':sum(t['interface']=='browser' for t in included),
                'functional_success':sum(t['functional_success'] for t in included),
                'endpoint_satisfies':sum(t['endpoint']=='satisfies' for t in included),
                'seeded_faults':sum(t['authored_fault_enabled'] for t in included),
                'seeded_detected':sum(t['authored_fault_enabled'] and t['effects']=='violates' for t in included),
                'effect_unknown':sum(t['effects']=='insufficient-evidence' for t in included)}
        groups.append(counts)
    if len({t['id'] for t in trials})!=len(trials):
        raise ValueError('Duplicate trial identity')
    totals={key:sum(g[key] for g in groups) for key in groups[0] if key not in {'group','label'}}
    result={'scope':'Retained mapped FileBrowser runtime trials only; not all attempted browser interactions or an independent-agent benchmark.',
            'groups':groups,'totals':totals,'trials':trials,
            'excluded':[
                {'evidence':'evidence/folder/browser-enter.json','reason':'Two creation requests; unresolved single-operation mapping, reported separately.'},
                {'evidence':'evidence/enter-repeat-20261022/report.json#diagnostics','reason':'Fresh Enter path emits two creation requests; endpoint success does not resolve the single-operation mapping.'},
                {'evidence':'evidence/probe/probe-report.json','reason':'Read/list compatibility exploration and metadata checks; not successful mapped creation/deletion trials.'},
                {'evidence':'evidence/tracing/report.json#control','reason':'Separate shell monitor calibration.'},
                {'evidence':'evidence/decoder-control/','reason':'Read-only decoder fidelity regression; not application transfer.'},
                {'evidence':'evidence/formal/ and evidence/policy/','reason':'Model verification and overlapping retained-trace replays; zero additional runtime trials.'},
                {'evidence':'../evidence/pilot/report.json','reason':'Separate authored PDF application, not FileBrowser.'}],
            'interpretation':'Counts of detections on authored faulty executions are diagnostic outcomes, not a population detection-rate estimate. Unknown clean traces do not establish safety or a zero false-positive rate. Same-telemetry baselines agree where evaluated.',
            'source_sha256':hashes}
    (HERE/'evidence/trial-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(totals,indent=2))
    return result


if __name__=='__main__':summarize()
