import os, csv, glob
import time, datetime

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import (MultipleLocator, AutoMinorLocator)

from slidingWin import *
from stepsFilter import *

import sys

def csvPlotter(folderPath, filename, showCurve = [True, True, True, True, True]):

    print(os.path.splitext(os.path.basename(filename))[0])
    plt.style.use('seaborn-bright')

    plt.rc('axes', linewidth=2)
    font = {'weight' : 'bold',
    'size'   : 21}
    plt.rc('font', **font)

    x = []
    signalList = []
    y1 = []
    y2 = []
    y3 = []
    y4 = []
    y5 = []

    rlt = []
    idInfo = []
    ChResult = []
    OverallResult = ""

    colors = ['r', '#35ff35', '#35ffff', '#35ffff', '#ff35ff']
    labels = ['Ch1', 'Ch2', 'Ch3', 'Ch4', 'Ch5']

    with open(os.path.join(folderPath, filename),'r') as csvfile:
        plots = csv.reader(csvfile, delimiter=',')
        idx = 0
        headerDist = {}

        for row in plots:
            if idx == 0:
                for n, header in enumerate(row):
                    headerDist[header] = n
            if idx == 1:
                idInfo.append([row[0], row[headerDist["Barcode"]]])
                OverallResult = row[headerDist["OverallResult"]]
            if idx == 8:
                x = row[7:]
                x = [float(i)/1000/60 - 5 for i in x]
            if idx == 11:
                ChResult.append(row[5])
                y1 = row[7:]
                rlt.append(row[6])
                y1 = np.array([float(i) for i in y1])
                if len(y1) >= 9: signalList.append(smooth(y1))
            if idx == 12:
                ChResult.append(row[5])
                y2 = row[7:]
                rlt.append(row[6])
                y2 = np.array([float(i) for i in y2])
                if len(y2) >= 9: signalList.append(smooth(y2))
            if idx == 13:
                ChResult.append(row[5])
                y3 = row[7:]
                rlt.append(row[6])
                y3 = np.array([float(i) for i in y3])
                if len(y3) >= 9: signalList.append(smooth(y3))
            if idx == 14:
                ChResult.append(row[5])
                y4 = row[7:]
                rlt.append(row[6])
                y4 = np.array([float(i) for i in y4])
                if len(y4) >= 9: signalList.append(smooth(y4))
            if idx == 15:
                ChResult.append(row[5])
                y5 = row[7:]
                rlt.append(row[6])
                y5 = np.array([float(i) for i in y5])
                if len(y5) >= 9: signalList.append(smooth(y5))

            idx += 1

    featList = np.zeros((5,5))

    if len(signalList) != 0:

        for i in range(5):
            _, diff, cp, stepWidth, avgRate, maxDiff= labelSteps(signalList[i])
            if diff == 0 and len(signalList[i]) >= 50:
                diff = round(consecutiveSum(np.diff(signalList[i]), 50), 1)
            featList[i] = [diff, cp, stepWidth, avgRate, maxDiff]

    plt.figure(num=None, figsize=(24, 6), dpi=40)
    ax = plt.subplot(111)

    Y = [y1, y2, y3, y4, y5]
    for n in range(5):
        if showCurve[n]:
            ax.plot(x, Y[n], color = colors[n], linewidth=2, label=labels[n])

    plt.xlabel('Time (mins)', fontsize = 19, fontweight = 'bold')
    plt.ylabel('Signal (mvs)', fontsize = 19, fontweight = 'bold')
    plt.title('{}'.format(os.path.splitext(os.path.split(filename)[1])[0]), fontsize = 20, fontweight = 'bold')
    box = ax.get_position()
    ax.set_position([box.x0*0.35, box.y0, box.width * 1.2, box.height])
    ax.grid(linestyle = '-.')
    ax.legend(loc='upper right',  ncol=5)
    # Print diffs data in plot
    diffs_text = 'Diffs(mvs) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    (featList[0][0], featList[1][0], featList[2][0], featList[3][0], featList[4][0])
    Tqs_text = 'Tqs(mins) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    (featList[0][1], featList[1][1], featList[2][1], featList[3][1], featList[4][1])
    # maxRate_text = 'maxRate(C/10sec) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    # (featList[0][4], featList[1][4], featList[2][4], featList[3][4], featList[4][4])
    avgRate_text = 'avgRate(C/10sec) = Ch1:{}, Ch2:{}, Ch3:{}, Ch4:{}, Ch5:{}'.format\
    (featList[0][3], featList[1][3], featList[2][3], featList[3][3], featList[4][3])
    plt.text(-4, 440, diffs_text)
    plt.text(-4, 400, Tqs_text)
    # plt.text(-4, 400, maxRate_text)
    plt.text(-4, 360, avgRate_text)

    #ax.legend(loc='upper left')
    plt.axis([-5,30,40,480])
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.xaxis.set_major_formatter('{x:.0f}')
    ax.xaxis.set_minor_locator(MultipleLocator(2.5))

    ax.yaxis.set_major_locator(MultipleLocator(40))
    ax.yaxis.set_major_formatter('{x:.0f}')
    ax.yaxis.set_minor_locator(MultipleLocator(20))

    #plt.tight_layout()
    plt.savefig(os.path.join(folderPath, '{}.png'.format(os.path.splitext(os.path.split(filename)[1])[0])))

    return idInfo, OverallResult, featList

if __name__=='__main__':

    filePath = sys.argv[1]
    showCurve = [False, True, False, False, False]
    cwd = os.path.dirname(filePath)
    print(cwd, filePath)

    idInfo, overallRlt, featList = csvPlotter(cwd, filePath, showCurve)
