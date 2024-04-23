import os, csv, glob
import matplotlib.pyplot as plt
import numpy as np

class BIT_Run:
	def __init__(self, dfDict, sampleId):
		pass

def smooth(x,window_len=10,window='hanning'):
	"""smooth the data using a window with requested size.

	This method is based on the convolution of a scaled window with the signal.
	The signal is prepared by introducing reflected copies of the signal
	(with the window size) in both ends so that transient parts are minimized
	in the begining and end part of the output signal.

	input:
		x: the input signal
		window_len: the dimension of the smoothing window; should be an odd integer
		window: the type of window from 'flat', 'hanning', 'hamming', 'bartlett', 'blackman'
			flat window will produce a moving average smoothing.

	output:
		the smoothed signal

	example:

	t=linspace(-2,2,0.1)
	x=sin(t)+randn(len(t))*0.1
	y=smooth(x)

	see also:

	numpy.hanning, numpy.hamming, numpy.bartlett, numpy.blackman, numpy.convolve
	scipy.signal.lfilter

	TODO: the window parameter could be the window itself if an array instead of a string
	NOTE: length(output) != length(input), to correct this: return y[(window_len/2-1):-(window_len/2)] instead of just y.
	"""

	if x.ndim != 1:
		raise ValueError("smooth only accepts 1 dimension arrays.")

	if x.size < window_len:
		raise ValueError("Input vector needs to be bigger than window size.")


	if window_len<3:
		return x


	if not window in ['flat', 'hanning', 'hamming', 'bartlett', 'blackman']:
		raise ValueError("Window is on of 'flat', 'hanning', 'hamming', 'bartlett', 'blackman'")


	s = np.r_[x[window_len-1:0:-1],x,x[-2:-window_len-1:-1]]
	#print(len(s))
	if window == 'flat': #moving average
		w = np.ones(window_len,'d')
	else:
		w = eval('np.'+window+'(window_len)')

	y = np.convolve(w/w.sum(),s,mode='valid')
	return np.round(y, decimals = 3)

def consecutiveSum(arr, window_len):
	if arr.ndim != 1:
		raise ValueError("smooth only accepts 1 dimension arrays.")

	arrSize = arr.size

	if arrSize < window_len:
		length = arrSize
	length = window_len
	maxSum = np.float64(1.0)
	for i in range(length):
		maxSum += arr[i]
	windowSum = maxSum
	for i in range(length,arrSize):
		windowSum += arr[i] - arr[i - length]
		maxSum = np.maximum(maxSum, windowSum)
	return maxSum

def standardize(arr):
	if len(arr) < 10:
		return arr, 1
	diffArr = np.diff(arr)
	tailR, baseL= 0, 0
	baseLen = 0
	for i in range(0, len(diffArr)):
		if diffArr[i] < -4:
			continue
		if tailR == 0:
			tailR = i
		if  baseL == 0 and diffArr[i] > 0:
			baseL = i
		if baseL != 0 and np.abs(diffArr[i]) < 0.3:
			baseLen += 1
			if baseLen > 30:
				break
	sensorStd = round(np.std(arr[:tailR]) , 2)
	baseline = round(np.mean(arr[baseL:baseL + baseLen]), 2)
		
	if sensorStd < 1:
		sensorStd = 1
	# need to define per device value multiplier
	return (arr - baseline) / sensorStd, sensorStd

def sql2Dataframes(dbFilePath):

    table_name = ['Runs', 'TargetResults', 'Readings', 'LysisReadings','AssayDefinitions']
    dfDict = {}

    engine = sqlalchemy.create_engine("sqlite:///%s" % dbFilePath, execution_options={"sqlite_raw_colnames": True})
    for table in table_name:
        df = pd.read_sql_table(table, engine)
        dfDict[table] = df
    return dfDict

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

# class BIT_Run:
#     def __init__(self, dfDict, sampleId):
#         self.testInfo, self.lysisReads, self.detectReads = self.runQuery(dfDict, sampleId)
        
#     def updateRun(self, dfDict, sampleId):
#         self.testInfo, self.lysisReads, self.detectReads = self.runQuery(dfDict, sampleId)
    
#     def runQuery(self, dfDict, sampleId):
#         runsTb, targetTb, readsTb = dfDict['Runs'], dfDict['TargetResults'], dfDict['Readings']
#         lysisTb, assayTb = dfDict['LysisReadings'], dfDict['AssayDefinitions']
        
#         runId = runsTb.loc[runsTb['SampleId'] == sampleId]['Id'].values[0]
#         barcode = runsTb.loc[runsTb['SampleId'] == sampleId]['Barcode'].values[0]
#         createdDate = runsTb.loc[runsTb['SampleId'] == sampleId]['CreatedDate'].values[0]
#         comments = runsTb.loc[runsTb['SampleId'] == sampleId]['Comments'].values[0]
#         assayId = runsTb.loc[runsTb['SampleId'] == sampleId]['AssayDefinitionId'].values[0]
#         OverallResult = runsTb.loc[runsTb['SampleId'] == sampleId]['Result'].values[0]
        
