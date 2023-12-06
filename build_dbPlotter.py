import PyInstaller.__main__, os

PyInstaller.__main__.run([
    'db2Plots.py',
    '--clean',
    '--log-level=WARN',
    '--noconfirm',
    '--onefile',
    '--console',
    '--add-data=db2Plots.bat;.',
    '--icon=multitestPlotter.ico',
    '--distpath=./',
    '-n BitDbPlotter'
])

os.rmdir('build')