import paramiko, os, stat
from io import StringIO

import pandas as pd
import sqlalchemy
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import (MultipleLocator, AutoMinorLocator)

import time
from plotHelper import *

# A wrapper of paramiko.SSHClient to execute command with sudo
class SshClient:
    TIMEOUT = 4

    def __init__(self, host, port, username, password, key=None, passphrase=None):
        self.username = username
        self.password = password
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        if key is not None:
            key = paramiko.RSAKey.from_private_key(StringIO(key), password=passphrase)
        self.client.connect(host, port, username=username, password=password, pkey=key, timeout=self.TIMEOUT)

    def close(self):
        if self.client is not None:
            self.client.close()
            self.client = None

    def execute(self, command, sudo=False):
        feed_password = False
        if sudo and self.username != "root":
            command = "sudo -S -p '' %s" % command
            feed_password = self.password is not None and len(self.password) > 0
        stdin, stdout, stderr = self.client.exec_command(command)
        if feed_password:
            stdin.write(self.password + "\n")
            stdin.flush()
        return {'out': stdout.readlines(), 
                'err': stderr.readlines(),
                'retval': stdout.channel.recv_exit_status()}   
        
# custom sftp client to allow directory upload
class MySFTPClient(paramiko.SFTPClient):
    def put_dir(self, source, target):
        ''' Uploads the contents of the source directory to the target path. The
            target directory needs to exists. All subdirectories in source are 
            created under target.
        '''
        for item in os.listdir(source):
            if os.path.isfile(os.path.join(source, item)):
                self.put(os.path.join(source, item), '%s/%s' % (target, item))
            else:
                self.mkdir('%s/%s' % (target, item), ignore_existing=True)
                self.put_dir(os.path.join(source, item), '%s/%s' % (target, item))
    def get_dir(self, remote_dir, local_dir):
        os.path.exists(local_dir) or os.makedirs(local_dir)
        dir_items = self.listdir_attr(remote_dir)
        for item in dir_items:
            # assuming the local system is Windows and the remote system is Linux
            # os.path.join won't help here, so construct remote_path manually
            remote_path = remote_dir + '/' + item.filename
            name = item.filename.split(' ')[0] + '.csv'
            local_path = os.path.join(local_dir, name)
            if stat.S_ISDIR(item.st_mode):
                self.get_dir(remote_path, local_path)
            else:
                self.get(remote_path, local_path)
        

    def mkdir(self, path, mode=511, ignore_existing=False):
        ''' Augments mkdir by adding an option to not fail if the folder exists  '''
        try:
            super(MySFTPClient, self).mkdir(path, mode)
        except IOError:
            if ignore_existing:
                pass
            else:
                raise

def copyDir2Remote(host, username, password, source, target):
    # copy directory
    transport = paramiko.Transport((host, 22))
    transport.connect(username=username, password=password)
    sftp = MySFTPClient.from_transport(transport)
    sftp.mkdir(target, ignore_existing=True)
    sftp.put_dir(source, target)
    sftp.close()
    
def downloadDirFromRemote(host, username, password, source, target):
    # copy directory
    transport = paramiko.Transport((host, 22))
    transport.connect(username=username, password=password)
    sftp = MySFTPClient.from_transport(transport)

    sftp.get_dir(source, target)
    sftp.close()


