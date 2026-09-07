"""Publish a bounded pair of generated snapshots on an isolated orphan branch."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

project, output = map(lambda x:Path(x).resolve(),sys.argv[1:3])
def git(*args, env=None, data=None, check=True):
    return subprocess.run(['git','-C',str(project),*args],input=data,text=True,capture_output=True,check=check,env=env)
manifest=json.loads((output/'project.json').read_text());snapshot=manifest['snapshot']
if len(snapshot)!=40 or any(c not in '0123456789abcdef' for c in snapshot): raise ValueError('Invalid source SHA')
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)/'tree';root.mkdir();environment=dict(os.environ,GIT_INDEX_FILE=str(Path(directory)/'index'))
    fetched=git('fetch','--depth=1','origin','refs/heads/project-assets:refs/remotes/origin/project-assets',check=False)
    if fetched.returncode==0:
        old=git('show','refs/remotes/origin/project-assets:project.json',check=False)
        if old.returncode==0:
            previous=json.loads(old.stdout).get('snapshot','')
            if previous!=snapshot and len(previous)==40 and all(c in '0123456789abcdef' for c in previous):
                files=git('ls-tree','-r','--name-only','refs/remotes/origin/project-assets','--',previous).stdout.splitlines()
                for name in files:
                    path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
                    result=subprocess.run(['git','-C',str(project),'show','refs/remotes/origin/project-assets:'+name],capture_output=True,check=True)
                    path.write_bytes(result.stdout)
    shutil.copytree(output,root/snapshot)
    (root/'project.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (root/'.nojekyll').touch()
    git('read-tree','--empty',env=environment)
    git('--work-tree',str(root),'add','--all',env=environment)
    tree=git('write-tree',env=environment).stdout.strip()
    commit=git('-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit-tree',tree,data='Generated project assets\n').stdout.strip()
    git('push','origin',commit+':refs/heads/project-assets','--force')
    print('Published project assets')
