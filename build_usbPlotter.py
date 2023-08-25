import PyInstaller.__main__, os

PyInstaller.__main__.run([
    'sshPlot.py',
    '--clean',
    '--log-level=WARN',
    '--noconfirm',
    '--onefile',
    '--console',
    '--icon=multitestPlotter.ico',
    '--distpath=./',
    '-n BIT_USBcPlotter'
])

os.rmdir('build')