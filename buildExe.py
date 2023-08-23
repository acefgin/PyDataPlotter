import PyInstaller.__main__, os

PyInstaller.__main__.run([
    'multitestPlotter.py',
    '--clean',
    '--log-level=WARN',
    '--noconfirm',
    '--onefile',
    '--console',
    '--add-data=multitestPlotter.bat;.',
    '--icon=multitestPlotter.ico',
    '--distpath=./',
    '-n BITplotter'
])

os.rmdir('build')