import PyInstaller.__main__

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