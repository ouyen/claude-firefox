#!/usr/bin/env python3
"""Check the important startup ordering and policies against patched upstream source."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def read(p): return (root/p).read_text()
gradle=read('mobile/android/fenix/app/build.gradle')
assert 'applicationId "org.mozilla.firefox.claude"' in gradle
assert 'applicationIdSuffix ""' in gradle
thread=read('mobile/android/geckoview/src/main/java/org/mozilla/gecko/GeckoThread.java')
loader=thread[thread.index('  private static void loadGeckoLibs('):]
assert loader.index('Os.setenv("TZ", "America/New_York"') < loader.index('GeckoLoader.loadGeckoLibs(context)')
runtime=read('mobile/android/geckoview/src/main/java/org/mozilla/geckoview/GeckoRuntime.java')
for name,value in [('media.peerconnection.enabled','false'),('network.http.http3.enable','false'),('network.dns.disablePrefetch','true')]:
    assert runtime.index(f'prefs.put("{name}", {value})') < runtime.index('if (!GeckoThread.init(info))')
js=read('mobile/shared/components/geckoview/GeckoViewStartup.sys.mjs')
assert js.index('Services.prefs.lockPref(name)') < js.index('case "profile-after-change"')
settings=read('mobile/android/geckoview/src/main/java/org/mozilla/geckoview/GeckoRuntimeSettings.java')
assert 'return "en-US,en";' in settings
assert 'mRequestedLocales = requestedLocales;' not in settings
app=read('mobile/android/fenix/app/src/main/java/org/mozilla/fenix/FenixApplication.kt')
assert 'init {\n        ClaudeEnvironment.applyDefaults()' in app
print('Source policy checks passed: per-process TZ before libxul, initial prefs before engine, locks, locale and identity.')
