#Import Modules
import time
import sensors
import grovelcd
import filters
from collections import deque

#Set up sensors
sensor_pins={ "accel":0, "gyro":0, "dht":7, "button":4}
sensors.set_pins(sensor_pins)

#Test Time
LastOutsideTime =time.time()
TimeSinceOutside = 0.0

#Set up Gyro, Accel Mag and short term (ST) humid and temp Filters (sliding block use part of example from
#https://joemarshall.github.io/websensors/lessons/5.Filtering_and_processing_sensor_data/filtering_4.html )

GyroXBlock = filters.SlidingAverageFilter(5)
GyroYBlock = filters.SlidingAverageFilter(5)
GyroZBlock = filters.SlidingAverageFilter(5)

AccelMagBlock = filters.SlidingAverageFilter(3)

STHumidBlock = filters.SlidingAverageFilter(5)
STTempBlock = filters.SlidingAverageFilter(5)

#Set up deque systems for storing old ST data to make a LT comparison (of about 5 minutes behind)
LTHumid = deque(maxlen = 3000)
LTTemp = deque(maxlen = 3000)

#Set up variables
CountdownOver = False
LCDVarR = 1
LCDVarG = 1
LCDVarB = 1
LCDDisplayData = 1
OldButton = 0
GroundTruthData = 1

#Prepare csv headings
print("timeFloat,AccelX,AccelY,AccelZ,AccelMag,GyroX,GyroY,GyroZ,GyroMag,Temp,Humid,GyroXMean,GyroYMean,GyroZMean,LCDDisplayData,walking,roomChanged,GroundTruth")

#System Loop
while True:
    
    #Get the accelerometer data (XYZ + Magnitude)
    AccelX,AccelY,AccelZ=sensors.accel.get_xyz()
    AccelMag=sensors.accel.get_magnitude()
    
    #Get rotation Gyro data (XYZ + Magnitude)
    GyroX,GyroY,GyroZ=sensors.gyro.get_xyz()
    GyroMag=sensors.gyro.get_magnitude()

    #Get temp and humid data
    Temp,Humid=sensors.dht.get_level()

    #Get Button data
    Button = sensors.button.get_level()
    
    #Check if button has been pressed and released
    if Button != OldButton and Button==1:
        LCDDisplayData +=1
        GroundTruthData +=1
    OldButton = Button

    #get current time
    timeFloat=time.time()

    #Walking code (sliding block use part of example from
    #https://joemarshall.github.io/websensors/lessons/5.Filtering_and_processing_sensor_data/filtering_4.html


    #Remove Negative Values and add to sliding block
    GyroXMean = GyroXBlock.on_value(abs(GyroX))
    GyroYMean = GyroYBlock.on_value(abs(GyroY))
    GyroZMean = GyroZBlock.on_value(abs(GyroZ))

    #Sliding block for AccelerometerMag
    AccelMagMean = AccelMagBlock.on_value(AccelMag)
    
    ##LTHumidMean = LTHumidBlock.on_value(Humid)
    STHumidMean = STHumidBlock.on_value(Humid)
    STTempMean = STTempBlock.on_value(Temp)
    
    #Add old ST mean data to the LT deque
    LTHumid.append(STHumidMean)
    LTTemp.append(STTempMean)

    #Is user walking?
    if (GyroXMean >=15) or (GyroYMean >=15)  or (GyroZMean >=15):
        if (AccelMagMean >=0.32):
            Walking = True
    else:
        Walking = False

    #Has user changed room uses adaption of combined thresholding https://joemarshall.github.io/websensors/lessons/6.Combining_Sensors/combining_3.html
    #Use abs to avoid negative numbers confusing the thershold
    if abs(STHumidMean-LTHumid[0]) >=2 and abs(STTempMean-LTTemp[0] >= 2):
        RoomChanged = True
    if abs(STHumidMean-LTHumid[0]) >=3 or abs(STTempMean-LTTemp[0] >= 3):
        RoomChanged = True
    else:
        RoomChanged = False
    
    #work out if outside by checking both bools for both sets of analysis are true
    if RoomChanged == True and Walking == True:
        Outside = True
    else:
        Outside = False
    
    #Change countdown timer  
    if Outside == True:
        LastOutsideTime = timeFloat
    else:
        TimeSinceOutside = timeFloat-LastOutsideTime

   #Convert to human readable time ready for display on LCD
    TimeSinceOutsideRead =  time.strftime('%M',time.gmtime(TimeSinceOutside))

    #Check if countdown timer has been exceeded, change the first line string to adjust time before countdown expires 
    if TimeSinceOutsideRead == '01':
        CountdownOver = True
    elif TimeSinceOutsideRead == '00':
        CountdownOver = False

    #Display on LCD if countdown over
    if CountdownOver == True:
        LCDVarR += 10
        LCDVarG += 20
        LCDVarB += 30
        
        #Check for overflow, reset if over 256
        if LCDVarR >= 256:
            LCDVarR = 1
            LCDVarG = 1
            LCDVarB = 1
    else:
        LCDVarR = 1
        LCDVarG = 1
        LCDVarB = 1
    
    #Set the LCD to the values secected above    
    grovelcd.setRGB(LCDVarR, LCDVarG, LCDVarB)

    #Code for setting up the different text on screen
    #If at end of displays reset back to first display
    if LCDDisplayData == 4:
       LCDDisplayData = 1
    
    #Display count up time
    if LCDDisplayData == 1:
       grovelcd.setText("%s Minutes Since Last Outside"%(TimeSinceOutsideRead))
    #Display if the system thinks the user is walking
    elif LCDDisplayData == 2:
       grovelcd.setText("Walking = %s"%(Walking))
    #Display wether the system thinks the user has changed room
    elif LCDDisplayData == 3:
       grovelcd.setText("Room Changed = %s"%(RoomChanged))
    
    #For Testing on LCD uncomment this line
    grovelcd.setText("Testing = %s"%(GroundTruthData))

    #print values ready for csv
    print("%f,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%s,%s,%s"%(timeFloat,AccelX,AccelY,AccelZ,AccelMag,GyroX,GyroY,GyroZ,GyroMag,Temp,Humid,GyroXMean,GyroYMean,GyroZMean,LCDDisplayData,Walking,RoomChanged,GroundTruthData))


    #wait for 0.1 seconds
    time.sleep(0.1)
