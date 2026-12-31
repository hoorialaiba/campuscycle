# CampusCycle dataset documentation (written for this project)

## Source and target
The data is the Kaggle competition "Bike Sharing Demand": hourly bicycle rentals from the Capital Bikeshare system in Washington, D.C., with weather and calendar fields for 2011 and 2012. The target is count, the total rentals in one hour. count equals casual plus registered, so those two columns cannot be used to predict it.

## Train and test files
train.csv holds days 1 to 19 of every month with rental counts. test.csv holds day 20 to the end of each month and has no counts, so accuracy cannot be measured on it.

## Fields
datetime is the hour. season is coded 1 to 4; the Kaggle page names them spring, summer, fall and winter, but code 1 covers January to March in the file. holiday marks public holidays. workingday is 1 when the day is neither a weekend nor a holiday. weather is 1 clear or partly cloudy, 2 mist or cloudy, 3 light rain or snow, 4 heavy rain or ice. temp and atemp are actual and feels-like temperature in Celsius. humidity is relative humidity in percent. windspeed is the wind speed.

## Known data quality issues
Humidity is recorded as 0 for 22 hours on a single day, which is treated as a sensor fault. Many hours report a wind speed of exactly 0, which may mean calm air or a reading below the sensor threshold. Weather category 4 is almost never observed. Some hours are missing from the file.
