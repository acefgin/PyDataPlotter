import time
import sys
import os

import pandas as pd
import numpy as np
import sqlalchemy
import matplotlib.pyplot as plt
from matplotlib.ticker import (MultipleLocator, AutoMinorLocator)
from plotHelper import stepCalculator, lampStep, consecutiveSum, standardize

SENSITIVITYRATIO = 1.25

        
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
        detectReads ={'Time': detectTime, 'CartTemp': cartTemp, 'AdcTemp': adcTemp, 'Signals': np.array(pdReads), 'Well': Wells, 'Target': ChLabel, 'ChResult': ChResult, 'ChVolDiff': ChVolDiff}
        
        return testInfo, lysisReads, detectReads

def sql2Dataframes(dbFilePath):

    table_name = ['Runs', 'TargetResults', 'Readings', 'LysisReadings','AssayDefinitions']
    dfDict = {}

    engine = sqlalchemy.create_engine("sqlite:///%s" % dbFilePath, execution_options={"sqlite_raw_colnames": True})
    for table in table_name:
        df = pd.read_sql_table(table, engine)
        dfDict[table] = df
    return dfDict


def plotRawAndStandardized(time, raw_signal, standardized_signal, params):
    plt.style.use('seaborn-v0_8-bright')

    plt.rc('axes', linewidth=2)
    font = {'weight' : 'bold',
    'size'   : 21}
    plt.rc('font', **font)

    plt.figure(num=None, figsize=(24, 6), dpi=60)
    ax = plt.subplot(111)
    time = time / 60000 - 5
    yMin, yMax = -10, 350

    ax.plot(time, raw_signal, color='r', linewidth=2, label='Raw Signal')
    ax.plot(time, standardized_signal, color='b', linewidth=2, label='Standardized Signal')
    plt.xlabel('Time (mins)', fontsize=19, fontweight='bold')
    plt.ylabel('Signal (mvs)', fontsize=19, fontweight='bold')
    
    id = params['sampleId']
    label = params['ChLabel']
    stdFactor = params['stdFactor']
    title = f'{id}-{label}-stdFactor_{stdFactor}'
    plt.title(title, fontsize=20, fontweight='bold')
    box = ax.get_position()
    ax.set_position([box.x0 * 0.35, box.y0, box.width * 1.2, box.height])
    ax.grid(linestyle='-.')
    ax.legend(loc='upper right', ncol=1)
    plt.axis([-5, 30, -10, 350])
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.xaxis.set_major_formatter('{x:.0f}')
    ax.xaxis.set_minor_locator(MultipleLocator(2.5))
    major_locator = (350 - (-10)) / 12
    ax.yaxis.set_major_locator(MultipleLocator(major_locator))
    ax.yaxis.set_major_formatter('{x:.0f}')
    ax.yaxis.set_minor_locator(MultipleLocator(major_locator / 2))

    text_location = int(0.9 * yMax)
    lineSpace = int((yMax - yMin)* 0.1)
    rawStep = stepCalculator(raw_signal)
    _, raw_diff, _, _, _, _= rawStep.getResults()

    standardizedStep = stepCalculator(standardized_signal)
    _, standardized_diff, _, _, _, _ = standardizedStep.getResults()

    diffText = f'Step Diff(mvs): raw vs. standardized = {raw_diff} <> {standardized_diff}'
    plt.text(-4, text_location, diffText)
    return plt

def plotEval(dfDict):
    cwd = os.getcwd()
    savePath = os.path.join(cwd, 'plots')

    if not os.path.isdir(savePath):
        os.mkdir(savePath)
    runsTb = dfDict['Runs']

    sampleIdLt = runsTb['SampleId'].values.flatten()
    run = BIT_Run(dfDict, sampleIdLt[0])

    print("Runs exporting (sampleId-barcode-result):")
    for sampleId in sampleIdLt:
        run.updateRun(dfDict, sampleId)
        testInfo, detectReads = run.testInfo, run.detectReads

        OverallResult = testInfo['OverallResult']
        if OverallResult == None:
            continue

        barcode = testInfo['Barcode']
        ChLabel = detectReads['Target']
        ChResult = detectReads['ChResult']


        detectReadings = detectReads['Signals']

        standardized_readings = []
        std_mean = 0
        stdList = []
        for signal in detectReadings:
            standardized_signal, sensor_std = standardize(signal)
            standardized_readings.append(standardized_signal)
            stdList.append(sensor_std)
            std_mean += sensor_std
        std_mean /= 5
        standardized_readings = [std_mean * signal for signal in standardized_readings]


        for i in range(5):
            params = {'sampleId': sampleId, 'ChLabel': ChLabel[i], 'stdFactor': stdList[i], 'raw_diff': std_mean, 'standardized_diff': stdList[i]}
            plt = plotRawAndStandardized(detectReads['Time'], detectReadings[i], standardized_readings[i], params)
            plt.savefig(os.path.join(savePath, f'{sampleId}-{ChLabel[i]}-stdFactor_{stdList[i]}.png'))
            plt.close()
        csvBuild(run, 'NABITB002')
    print("--- %s records exported ---" % (len(sampleIdLt)))

