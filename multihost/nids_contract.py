"""Render a local two-client CNN profile and create the matching NIDS bootstrap inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

IMAGE_REPOSITORIES={
    'sn':'docker.io/24520115/independent-sn',
    'sl':'docker.io/24520115/independent-sl',
    'user-tf':'docker.io/24520115/independent-user-tf',
    'swop':'docker.io/24520115/independent-swop',
}
ENDPOINTS={'sn':'http://sn:8000','sl-a':'http://sl-a:9000','sl-b':'http://sl-b:9000',
           'controller':'http://controller:9200'}
HOST_GROUPS={'a':['sn','sl-a','controller','client-a'],'b':['sl-b','client-b']}
FORMAT='openswarm-nids-cnn-deployment/1.0.0'


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def write(path,data):
    with path.open('xb') as stream:
        stream.write(data)


def _bind(path,target,read_only=True):
    """Build a bind mount that requires an existing source and declares whether the container may write it."""
    require(Path(path).is_absolute(),'LOCAL_MOUNT_ABSOLUTE_PATH')
    return dict(type='bind',source=str(path),target=target,read_only=read_only,bind={'create_host_path':False})


def render_layout(mode,run_id,images,locations):
    """Place the controller and two clients in the local fixture with explicit data and evidence mounts."""
    require(mode in ('iid','non-iid') and re.fullmatch('[a-f0-9]{32}',run_id),'NIDS_LAYOUT_ID')
    require(set(images)==set(IMAGE_REPOSITORIES) and all(
        re.fullmatch(re.escape(repo)+r'@sha256:[a-f0-9]{64}',images[role])
        for role,repo in IMAGE_REPOSITORIES.items()),'OCI_ROLE_PIN')
    job=locations['bundle']/'bootstrap'
    code=locations['code']
    evidence=locations['bundle']/'evidence'
    app=[_bind(code/'src','/opt/nids/src'),_bind(code/'scripts','/opt/nids/scripts')]
    job_mount=_bind(job,'/job')
    inputs=[_bind(locations['pair'],'/input/pair')]
    sources=[]

    for digest,p in sorted(locations['datasets'].items()):
        require(re.fullmatch('[a-f0-9]{64}',digest),'DATASET_SOURCE_ID')
        path=f'/input/sources/{digest}'
        inputs.append(_bind(p,path))
        sources.extend(['--source',f'{digest}={path}'])

    env={'PYTHONPATH':'/app:/opt/nids/src','PYTHONDONTWRITEBYTECODE':'1','PYTHONUNBUFFERED':'1',
         'HOME':'/tmp','CUDA_VISIBLE_DEVICES':'-1','TF_ENABLE_ONEDNN_OPTS':'0','OMP_NUM_THREADS':'1',
         'TF_NUM_INTRAOP_THREADS':'1','TF_NUM_INTEROP_THREADS':'1'}
    def service(name,role,entry,cmd,mounts,port=None):
        group=next(k for k,names in HOST_GROUPS.items() if name in names)
        result=dict(image=images[role],platform='linux/arm64',user='65532:65532',init=True,
                    entrypoint=entry,command=cmd,read_only=True,cap_drop=['ALL'],
                    security_opt=['no-new-privileges:true'],tmpfs=['/tmp:rw,nosuid,nodev,size=536870912,uid=65532,gid=65532'],
                    networks=['lab'],environment=env,volumes=mounts,pids_limit=256,
                    labels={'io.openswarm.workload':'nids-cnn','io.openswarm.run':run_id,
                            'io.openswarm.role':name,'io.openswarm.host-group':group},
                    mem_limit='3g' if role=='user-tf' else '512m',cpus=2 if role=='user-tf' else 1,
                    logging={'driver':'json-file','options':{'max-size':'10m','max-file':'3'}})
        if port is not None:
            result['expose']=[str(port)]
        return result
    entry=['python','-B','/opt/nids/scripts/run_batch_swarm.py']
    config=['--config','/job/job.json','--execute-approved']
    roles={'sn':service('sn','sn',['python','-B','-m','sn_mvp'],
                        ['--host','0.0.0.0','--port','8000','--peer-ttl','180'],[],8000)}

    for peer in ('sl-a','sl-b'):
        roles[peer]=service(peer,'sl',entry,['sl',*config,'--peer-id',peer,'--bind','0.0.0.0','--port','9000'],
                            [*app,job_mount],9000)
    roles['controller']=service('controller','swop',entry,
        ['controller',*config,'--bind','0.0.0.0','--port','9200','--output','/evidence/run'],
        [*app,job_mount,_bind(evidence/'controller','/evidence',False)],9200)

    for end in ('a','b'):
        role='client-'+end
        roles[role]=service(role,'user-tf',entry,
            ['client',*config,'--peer-id','sl-'+end,'--catalog',f'/input/pair/{mode}',
             '--workspace','/input','--output','/evidence/run','--skip-test','--threshold','0.5',*sources],
            [*app,job_mount,*inputs,_bind(evidence/role,'/evidence',False)])

    return dict(name=f'nids-p4-{mode}-{run_id[:12]}',services=roles,networks={'lab':{'internal':True}})


def prepare(mode,workspace,nids_root,pair,initial,approved,images,output,nonce):
    """Bind the synthetic catalog and bootstrap weights to the generated CNN job and Compose layout."""
    from nids_ml.adapters.swarm.batch_data import CatalogTemplate,SUBSET_POLICY
    from nids_ml.adapters.swarm.batch_job import FORMAT as JOB_FORMAT, load_batch_job,pilot_catalog_binding
    from nids_ml.adapters.swarm.contract import read_artifact
    from nids_ml.pcap.decoder import file_sha256
    from nids_ml.storage.partitioned import PartitionReader
    reader=PartitionReader(pair/mode,workspace)
    pilot=pilot_catalog_binding(reader)
    catalog=reader.manifest['catalog_id']
    require(pilot['mode']==mode and pilot['pair_id']==approved['pair_id']
            and pilot['corpus']==approved['corpus_digests'] and catalog==approved['catalog_ids'][mode],
            'PILOT_APPROVED_MEMBERSHIP')
    require(pilot['memberships']==approved['client_memberships'][mode],'PILOT_APPROVED_CLIENT_IDS')
    spec=CatalogTemplate(catalog)
    raw=read_artifact(initial,template=spec)
    require(sha(raw)==approved['initial_payloads'][mode],'PILOT_APPROVED_INITIAL_PAYLOAD')
    datasets={}

    for key in sorted(reader.inputs):
        source=reader.dataset(key)
        require(file_sha256(source.directory/'manifest.json')==key,'PILOT_APPROVED_SOURCE')
        datasets[key]=source.directory
    binding=dict(mode=mode,pilot=pilot,catalog_id=catalog,initial_payload_sha256=sha(raw),images=images,
                 endpoints=ENDPOINTS,nonce=nonce)
    run_id=sha(encoded(binding))[:32]
    job=dict(format=JOB_FORMAT,run_id=run_id,job_id='nids-batch-'+run_id,catalog_id=catalog,model_id=spec.identity,
        sn_url=ENDPOINTS['sn'],peers={p:ENDPOINTS[p] for p in ('sl-a','sl-b')},controller_url=ENDPOINTS['controller'],
        initial_weights='initial.iutfw',initial_sha256=sha(raw),pool_samples={'sl-a':375,'sl-b':375},
        samples={'sl-a':375,'sl-b':375},subset_policy=SUBSET_POLICY,subset_cap=4096,round_ids=[1,2],
        epochs=1,batch_size=64,request_timeout=1.0,poll_interval=.25,round_timeout=600.0,startup_timeout=120.0,
        pilot=pilot)
    locations=dict(code=nids_root,workspace=workspace,pair=pair,bundle=output,datasets=datasets)
    config=encoded(render_layout(mode,run_id,images,locations))
    require(config==encoded(render_layout(mode,run_id,dict(reversed(list(images.items()))),locations)),
            'NONDETERMINISTIC_PROFILE')
    output.mkdir()
    (output/'bootstrap').mkdir()

    for name in ('controller','client-a','client-b'):
        (output/'evidence'/name).mkdir(parents=True)
    write(output/'compose.json',config)
    write(output/'bootstrap/initial.iutfw',raw)
    write(output/'bootstrap/job.json',encoded(job))
    resolved=load_batch_job(output/'bootstrap/job.json')
    require(resolved['run_id']==run_id,'PROFILE_JOB_BINDING')
    profile=dict(format=FORMAT,scope='P4_OFFLINE_PREVIEW',binding=binding,
                 binding_sha256=sha(encoded(binding)),job_sha256=sha(encoded(job)),model_id=spec.identity,
                 host_groups=HOST_GROUPS,compose_sha256=sha(config),run_id=run_id)
    write(output/'profile.json',encoded(profile))
    return profile


def main(argv=None):
    """Render the requested local CNN layout and emit a fail-closed status when its inputs are invalid."""
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('workspace','nids-root','pair','initial','approved','images','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--mode',choices=('iid','non-iid'),required=True)
    parser.add_argument('--nonce',required=True)
    args=parser.parse_args(argv)
    sys.path.insert(0,str(args.nids_root.resolve()/'src'))
    from nids_ml.labeling.contracts import strict_json

    try:
        pins=strict_json(args.images.read_bytes())
        require(all(v['verified'] for v in pins.values()),'OCI_UNVERIFIED_ROLE')
        result=prepare(args.mode,args.workspace.resolve(),args.nids_root.resolve(),args.pair.resolve(),
                       args.initial.resolve(),strict_json(args.approved.read_bytes()),
                       {k:v['reference'] for k,v in pins.items()},args.output.absolute(),args.nonce)
        print(json.dumps(result,sort_keys=True))
        return 0
    except (ValueError,TypeError,KeyError,OSError,RuntimeError) as error:
        print(json.dumps({'status':'FAIL_CLOSED','error':str(error)}))
        return 2


if __name__=='__main__':
    sys.exit(main())
