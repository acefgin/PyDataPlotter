from PyQt5 import QtCore, QtWidgets
from PyQt5.QtCore import QDir
from PyQt5.QtWidgets import *
from BITPlotView_ui import Ui_BITPlotView

class PlotView_Widget(QtWidgets.QWidget, Ui_BITPlotView):
    def __init__(self, parent=None):
        super(PlotView_Widget, self).__init__(parent)
        self.setupUi(self)
        self.host = '169.254.21.151'
        self.username = 'torizon'
        self.password = 'torizon1'
        self.pushButton.clicked.connect(self.connect)
    
    def connect(self):
        self.ssh = SshClient(self.host, 22, self.username, self.password)
        dbPath = 'cxldnabit_web:/sqlite/cxl.db'
        self.ssh.client.exec_command(f'docker cp {dbPath} /var/rootdirs/home/torizon/')
                                     
        dirSource = '/var/rootdirs/home/torizon/cxl.db'
        target = os.path.join(os.getcwd(), 'cxl.db')
        
        sftp = MySFTPClient.from_transport(self.ssh.client.get_transport())
        sftp.get(dirSource, target)
        self.ssh.client.exec_command('rm /var/rootdirs/home/torizon//cxl.db')
    
    def db2Plots(self):
        pass