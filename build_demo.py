"""Build one offline index.html from source data, CAD assets and the Python model."""
import base64
import csv
import json
from pathlib import Path
import fieldpair as model

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"


def scenarios():
    """For each control setting, evaluate the original two-job reference problem."""
    zones, _, meta = model.analyze(model.simulate_field())
    output = {}
    for tenth in range(50, 101):
        for half_hour in range(9):
            jobs = [model.JOBS[0], dict(model.JOBS[1], cleared_h=half_hour/2)]
            for ready in (0, 1):
                site = dict(model.MODEL, paired_flow_lps=tenth/10, overlap_verified=bool(ready))
                result = model.plan(zones, meta, jobs, site)
                plan = result['plan']
                assert plan['passed_windows_and_equipment']
                key = f'{tenth}/{half_hour}/{ready}'
                output[key] = [round(v, 8) for v in (
                    plan['a_only_h'], plan['overlap_h'], plan['b_only_h'],
                    plan['loaded_fuel_l'], result['saved_l'], result['saved_percent'],
                    plan['ac_kwh'], result['avoided_direct_co2_kg'])]
    return output


def data_uri(path, mime):
    return 'data:' + mime + ';base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def table(name):
    with (ROOT/'data'/name).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def build():
    template = (WEB/'app.html').read_text(encoding='utf-8')
    def js(name):
        return (WEB/name).read_text(encoding='utf-8')
    def encode(value):
        return json.dumps(value, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    assets = WEB/'assets'
    states = table('irrigation_2023.csv')
    by_code = {r['code']:r for r in table('irrigation_methods_2023.csv')}
    for r in states:
        r.update(by_code[r['code']])
    pods = ('thermal', 'rgb', 'multispectral', 'relay')
    tables = dict(states=states, counties=table('texas_high_plains_2022.csv'),
                  samples=[(ROOT/'examples'/name).read_text(encoding='utf-8')
                           for name in ('canopy.csv','hot_field.csv','mixed_hot.csv')])
    tokens = {
        'CSS':js('style.css'), 'MODEL':js('model.js'), 'VIEWER':js('viewer.js'), 'APP':js('app.js'),
        'DATA':encode(tables), 'SCHEDULES':encode(scenarios()),
        'FIELD':data_uri(assets/'pivot.webp','image/webp'),
        'REG':data_uri(assets/'dm400.woff','font/woff'), 'BOLD':data_uri(assets/'dm700.woff','font/woff'),
        'OFL':(assets/'OFL.txt').read_text(encoding='utf-8'),
        'LICENSE':(ROOT/'LICENSE').read_text(encoding='utf-8'),
        'PAPER':base64.b64encode((ROOT/'docs'/'FurrowWing_Research.pdf').read_bytes()).decode('ascii'),
        'PHOTO':data_uri(assets/'thermal.webp','image/webp'),
        'PODS':encode({k:data_uri(assets/(k+'-pod.webp'),'image/webp') for k in pods}),
        'MESH':base64.b64encode((assets/'model.gz').read_bytes()).decode('ascii'),
    }
    for key, value in tokens.items():
        tag = '@@'+key+'@@'
        if template.count(tag) != 1:
            raise ValueError('Expected exactly one '+tag)
        template = template.replace(tag, value)
    return template


if __name__ == '__main__':
    (ROOT/'index.html').write_bytes(build().encode('utf-8'))
