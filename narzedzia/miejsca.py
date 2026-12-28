"""Gdzie co lezy: na serwerze GitHuba i na Macu. Folder strony (czcionki i flagi) podaje zmienna SOCIAL_STRONA."""
import os, pathlib, shutil

REPO = pathlib.Path(os.environ.get('SOCIAL_STRONA') or pathlib.Path(__file__).resolve().parent.parent / 'strona')  # czcionki i flagi strony
_MAC = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
CHROME = _MAC if os.path.exists(_MAC) else shutil.which('google-chrome') or shutil.which('google-chrome-stable') or shutil.which('chromium') or 'google-chrome'
OPCJE = ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--window-size=1080,1350', '--force-device-scale-factor=1'] + ([] if os.path.exists(_MAC) else ['--no-sandbox', '--disable-dev-shm-usage'])