class BIT_Run:
    def __init__(self, dfDict, sampleId):
        self.testInfo, self.lysisReads, self.detectReads = self.runQuery(dfDict, sampleId)
        
    def updateRun(self, dfDict, sampleId):
        self.testInfo, self.lysisReads, self.detectReads = self.runQuery(dfDict, sampleId)
    
    def runQuery(self, dfDict, sampleId):
        runsTb, targetTb, readsTb = dfDict['Runs'], dfDict['TargetResults'], dfDict['Readings']
        lysisTb, assayTb = dfDict['LysisReadings'], dfDict['AssayDefinitions']
        
        runId = runsTb.loc[runsTb['SampleId'] == sampleId]['Id'].values[0]
        barcode = runsTb.loc[runsTb['SampleId'] == sampleId]['Barcode'].values[0]
        createdDate = runsTb.loc[runsTb['SampleId'] == sampleId]['CreatedDate'].values[0]
        comments = runsTb.loc[runsTb['SampleId'] == sampleId]['Comments'].values[0]
        assayId = runsTb.loc[runsTb['SampleId'] == sampleId]['AssayDefinitionId'].values[0]
        OverallResult = runsTb.loc[runsTb['SampleId'] == sampleId]['Result'].values[0]
        
        overallResultStr = None
        
        if OverallResult == POS:
            overallResultStr = 'POS'
        elif OverallResult == NEG:
            overallResultStr = 'NEG'
        elif OverallResult == UNDEFINED:
            overallResultStr = 'UNDEFINED'
        elif OverallResult == INVALID:
            overallResultStr = 'INVALID'
        
        assayName = assayTb.loc[assayTb['Id'] == assayId]['Name'].values[0]
        assayVersion = assayTb.loc[assayTb['Id'] == assayId]['Version'].values[0]
        
        lysisTime = lysisTb.loc[lysisTb['RunId'] == runId]['TimeOffsetMs'].values
        lysisTemp = lysisTb.loc[lysisTb['RunId'] == runId]['Temperature'].values
        
        # dectect reads
        # target and reuslt
        Wells = targetTb.loc[targetTb['RunId'] == runId]['Well'].values
        ChLabel = targetTb.loc[targetTb['RunId'] == runId]['Name'].values
        ChResult = targetTb.loc[targetTb['RunId'] == runId]['Result'].values
        ChVolDiff = targetTb.loc[targetTb['RunId'] == runId]['VoltageDifference'].values
        
        # temperature
        cartTemp = readsTb.loc[readsTb['RunId'] == runId]['CartTemp'].values
        adcTemp = readsTb.loc[readsTb['RunId'] == runId]['AdcTemp'].values
        
        # PD reads
        detectTime = readsTb.loc[readsTb['RunId'] == runId]['TimeOffsetMs'].values
        chList = ['PD1', 'PD2', 'PD3', 'PD4', 'PD5']
        pdReads = []
        for ch in chList:
            signal = readsTb.loc[readsTb['RunId'] == runId][ch].values
            pdReads.append(signal)


        testInfo = {'SampleId': sampleId, 'Barcode': barcode, 'CreatedDate': createdDate, 'OverallResult': \
            overallResultStr, 'Assay.Name': assayName, 'Assay.Version': assayVersion, 'Comments': comments, 'RunId': runId}
        lysisReads = [lysisTime, lysisTemp]
        detectReads ={'Time': detectTime, 'CartTemp': cartTemp, 'AdcTemp': adcTemp, 'Signals': pdReads, 'Well': Wells, 'Target': ChLabel, 'ChResult': ChResult, 'ChVolDiff': ChVolDiff}
        
        return testInfo, lysisReads, detectReads

def sql2Dataframes():
    db_name = "cxl.db"
    table_name = ['Runs', 'TargetResults', 'Readings', 'LysisReadings','AssayDefinitions']
    dfDict = {}

    engine = sqlalchemy.create_engine("sqlite:///%s" % db_name, execution_options={"sqlite_raw_colnames": True})
    for table in table_name:
        df = pd.read_sql_table(table, engine)
        dfDict[table] = df
    return dfDict

