"""Launch an installed Playwright browser, with overrides for local development."""
import os
from pathlib import Path


def launch(p, engine='chromium'):
    runner = getattr(p, engine)
    explicit = os.getenv('ATLAS_'+engine.upper())
    if explicit:
        return runner.launch(executable_path=explicit)
    if Path(runner.executable_path).exists():
        return runner.launch()
    # Local macOS installations may use a different Playwright cache revision.
    pattern = {'chromium': 'chromium_headless_shell-*/*/chrome-headless-shell',
               'webkit': 'webkit-*/pw_run.sh',
               'firefox': 'firefox-*/firefox/Nightly.app/Contents/MacOS/firefox'}[engine]
    installed = sorted((Path.home()/'Library/Caches/ms-playwright').glob(pattern))
    if installed:
        return runner.launch(executable_path=str(installed[-1]))
    return runner.launch()
