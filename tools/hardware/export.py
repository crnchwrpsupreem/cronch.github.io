"""Build website and fabrication assets from a disposable copy of a KiCad repo."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile
from web_model import opaque_board_surfaces

SKIP = {'.git', '.github', 'production', 'production_files', 'node_modules', 'vendor', '_site'}


def discover(root):
    return sorted(p for p in root.rglob('*.kicad_pcb')
                  if not any(x in SKIP or x.endswith('-backups') for x in p.relative_to(root).parts)
                  and not p.is_symlink() and '(footprint ' in p.read_text(errors='replace'))


def slug(path):
    return re.sub(r'[^a-z0-9]+', '-', path.stem.lower()).strip('-') + '-' + hashlib.sha256(path.as_posix().encode()).hexdigest()[:6]


def run(args, cwd=None, optional=False):
    print('+', ' '.join(map(str, args)), flush=True)
    result = subprocess.run(list(map(str, args)), cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
    print(result.stdout[-10000:], flush=True)
    if result.returncode and not optional:
        raise RuntimeError(f'Export failed ({result.returncode}): {args[:4]}')
    return result.returncode == 0


def prepare_models(board, root):
    text = board.read_text()
    def replace(match):
        value = match.group(1)
        # Historical standard-library variable names remain usable in old boards.
        value = re.sub(r'KICAD[5-9]_3DMODEL_DIR', 'KICAD10_3DMODEL_DIR', value)
        value = os.path.expandvars(value).replace('${KIPRJMOD}', str(board.parent))
        # Resolve legacy WRL references explicitly; KiCad 10 libraries use STEP.
        candidate = Path(value)
        if candidate.suffix.lower() == '.wrl':
            for extension in ('.step', '.stp', '.STEP', '.STP'):
                step = candidate.with_suffix(extension)
                if step.is_file():
                    value = str(step)
                    break
        if value.startswith('/') and not Path(value).exists():
            candidates = [p for p in root.rglob(Path(value).name) if p.is_file() and not p.is_symlink()]
            if len(candidates) == 1:
                value = str(candidates[0])
        return '(model "' + value + '"'
    board.write_text(re.sub(r'\(model "([^"\n]+)"', replace, text))


def export_board(board, root, output, toolkit):
    relative = board.relative_to(root)
    target = output / 'boards' / slug(relative)
    target.mkdir(parents=True)
    os.environ['KIPRJMOD'] = str(board.parent)
    prepare_models(board, root)
    cli = os.environ.get('KICAD_CLI', 'kicad-cli')
    # The toolkit and the visual exports use the same refilled disposable board.
    run([cli, 'pcb', 'drc', '--refill-zones', '--save-board', '--format', 'json', '-o', target/'checks.json', board])
    options_path = board.parent / 'fabrication-toolkit-options.json'
    options = json.loads(options_path.read_text()) if options_path.exists() else {}
    args = [os.environ.get('KICAD_PYTHON', 'python3'), '-m', 'plugins.cli', '-p', board,
            '--nonInteractive', '--noBackup', '--archiveName', 'gerbers']
    for key, flag, default in [('AUTO TRANSLATE', '--autoTranslate', True), ('EXCLUDE DNP', '--excludeDNP', False),
                               ('EXTEND_EDGE_CUT', '--user1VCut', False), ('ALTERNATIVE_EDGE_CUT', '--user2AltVCut', False),
                               ('ALL_ACTIVE_LAYERS', '--allActiveLayers', False)]:
        if options.get(key, default): args.append(flag)
    if options.get('EXTRA_LAYERS'): args.extend(['--additionalLayers', options['EXTRA_LAYERS']])
    production = board.parent/'production'
    if production.exists(): shutil.rmtree(production)
    run(args, cwd=toolkit)
    gerbers = production/'gerbers.zip'
    if not gerbers.is_file(): raise RuntimeError('Fabrication Toolkit produced no Gerber archive')
    with zipfile.ZipFile(gerbers) as z:
        if z.testzip() or not any(n.lower().endswith('.drl') for n in z.namelist()):
            raise RuntimeError('Gerber archive is invalid or missing drill files')
    downloads = []
    for name, label in [('gerbers.zip','Gerbers + drills'), ('bom.csv','BOM'), ('positions.csv','Pick & place')]:
        source = production / (name if name.endswith('.zip') else 'gerbers_' + name)
        if not source.is_file():
            raise RuntimeError(f'Fabrication Toolkit did not produce {source.name}')
        shutil.copy2(source, target/name)
        downloads.append({'label': label, 'file': name})
    with zipfile.ZipFile(target/'manufacturing.zip','w',zipfile.ZIP_DEFLATED) as z:
        for item in downloads: z.write(target/item['file'],item['file'])
    downloads.insert(0,{'label':'JLCPCB package','file':'manufacturing.zip'})
    # Real renders, not approximations based on Gerbers.
    images = {}
    for name, side, rotation in [('board','top','-35,0,25'),('top','top',None),('bottom','bottom',None)]:
        command = [cli,'pcb','render','--output',target/f'{name}.png','--width','1400','--height','900',
                   '--quality','basic','--side',side,'--background','transparent']
        if rotation: command += ['--rotate',rotation]
        if run(command+[board],optional=True) and (target/f'{name}.png').is_file(): images[name] = f'{name}.png'
    for name,layers in [('top','F.Cu,F.Mask,F.SilkS,Edge.Cuts'),('bottom','B.Cu,B.Mask,B.SilkS,Edge.Cuts')]:
        if name not in images:
            file = target/f'{name}.svg'
            command=[cli,'pcb','export','svg','--output',file,'--layers',layers,'--page-size-mode','2','--exclude-drawing-sheet',board]
            run(command); images[name]=file.name
    model = None
    file=target/'board-view.glb'
    if run([cli,'pcb','export','glb','--output',file,'--subst-models','--include-pads','--include-silkscreen','--include-soldermask',board],optional=True):
        if file.is_file() and file.read_bytes()[:4] == b'glTF':
            opaque_board_surfaces(file)
            # Cached manifests from before the rendering fix use this filename.
            shutil.copy2(file, target/'board.glb')
            data = file.read_bytes()
            blob_sha = hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
            model = f'board-{blob_sha[:12]}.glb'
            shutil.copy2(file, target/model)
    schematic = board.with_suffix('.kicad_sch')
    sheets=[]
    if schematic.exists():
        directory=target/'schematics';directory.mkdir()
        run([cli,'sch','export','svg','--output',directory,'--exclude-drawing-sheet',schematic])
        run([cli,'sch','export','pdf','--output',target/'schematic.pdf',schematic])
        for file in sorted(directory.glob('*.svg')):
            sheets.append({'name':file.stem.replace('_',' '),'file':'schematics/'+file.name})
        downloads.append({'label':'Schematic PDF','file':'schematic.pdf'})
    prefix = target.relative_to(output).as_posix()+'/'
    return {'name':board.stem.replace('_',' '),'source':relative.as_posix(),
            'images':{k:prefix+v for k,v in images.items()},'model':prefix+model if model else None,
            'schematics':[dict(s,file=prefix+s['file']) for s in sheets],
            'downloads':[dict(d,file=prefix+d['file']) for d in downloads]}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--project',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--toolkit',type=Path,required=True)
    args=parser.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    libs=Path('/usr/share/kicad/3dmodels')
    if libs.exists(): os.environ['KICAD10_3DMODEL_DIR']=str(libs)
    with tempfile.TemporaryDirectory(prefix='hardware-build-') as directory:
        root=Path(directory)/'project'
        shutil.copytree(args.project.resolve(),root,ignore=shutil.ignore_patterns('.git','node_modules','*-backups','production','production_files'),symlinks=True)
        boards=[export_board(p,root,output,args.toolkit.resolve()) for p in discover(root)]
    manifest={'schema':1,'repository':os.environ.get('GITHUB_REPOSITORY',''),'snapshot':os.environ.get('GITHUB_SHA','local'),
              'boards':boards}
    (output/'project.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Exported {len(boards)} boards')


if __name__=='__main__': main()