def plotAllRuns(dfDict, deviceDate):
    cwd = os.getcwd()
    savePath = os.path.join(cwd, 'plots')

    if not os.path.isdir(savePath):
        os.mkdir(savePath)
    runsTb = dfDict['Runs']
    
    sampleIdLt = runsTb['SampleId'].values.flatten()
    run = BIT_Run(dfDict, sampleIdLt[0])
    
    cnt = 0
    cntLimit = 50
    
    for sampleId in sampleIdLt:
        run.updateRun(dfDict, sampleId)
        testInfo, detectReads = run.testInfo, run.detectReads
        
        barcode = testInfo['Barcode']
        OverallResult = testInfo['OverallResult']
        ChLabel = detectReads['Target']
        ChResult = detectReads['ChResult']
        
        info = [sampleId, barcode, ChLabel, ChResult, OverallResult]
        plt = plotter(detectReads['Time'], detectReads['Signals'], info)
        plt.savefig(os.path.join(savePath, f'{deviceDate}-{sampleId}-{OverallResult}.png'))
        csvBuild(run, deviceDate)
        
        cnt += 1
        if cnt >= cntLimit:
            break


def csvBuild(run, deviceDate):
    testInfo, lysisReads, detectReads = run.testInfo, run.lysisReads, run.detectReads
    sampleId = testInfo['SampleId']
    overallResult = testInfo['OverallResult']
    cwd = os.getcwd()
    savePath = os.path.join(cwd, 'csvs')
    if not os.path.isdir(savePath):
        os.mkdir(savePath)
    
    csvFileName = f'{deviceDate}-{sampleId}-{overallResult}.csv'
    csvFile = os.path.join(savePath, csvFileName)
    
    with open(csvFile,'w', newline = '') as file:
        header = ''
        data = ''
        
        for key, value in testInfo.items():
            header += f'{key},'
            data += f'{value},'
        header = header[:-1] + '\n'
        data = data[:-1] + '\n'
        file.write(header)
        file.write(data)
        file.write('\n')
        
        file.write('LysisType,LysisReadings\n')
        file.write('Time,'+','.join(map(str, lysisReads[0]))+'\n')
        file.write('Temp,'+','.join(map(str, lysisReads[1]))+'\n')
        file.write('\n')
        file.write('Well,Type,TargetName,Result,VoltageDifference,Readings\n')
        file.write(',Time,,,,'+','.join(map(str, detectReads['Time']))+'\n')
        file.write(',CartTemp,,,,'+','.join(map(str, detectReads['CartTemp']))+'\n')
        file.write(',AdcTemp,,,,'+','.join(map(str, detectReads['AdcTemp']))+'\n')
        for i in range(5):
            well = detectReads['Well'][i]
            targetName = detectReads['Target'][i]
            result = 'Amplified' if detectReads['ChResult'][i] == 1 else 'NotAmplified'
            voltageDifference = detectReads['ChVolDiff'][i]
            signal = detectReads['Signals'][i]
            file.write(f'{well},Target,{targetName},{result},{voltageDifference},'+','.join(map(str, signal))+'\n')


