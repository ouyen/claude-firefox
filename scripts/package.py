#!/usr/bin/env python3
from pathlib import Path
import base64,hashlib,io,json,os,subprocess,tempfile,zipfile
root=Path(__file__).resolve().parents[1]
artifacts=root/'artifacts'
artifacts.mkdir(exist_ok=True)
apks=list((root/'source/obj-claude').glob('**/fenix/app/outputs/apk/debug/*arm64*.apk'))
assert len(apks)==1, f'Expected one ARM64 Fenix APK, got {apks}'
sdk=Path(os.environ['ANDROID_HOME'])
bt=max((sdk/'build-tools').iterdir(),key=lambda p:tuple(int(n) for n in p.name.split('.') if n.isdigit()))
output=artifacts/'Claude-Firefox-arm64.apk'
with tempfile.TemporaryDirectory() as directory:
    key=Path(directory)/'release.p12'
    key.write_bytes(base64.b64decode(os.environ['ANDROID_KEYSTORE_B64'],validate=True))
    key.chmod(0o600)
    with (root/'logs/signing.log').open('w') as log:
        subprocess.run([str(bt/'apksigner'),'sign','--ks',str(key),'--ks-key-alias','claude',
                        '--ks-pass','env:ANDROID_KEYSTORE_PASSWORD','--out',str(output),str(apks[0])],
                       check=True,stdout=log,stderr=subprocess.STDOUT)
with (root/'logs/signature-check.log').open('w') as log:
    subprocess.run([str(bt/'apksigner'),'verify','--verbose',str(output)],check=True,stdout=log,stderr=subprocess.STDOUT)
result=subprocess.run([str(bt/'aapt2'),'dump','badging',str(output)],check=True,capture_output=True,text=True)
(root/'logs/apk-manifest.log').write_text(result.stdout+result.stderr)
assert "package: name='org.mozilla.firefox.claude'" in result.stdout
assert "application-label:'Claude Firefox'" in result.stdout
assert "native-code: 'arm64-v8a'" in result.stdout
with zipfile.ZipFile(output) as z:
    assert not any(n.startswith('assets/lspatch/') for n in z.namelist())
    omni=[n for n in z.namelist() if n.endswith('omni.ja')]
    assert len(omni)==1,omni
    with zipfile.ZipFile(io.BytesIO(z.read(omni[0]))) as inner:
        names=[n for n in inner.namelist() if n.endswith('GeckoViewStartup.sys.mjs')]
        assert len(names)==1,names
        js=inner.read(names[0]).decode()
        assert 'Claude Firefox: lock the default branch' in js
        assert 'Services.prefs.lockPref(name)' in js
        for pref in ('media.peerconnection.enabled','network.http.http3.enable','intl.accept_languages'):
            assert pref in js
    dex=[z.read(n) for n in z.namelist() if n.endswith('.dex')]
    assert any(b'America/New_York' in data for data in dex)
    assert any(b'ClaudeEnvironment' in data for data in dex)
sha=hashlib.sha256(output.read_bytes()).hexdigest()
(artifacts/'SHA256SUMS').write_text(f'{sha}  {output.name}\n')
upstream=dict(line.strip().split('=',1) for line in (root/'upstream.env').read_text().splitlines() if '=' in line)
(artifacts/'build-info.json').write_text(json.dumps({
    'name':'Claude Firefox','package':'org.mozilla.firefox.claude','architecture':'arm64-v8a',
    'upstream':upstream,'buildCommit':os.getenv('GITHUB_SHA'),'run':os.getenv('GITHUB_RUN_ID'),
    'nativeEngine':'Mozilla prebuilt artifact; Java and JS built from patched source',
    'variant':'debug, unminified, locally signed; no LSPatch',
    'sha256':sha,'deviceValidation':'Not yet performed'
},indent=2)+'\n')
print('APK signature, package, branding, ARM64, compiled policy and absence of LSPatch verified.')
