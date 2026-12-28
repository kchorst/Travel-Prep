"""Exact reviewed regional advisory overlay; no eligibility engine modifications."""
import copy, hashlib, json
from pathlib import Path
EXPECTED_SHA256='431dd5114a01fd8a3af47404ee5ca0863526fa76bc6ccadefedff78bb3139344'
SOURCE_LABELS={
    'https://www.ecowas.int/member_states/':'Current ECOWAS members',
    'https://www.ecowas.int/creation-history/':'ECOWAS history and withdrawal',
    'https://www.ecowas.int/press-statement-2/':'Withdrawal statement, 29 January 2025',
    'https://www.ecowas.int/wp-content/uploads/2024/08/PROTOCOL-RELATING-TO-FREE-MOVEMENT-OF-PERSONS.pdf':'Free-movement protocol, Articles 3–4',
    'https://www.ecowas.int/wp-content/uploads/2026/12/EN_Corr-Final-Communique_-ABUJA_VS.01.14.12.26%4000H50-1.pdf':'December 2026 ECOWAS summit communiqué',
}
MEMBERS=('BJ','CI','CV','GH','GM','GN','GW','LR','NG','SL','SN','TG')

def apply_ecowas_overlay(travel,visa,manifest_file):
    raw=Path(manifest_file).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EXPECTED_SHA256:
        raise ValueError("Regional overlay differs from pinned source review")
    payload=json.loads(raw)
    if payload['schema_version']!=1 or tuple(payload['current_members'])!=MEMBERS or len(payload['entries'])!=48:
        raise ValueError("Unexpected regional overlay scope")
    # Copy before editing. Reject, rather than partially mutate, on any stale row.
    data={'TP':copy.deepcopy(travel),'VB':copy.deepcopy(visa)}
    for app,d in data.items():
        if any(c not in d['destinations'] for c in MEMBERS):
            raise ValueError(f"Unknown regional destination {app}")
        all_ids=[n['id'] for v in d['notes'].values() for n in v]
        if len(set(all_ids))!=len(all_ids):
            raise ValueError(f"Duplicate alert ID in {app}")
    for entry in payload['entries']:
        c=entry['code']; new=entry['after']
        if c not in MEMBERS: raise ValueError("Unsupported member")
        for a,d in data.items():
            dest=d['notes'].setdefault(c,[])
            before=entry['before'][a]
            for old in before:
                matches=[n for n in dest if n['id']==old['id']]
                if matches!=[old]:
                    raise ValueError(f"Stale existing record: {a} {c} {old['id']}")
            old_ids={n['id'] for n in before}
            # New ID must not occur anywhere else including different destination.
            for code, notes in d['notes'].items():
                for n in notes:
                    if n['id']==new['id'] and not (code==c and n['id'] in old_ids):
                        raise ValueError(f"Unexpected existing overlay ID: {a} {code} {n['id']}")
            add_at=next((i for i,n in enumerate(dest) if n['id']==new['id']),len(dest))
            # Keep canonical old row in position where possible, remove only exact legacy duplicates.
            out=[]
            inserted=False
            for i,n in enumerate(dest):
                if i==add_at: out.append(copy.deepcopy(new));inserted=True
                if n['id'] not in old_ids: out.append(n)
            if not inserted:out.append(copy.deepcopy(new))
            d['notes'][c]=out
    # Keep the exact reviewed note object unchanged. Supporting official-source links
    # are separately keyed by unique note ID, so historical source parity still holds.
    supporting={e['after']['id']:[
        {'url':u,'label':SOURCE_LABELS[u]} for u in e['additional_sources']
        if u!=e['after']['url']
    ] for e in payload['entries']}
    assert len(supporting)==48 and all(supporting.values())
    for d in data.values():
        if 'supportingSources' in d: raise ValueError("Unexpected existing supporting source registry")
        d['supportingSources']=copy.deepcopy(supporting)
    return data['TP'],data['VB']
