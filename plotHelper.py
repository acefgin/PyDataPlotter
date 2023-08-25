import matplotlib.pyplot as plt
import numpy as np
import os, csv, glob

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

def labelSteps(datas):
	if len(datas) >= 10:
		datas = smooth(datas)
		datas = datas[4:-5]
	dataDiffs = np.diff(datas)

	rate_threshold = 0.4
	width_LB = 15
	avgRate_LB = 0.61

	listOfSteps = []
	inStep = False
	stepL = 0
	stepR = 0
	for cnt, diff in enumerate(dataDiffs):
		if not inStep and diff >= rate_threshold:
			stepL = cnt
			inStep = True
			continue
		if inStep and (diff < rate_threshold or (cnt == len(dataDiffs) - 1)):
			stepR = cnt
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
			step = [stepL, stepR, LAMPStepFL]
			stepL = cnt + 1
			listOfSteps.append(step)
			continue
	#print(listOfSteps)
	stepDiff = 0
	cp = 0
	maxDiff = 0
	maxIndex = 0
	stepWidth = 0

	for step in listOfSteps:
		if step[-1]:
			index = step[0] - 1
			stepWidth += step[1] - step[0] + 1

			# Accumulate signal increase of all Ture step as Step Diff
			while index < step[1] + 1:
				stepDiff = stepDiff + dataDiffs[index]
				# Capture time for highest diff as Cp
				if dataDiffs[index] >= maxDiff:
					maxDiff = dataDiffs[index]
					maxIndex = index
				index += 1
			if len(datas) > 10: cp = (maxIndex - datas[maxIndex + 1] / dataDiffs[maxIndex]) * 10 / 60 - 5
	avgRate = 0
	if stepWidth != 0: avgRate = stepDiff/stepWidth

	return listOfSteps, round(stepDiff, 1), round(cp, 1), round(stepWidth, 1), round(avgRate, 2), round(maxDiff, 1)