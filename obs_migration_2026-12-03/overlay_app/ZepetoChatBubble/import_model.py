"""Import original model bytes; never rewrite the creator's model or expressions."""
import hashlib, json, zipfile
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parent
def install_zip(path):
    path=Path(path)
    with zipfile.ZipFile(path) as z:
        files=[i for i in z.infolist() if not i.is_dir()]
        if sum(i.file_size for i in files)>200_000_000:raise ValueError('모델 압축 해제 크기 상한 초과')
        for i in files:
            p=PurePosixPath(i.filename.replace('\\','/'))
            if p.is_absolute() or '..' in p.parts or ':' in str(p) or (i.external_attr>>16)&0o170000==0o120000:
                raise ValueError('안전하지 않은 압축 경로')
        models=[i for i in files if i.filename.endswith('.model3.json') and not i.filename.startswith('__MACOSX/')]
        if len(models)!=1:raise ValueError('model3.json이 정확히 하나인 햄스터 ZIP을 선택해 주세요')
        model=models[0]; data=json.loads(z.read(model)); refs=data.get('FileReferences',{})
        if not refs.get('Moc') or not refs.get('Textures'):raise ValueError('Live2D 모델 참조가 없습니다')
        model_parent=PurePosixPath(model.filename).parent
        for ref in [refs['Moc']]+refs['Textures']:
            p=PurePosixPath(ref)
            if p.is_absolute() or '..' in p.parts or ':' in str(p):raise ValueError('외부 모델 참조 거부')
            z.getinfo(str(model_parent/p))
        folder=ROOT/'model'/hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        folder.mkdir(parents=True,exist_ok=True)
        for i in files:
            p=folder/PurePosixPath(i.filename.replace('\\','/'))
            p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(z.read(i))
        status={'ready':True,'url':'/'+(folder/PurePosixPath(model.filename)).relative_to(ROOT).as_posix(),
                'expressions':[e.get('Name','') for e in refs.get('Expressions',[])],
                'motions':{k:len(v) for k,v in refs.get('Motions',{}).items()},'source':'Producer X / Hamster · user imported original files'}
        (ROOT/'model-manifest.json').write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding='utf-8')
        return status
def load_manifest():
    try:
        data=json.loads((ROOT/'model-manifest.json').read_text(encoding='utf-8'))
        p=(ROOT/data['url'].lstrip('/')).resolve()
        if not p.is_relative_to(ROOT/'model') or not p.is_file():raise ValueError()
        return data
    except (OSError,ValueError,KeyError):return {'ready':False,'url':None}