def plotAllRuns(dfDict, deviceDate, PDboardVersion, standardizeFlag):
    cwd = os.getcwd()
    savePath = os.path.join(cwd, 'plots')

    if not os.path.isdir(savePath):
        os.mkdir(savePath)
    runsTb = dfDict['Runs']
    
    sampleIdLt = runsTb['SampleId'].values.flatten()
    run = BIT_Run(dfDict, sampleIdLt[0])
    
    if PDboardVersion == '':
        PDboardVersion = '2'
    if standardizeFlag == '':
        standardizeFlag = 'n'

    print("Runs exporting (sampleId-barcode-result):")
    for sampleId in sampleIdLt:
        run.updateRun(dfDict, sampleId)
        testInfo, detectReads = run.testInfo, run.detectReads
        
        OverallResult = testInfo['OverallResult']
        if OverallResult == None:
            continue
        barcode = testInfo['Barcode']
        ChLabel = detectReads['Target']
        ChResult = detectReads['ChResult']
        
        info = [sampleId, barcode, ChLabel, ChResult, OverallResult]

        detectReadings = []
        if PDboardVersion == '1':
            detectReadings = detectReads['Signals']
        elif PDboardVersion == '2':
            detectReadings = SENSITIVITYRATIO * detectReads['Signals']
        else:
            print('Invalid PD board version')
            break

        if standardizeFlag.lower() == 'y':
            z_norm_readings = []
            std_mean = 0
            for signal in detectReadings:
                z_norm_signal, sensor_std = standardize(signal)
                z_norm_readings.append(z_norm_signal)
                std_mean += sensor_std
            std_mean /= 5
            detectReadings = [std_mean * signal for signal in z_norm_readings]
        else:
            detectReadings = [signal for signal in detectReadings]

        plt = plotter(detectReads['Time'], detectReadings, info)
        
        plt.savefig(os.path.join(savePath, f'{deviceDate}-{sampleId}-{OverallResult}.png'))
        csvBuild(run, deviceDate)
        plt.close()
    print("--- %s records exported ---" % (len(sampleIdLt)))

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
    yMin, yMax = -10, 350

    sampleId, barcode, ChLabel, ChResult, OverallResult = testInfo
    print(f"{sampleId}-{barcode}-{OverallResult}")


    featList = np.zeros((5,5))

    if len(signalList) != 0:

        for i in range(5):
            
            stepDetected = stepCalculator(signalList[i])
            _, diff, cp, stepWidth, avgRate, maxDiff= stepDetected.getResults()
                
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

    major_locator = (yMax - yMin) / 12
    ax.yaxis.set_major_locator(MultipleLocator(major_locator))
    ax.yaxis.set_major_formatter('{x:.0f}')
    ax.yaxis.set_minor_locator(MultipleLocator(major_locator / 2))

    #plt.tight_layout()
    return plt
    
if __name__ == '__main__':
    USER_CANCELLED = 0
    POS = 1
    NEG = 2
    UNDEFINED = 3
    INVALID = 4
    # dbFilePath = sys.argv[1]
    # start_time = time.time()
    # deviceDate = input("Input YYYY-MM-DD_Device S/N: ")
    # PDboardVersion = input("Input PD board version (1 or 2, default 2): ")
    # standardizeFlag = input("Standardize signal? (y/N): ")

    # dfList = sql2Dataframes(dbFilePath)
    # plotAllRuns(dfList, deviceDate, PDboardVersion, standardizeFlag)

    # print("--- %s seconds used---" % round(time.time() - start_time, 2))


    # test script
    
    dbFilePath = './Dbs/NABITB002.db'
    dfList = sql2Dataframes(dbFilePath)
    plotEval(dfList)