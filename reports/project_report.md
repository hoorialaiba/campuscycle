# CampusCycle: project report

## 1. Problem
Operators need to know when bicycles will be wanted. This project studies how time, calendar and weather relate to hourly rentals and estimates demand for a given hour.

## 2. Data
Kaggle Bike Sharing Demand, `train.csv`: 10,886 hourly rows, 12 columns, 1 January 2011 to 19 December 2012. `test.csv` (6,493 rows) has no rental counts and is therefore not used to measure accuracy.

| Check | Finding | Decision |
|---|---|---|
| Missing values, duplicate timestamps | none | nothing to do |
| casual + registered = count | always true | exclude both from the model (leakage) |
| Humidity 0% | 22 rows on 10 March 2011 | sensor fault; interpolate |
| Wind speed 0 | 1,313 rows | keep; cause unknown |
| Weather code 4 | 1 row | merge with 3 for modelling |
| Missing hours within days 1-19 | 58 | leave missing |
| Outliers (1.5 x IQR) | wind speed 227, count 300 | keep; plausible values |
| `temp` and `atemp` | correlation 0.98 | use `temp` only |
| `season` code | 1 = January to March, although Kaggle calls it spring | label by months |

### Outlier analysis
Compared with all hours, 300 rental counts are high outliers. Compared with the same hour and day type, only 92 are, and none are unusually low. So many "outliers" are ordinary rush hours. Of the 92, 80% are in 2012, which fits the growth in demand, and none happened in rain or snow. Several fall on particular dates, some of them holidays; the data does not say what caused them.

They are kept. As a check, removing them from the training data made validation RMSE worse (selected model 84.5 to 96.2; plain linear 122.3 to 124.4).

## 3. Findings
- Working days have two peaks, around 08:00 and 17:00 (average 529 at 17:00). Non-working days have one broad peak around 13:00 (388). This pattern suggests commuting on the one hand and leisure on the other.
- Overall holiday, weekend and working-day averages are close (186, 189, 193). The difference lies in **when** people ride.
- Average hourly demand grew 65% from 2011 to 2012.
- January to March is the quietest quarter (116 per hour) and July to September the busiest (234).
- Demand rises with temperature up to the low-to-mid 30s °C and then falls. Correlations with count: temperature 0.39, humidity -0.33, wind 0.10.
- Light rain or snow averages 119 rentals against 205 in clear weather. These are associations, not proof of cause.

Charts are in `reports/figures/` and the notebook.

## 4. Model
**Features:** hour, month, weather group (one-hot), temperature and its square, humidity, wind speed, holiday, working day, and a time trend. Variants add hour x working-day terms and transform the target.

**Protocol:** variants were compared by training on 2011 and validating on January to June 2012. Test scores come from training on data before July 2012 and predicting July to December 2012. No shuffling.

**Results:** the required Linear Regression reaches MAE 103.6, RMSE 133.2, R² 0.621. The selected variant (interaction terms, square-root target) reaches MAE 57.5, RMSE 81.5, R² 0.858. The plain model has a higher MAE than the naive baseline (103.6 against 102.2) although its RMSE is lower.

**Disclosure:** the square-root variant was added after the first test results had been seen. It was chosen on validation scores, but its test score may be slightly optimistic.

**Log target:** it scores well on test but very badly on validation (RMSE 334). A likely reason is that with only 2011 for training, month and the time trend cannot be separated, and the exponential back-transform magnifies the error. It was not selected.

## 5. Where the linear model underfits
- Evening peaks are under-predicted (mean error about -89 at 17:00) and quiet night hours over-predicted (about +29 at 03:00, when actual demand averages 15).
- A linear model captures only the interactions that are written into it; temperature x hour, for example, is missing.
- One straight trend term cannot describe changing growth.
- Predictions for days 20 to month end cannot be checked.

## 6. RAG assistant
Documents are split into 800-character chunks with 120 overlap, embedded, and stored in FAISS. A LangGraph workflow classifies the question, adds live dataset statistics when it asks for numbers, retrieves passages, checks that they pass a similarity threshold, and then answers with citations or declines.

**Limits:** the thresholds were set by trying a few questions, not by a formal evaluation. Question classification uses keywords. A language model can still misread its evidence, so sources are shown for checking.

## 7. Future work
Tree-based model for comparison, a labelled question set to evaluate retrieval, station-level data for rebalancing, and weather forecasts as inputs.