#         overallResultStr = None
#         USER_CANCELLED = 0
#         POS = 1
#         NEG = 2
#         UNDEFINED = 3
#         INVALID = 4
        
#         if OverallResult == POS:
#             overallResultStr = 'POS'
#         elif OverallResult == NEG:
#             overallResultStr = 'NEG'
#         elif OverallResult == UNDEFINED:
#             overallResultStr = 'UNDEFINED'
#         elif OverallResult == INVALID:
#             overallResultStr = 'INVALID'
        
#         assayName = assayTb.loc[assayTb['Id'] == assayId]['Name'].values[0]
#         assayVersion = assayTb.loc[assayTb['Id'] == assayId]['Version'].values[0]
        
#         lysisTime = lysisTb.loc[lysisTb['RunId'] == runId]['TimeOffsetMs'].values
#         lysisTemp = lysisTb.loc[lysisTb['RunId'] == runId]['Temperature'].values
        
#         # dectect reads
#         # target and reuslt
#         Wells = targetTb.loc[targetTb['RunId'] == runId]['Well'].values
#         ChLabel = targetTb.loc[targetTb['RunId'] == runId]['Name'].values
#         ChResult = targetTb.loc[targetTb['RunId'] == runId]['Result'].values
#         ChVolDiff = targetTb.loc[targetTb['RunId'] == runId]['VoltageDifference'].values
        
#         # temperature
#         cartTemp = readsTb.loc[readsTb['RunId'] == runId]['CartTemp'].values
#         adcTemp = readsTb.loc[readsTb['RunId'] == runId]['AdcTemp'].values
        
#         # PD reads
#         detectTime = readsTb.loc[readsTb['RunId'] == runId]['TimeOffsetMs'].values
#         chList = ['PD1', 'PD2', 'PD3', 'PD4', 'PD5']
#         pdReads = []
#         for ch in chList:
#             signal = readsTb.loc[readsTb['RunId'] == runId][ch].values
#             pdReads.append(signal)


#         testInfo = {'SampleId': sampleId, 'Barcode': barcode, 'CreatedDate': createdDate, 'OverallResult': \
#             overallResultStr, 'Assay.Name': assayName, 'Assay.Version': assayVersion, 'Comments': comments, 'RunId': runId}
#         lysisReads = [lysisTime, lysisTemp]
#         detectReads ={'Time': detectTime, 'CartTemp': cartTemp, 'AdcTemp': adcTemp, 'Signals': np.array(pdReads), 'Well': Wells, 'Target': ChLabel, 'ChResult': ChResult, 'ChVolDiff': ChVolDiff}
        
#         return testInfo, lysisReads, detectReads

class plotUtil:
	def __init__(self, dbFilePath):
		self.dfList = self.sql2Dataframes(dbFilePath)
		self.run = self.extractRun()
	
	def extractRun(self):
		runsTb = self.dfList['Runs']
		sampleIdLt = runsTb['SampleId'].values.flatten()
		self.run = BIT_Run(self.dfList, sampleIdLt[0])
	
	def smooth(self, x,window_len=10,window='hanning'):
		"""smooth the data using a window with requested size.

		This method is based on the convolution of a scaled window with the signal.
		The signal is prepared by introducing reflected copies of the signal
		(with the window size) in both ends so that transient parts are minimized
		in the begining and end part of the output signal.

		input:
			x: the input signal
			window_len: the dimension of the smoothing window; should be an odd integer
			window: the type of window from 'flat', 'hanning', 'hamming', 'bartlett', 'blackman'
				flat window will produce a moving average smoothing.

		output:
			the smoothed signal

		example:

		t=linspace(-2,2,0.1)
		x=sin(t)+randn(len(t))*0.1
		y=smooth(x)

		see also:

		numpy.hanning, numpy.hamming, numpy.bartlett, numpy.blackman, numpy.convolve
		scipy.signal.lfilter

		TODO: the window parameter could be the window itself if an array instead of a string
		NOTE: length(output) != length(input), to correct this: return y[(window_len/2-1):-(window_len/2)] instead of just y.
		"""

		if x.ndim != 1:
			raise ValueError("smooth only accepts 1 dimension arrays.")

		if x.size < window_len:
			raise ValueError("Input vector needs to be bigger than window size.")


		if window_len<3:
			return x


		if not window in ['flat', 'hanning', 'hamming', 'bartlett', 'blackman']:
			raise ValueError("Window is on of 'flat', 'hanning', 'hamming', 'bartlett', 'blackman'")


		s = np.r_[x[window_len-1:0:-1],x,x[-2:-window_len-1:-1]]
		#print(len(s))
		if window == 'flat': #moving average
			w = np.ones(window_len,'d')
		else:
			w = eval('np.'+window+'(window_len)')

		y = np.convolve(w/w.sum(),s,mode='valid')
		return np.round(y, decimals = 3)
	
	def consecutiveSum(self, arr, window_len):
		if arr.ndim != 1:
			raise ValueError("smooth only accepts 1 dimension arrays.")

		arrSize = arr.size

		if arrSize < window_len:
			length = arrSize
		length = window_len
		maxSum = np.float64(1.0)
		for i in range(length):
			maxSum += arr[i]
		windowSum = maxSum
		for i in range(length,arrSize):
			windowSum += arr[i] - arr[i - length]
			maxSum = np.maximum(maxSum, windowSum)
		return maxSum
	
	def standardize(self, arr):
		if len(arr) < 10:
			return arr, 1
		diffArr = np.diff(arr)
		tailR, baseL= 0, 0
		baseLen = 0
		for i in range(0, len(diffArr)):
			if diffArr[i] < -4:
				continue
			if tailR == 0:
				tailR = i
			if  baseL == 0 and diffArr[i] > 0:
				baseL = i
			if baseL != 0 and np.abs(diffArr[i]) < 0.3:
				baseLen += 1
				if baseLen > 30:
					break
		sensorStd = round(np.std(arr[:tailR]) , 2)
		baseline = round(np.mean(arr[baseL:baseL + baseLen]), 2)
			
		if sensorStd < 1:
			sensorStd = 1
		# need to define per device value multiplier
		return (arr - baseline) / sensorStd, sensorStd
	
	def sql2Dataframes(self, dbFilePath):

		table_name = ['Runs', 'TargetResults', 'Readings', 'LysisReadings','AssayDefinitions']
		dfDict = {}

		engine = sqlalchemy.create_engine("sqlite:///%s" % dbFilePath, execution_options={"sqlite_raw_colnames": True})
		for table in table_name:
			df = pd.read_sql_table(table, engine)
			dfDict[table] = df
		return dfDict
	
	def csvBuild(self, run, deviceDate):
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

	def plotter(self, time, signalList, testInfo):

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

