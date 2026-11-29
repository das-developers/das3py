# das3 module example 4
#   Reading Voyager PWS 16-channel data and plotting peaks and averages
#   based on command line time ranges
import sys
from os.path import basename as bname
import das3
import das3.mpl

import matplotlib
matplotlib.use('Agg')  # Draw to files only.  Comment out to show plots in a window.
import matplotlib.pyplot as pyplot
import matplotlib.dates  as dates
import matplotlib.ticker as ticker

# Default to Jupiter encounter period with 5-minute time bins...
if len(sys.argv) == 1: 
   subset = ('1979-03-14', '1979-03-16', 300)

# ...or display an error message
elif len(sys.argv) == 2:
   sys.stderr.write("Usage: %s BEGIN_TIME END_TIME"%bname(sys.argv[0]))
   sys.exit(13)

# ...or request 100 time bins in an arbitrary range
else:
   resolution = das3.DasTime(sys.argv[2]) - das3.DasTime(sys.argv[1])
   resolution /= 100.0
   subset = (sys.argv[1], sys.argv[2], resolution)

sId = 'site:/uiowa/voyager/1/pws/specanalyzer-4s-efield'
src = das3.get_source(sId)

(hdr,lDs) = src.get({'time':subset})
ds = lDs[0]
print(ds)

time = ds['time']
freq = ds['frequency']
amp  = ds['amplitude']

aTime = time['center'].array
aAvg  = amp['mean'].array
aPeak = amp['max'].array
aAbove = aPeak - aAvg

# Every channel has the same Y range, so one scale serves them all.  Twice
# the default height gives each of the 16 channels room to show something.
fig, ax = pyplot.subplots(ds.shape[1], 1, sharex=True, sharey=True, figsize=(6.4, 9.6))
fig.subplots_adjust(hspace=0, top=0.95, right=0.85)  # Rm space between axis
fig.autofmt_xdate(bottom=0.1)  # Fix date formating

(iTop, iBot) = (0, ds.shape[1] - 1)

# plot all the channels as a Y-stack
for j in range(ds.shape[1]):
   
   iPlot = (ds.shape[1] - 1) - j
   
   ax[iPlot].set_ylim(aAvg.min(), aPeak.max())
   
   clrs = ['black','gray']
   ax[iPlot].stackplot(aTime[:,j], aAvg[:,j], aAbove[:,j], colors=clrs)
                    
   ax[iPlot].set_yscale('log')
   ax[iPlot].yaxis.tick_right()
   ax[iPlot].yaxis.set_label_coords(-0.05, 0.3)
   
   # The panels are too short for each to have its own Y-axis values without
   # them running into the next panel's, label the shared scale on every
   # other one, starting from the bottom
   if (iBot - iPlot) % 2 != 0:
      ax[iPlot].tick_params(axis='y', which='both', labelright=False)

   qChan = freq['center'][0,j]
   
   if qChan.value < 1000.0: sLabel = "%s %s"%(qChan.value, qChan.unit)
   else: sLabel = "%s k%s"%(qChan.value / 1000.0, qChan.unit)
         
   ax[iPlot].set_ylabel(sLabel, rotation=0)


# overall plot labels, the amplitude units go beside the middle row, 1.0 kHz
iMid = ds.shape[1]//2 - 1
ax[iTop].set_title("Voyager 1 PWS - Jupiter Encounter")

ax[iBot].fmt_xdata = dates.DateFormatter("%Y-%m-%dT%H:%M")  # mouse over dates
ax[iBot].xaxis.set_minor_locator(dates.HourLocator(interval=1)) # add minor ticks
ax[iBot].set_xlabel(das3.mpl.range_label(time) )
ax[iMid].annotate(das3.mpl.label(amp.props['label']), xy=(1.0, 0.5),
   xycoords='axes fraction', xytext=(36, 0), textcoords='offset points',
   rotation=90, ha='left', va='center')

pyplot.savefig('ex04_voyager_pws_query_by_time.png')  # Or pyplot.show(), with the backend line above commented out
