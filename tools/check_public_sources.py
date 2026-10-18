"""Check staged source paths for accidental private data without printing values."""
import json
import re
import subprocess
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    paths=subprocess.check_output(['git','diff','--cached','--name-only','--diff-filter=ACMR','-z'],cwd=root).decode('utf-8').split('\0')
    rules={
        'private_key':re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),
        'provider_secret':re.compile(r'\b(?:sk-proj-|sk-ant-api\d+-|ghp_|github_pat_|sb_secret_)[A-Za-z0-9_-]{24,}'),
    }
    findings=[];checked=0
    for name in filter(None,paths):
        lowered=name.lower()
        if lowered.startswith(('data/','workspace/','.venv/','desktop/node_modules/','desktop/src-tauri/target/')) or lowered in ('.env',) or lowered.endswith(('.dpapi','.db','.sqlite','.pfx','.pem')):
            findings.append({'file':name,'rule':'private_path'});continue
        blob=subprocess.check_output(['git','show',':'+name],cwd=root)
        if b'\0' in blob[:8192]:continue
        checked+=1
        for line,text in enumerate(blob.decode('utf-8',errors='replace').splitlines(),1):
            for rule,pattern in rules.items():
                if pattern.search(text):findings.append({'file':name,'line':line,'rule':rule})
    print(json.dumps({'files_checked':checked,'findings':findings},ensure_ascii=False,indent=2))
    return bool(findings)

if __name__=='__main__':raise SystemExit(main())