class lampStep:
	def __init__(self, stepL, stepR, stepDiff, LAMPStepFL):
		self.stepL = stepL
		self.stepR = stepR
		self.stepDiff = stepDiff
		self.LAMPStepFL = LAMPStepFL

class stepCalculator:
	def __init__(self, stepData, detectConfig = [0.3, 15, 0.84]):
		self.stepData = stepData
		self.detectConfig = detectConfig
		self.stepList, self.stepDiff, self.cp, self.stepWidth, self.avgRate, self.maxDiff = self.labelSteps(self.stepData, self.detectConfig)

	def getResults(self):
		return self.stepList, self.stepDiff, self.cp, self.stepWidth, self.avgRate, self.maxDiff
	
	def labelSteps(self, datas, detectConfig = [0.3, 15, 0.84]):
		if len(datas) >= 10:
			datas = smooth(datas)
			datas = datas[4:-5]
		dataDiffs = np.diff(datas)

		rate_threshold, width_LB, avgRate_LB = detectConfig

		listOfSteps = []
		inStep = False
		stepL = 0
		stepR = 0
		closeDiff = len(dataDiffs) - 1
		for i, diff in enumerate(dataDiffs):
			if not inStep and diff >= rate_threshold:
				stepL = i
				inStep = True
				continue
			if inStep and (diff < rate_threshold or i == closeDiff):
				stepR = i
				inStep = False
				LAMPStepFL = False
				stepDiff = 0
				if (stepR - stepL) >= width_LB:
					index = stepL
					while index <= stepR:
						stepDiff = stepDiff + dataDiffs[index]
						index += 1
					#print(stepDiff, stepR, stepL)
					avgRate = stepDiff / (stepR - stepL + 1)
					#print(avgRate)
					LAMPStepFL = avgRate >= avgRate_LB
				step = lampStep(stepL, stepR, stepDiff, LAMPStepFL)
				stepL = i + 1
				listOfSteps.append(step)
				continue
		#print(listOfSteps)
		stepDiff = 0
		cp = 0
		maxDiff = 0
		maxIndex = 0
		stepWidth = 0

		for step in listOfSteps:
			if step.LAMPStepFL:
				index = step.stepL - 1
				stepWidth += step.stepR - step.stepL + 1
				baseLine = datas[index]

				# Accumulate signal increase of all Ture step as Step Diff
				while index < step.stepR + 1:
					stepDiff = stepDiff + dataDiffs[index]
					# Capture time for highest diff as Cp
					if dataDiffs[index] >= maxDiff:
						maxDiff = dataDiffs[index]
						maxIndex = index
					index += 1
				if len(datas) > 10: cp = (maxIndex - (datas[maxIndex + 1] - baseLine) / dataDiffs[maxIndex]) * 10 / 60 - 5
		avgRate = 0
		if stepWidth != 0: avgRate = stepDiff/stepWidth

		return listOfSteps, round(stepDiff, 1), round(cp, 1), round(stepWidth, 1), round(avgRate, 2), round(maxDiff, 1)