def plotter(time, signalList, testInfo):

    plt.style.use('seaborn-v0_8-bright')

    plt.rc('axes', linewidth=2)
    font = {'weight' : 'bold',
    'size'   : 21}
    plt.rc('font', **font)

    x = time / 60000 - 5
    y1, y2, y3, y4, y5 = signalList
    yMin, yMax = 0, 500

    sampleId, barcode, ChLabel, ChResult, OverallResult = testInfo
    print(sampleId)

    featList = np.zeros((5,5))

    if len(signalList) != 0:

        for i in range(5):
            if len(signalList[i]) >= 9:
                _, diff, cp, stepWidth, avgRate, maxDiff= labelSteps(smooth(signalList[i]))
            else:
                _, diff, cp, stepWidth, avgRate, maxDiff= labelSteps(signalList[i])
                
            if diff == 0 and len(signalList[i]) >= 50:
                diff = round(consecutiveSum(np.diff(signalList[i]), 50), 1)
            featList[i] = [diff, cp, stepWidth, avgRate, maxDiff]

    plt.figure(num=None, figsize=(24, 6), dpi=60)
    ax = plt.subplot(111)
    ax.plot(x, y1, color = 'r', linewidth=2, label=ChLabel[0])
    ax.plot(x, y2, color = '#35ff35', linewidth=2, label=ChLabel[1])
    ax.plot(x, y3, color = '#3535ff', linewidth=2, label=ChLabel[2])
    ax.plot(x, y4, color = '#35ffff', linewidth=2, label=ChLabel[3])
    ax.plot(x, y5, color = '#ff35ff', linewidth=2, label=ChLabel[4])
    plt.xlabel('Time (mins)', fontsize = 19, fontweight = 'bold')
    plt.ylabel('Signal (mvs)', fontsize = 19, fontweight = 'bold')
        
    title = f'{sampleId}-{barcode}-{OverallResult}'
    plt.title(title, fontsize = 20, fontweight = 'bold')
    box = ax.get_position()
    ax.set_position([box.x0*0.35, box.y0, box.width * 1.2, box.height])
    ax.grid(linestyle = '-.')
    ax.legend(loc='upper right',  ncol=1)
    # Print diffs data in plot
    diffs_text = 'Diffs(mvs) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    (featList[0][0], featList[1][0], featList[2][0], featList[3][0], featList[4][0])
    Tqs_text = 'Tqs(mins) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    (featList[0][1], featList[1][1], featList[2][1], featList[3][1], featList[4][1])
    avgRate_text = 'avgRate(C/10sec) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    (featList[0][3], featList[1][3], featList[2][3], featList[3][3], featList[4][3])
    text_location = int(0.9 * yMax)
    lineSpace = int((yMax - yMin)* 0.1)
    plt.text(-4, text_location, diffs_text)
    plt.text(-4, text_location - lineSpace, Tqs_text)
    # plt.text(-4, 400, maxRate_text)
    plt.text(-4, text_location - 2 * lineSpace, avgRate_text)

    #ax.legend(loc='upper left')
    plt.axis([-5,30, yMin, yMax])
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.xaxis.set_major_formatter('{x:.0f}')
    ax.xaxis.set_minor_locator(MultipleLocator(2.5))

    major_locator = (yMax - yMin) / 10
    ax.yaxis.set_major_locator(MultipleLocator(major_locator))
    ax.yaxis.set_major_formatter('{x:.0f}')
    ax.yaxis.set_minor_locator(MultipleLocator(major_locator / 2))

    #plt.tight_layout()
    return plt

def getDb():
    host = '169.254.21.151'
    username = 'torizon'
    password = 'torizon1'
    ssh = SshClient(host, 22, username, password)
    dbPath = 'cxldnabit_web:/sqlite/cxl.db'
    stdin, stdout, stderr = ssh.client.exec_command(f'docker cp {dbPath} /var/rootdirs/home/torizon')
    exit_status = stdout.channel.recv_exit_status() 
    
    # config sftp
    dirSource = '/var/rootdirs/home/torizon/cxl.db'
    target = os.path.join(os.getcwd(), 'cxl.db')
    sftp = MySFTPClient.from_transport(ssh.client.get_transport())
    if exit_status == 0:
        sftp.get(dirSource, target)
    else:
        print('Failed to copy db file')
    ssh.client.exec_command('rm /var/rootdirs/home/torizon//cxl.db')  
    
if __name__ == '__main__':
    USER_CANCELLED = 0
    POS = 1
    NEG = 2
    UNDEFINED = 3
    INVALID = 4
    # import sys
    # app = QtWidgets.QApplication(sys.argv)
    # Form = PlotView_Widget()
    # Form.show()
    # sys.exit(app.exec_())
    
    start_time = time.time()
    deviceDate = input("Input YYYY-MM-DD_Device S/N: ")
    # deviceDate = '2023-08-24_N010'
    getDb()
    dfList = sql2Dataframes()
    plotAllRuns(dfList, deviceDate)
    
    print("--- %s seconds ---" % (time.time() - start_time))