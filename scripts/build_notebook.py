"""Creates notebooks/01_eda_and_model.ipynb (then run it with nbconvert). Run from the repo root."""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
md = lambda t: nb.cells.append(nbf.v4.new_markdown_cell(t))
code = lambda t: nb.cells.append(nbf.v4.new_code_cell(t))


def chart(title, body, finding):
    md(f"### {title}")
    code(body + "\nsave()")
    code(finding)


md("# CampusCycle: exploratory data analysis and model\nData: Kaggle *Bike Sharing Demand*, `train.csv`.")
code("""import sys, itertools
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
ROOT = Path.cwd() if (Path.cwd()/'backend').exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT/'backend'))
from app.data import load, SEASONS, WEATHER
from app.model import DemandModel
sns.set_theme(style='whitegrid', palette=['#2a78d6', '#eb6834'])
plt.rcParams.update({'figure.figsize': (9, 4.2), 'axes.titlelocation': 'left'})
FIG = ROOT/'reports'/'figures'; FIG.mkdir(parents=True, exist_ok=True)
_n = itertools.count(1)
def save():
    plt.tight_layout(); plt.savefig(FIG/f'fig{next(_n):02d}.png', dpi=130); plt.show()
df, cleaning_log = load()""")
md("## 1. Data inspection and cleaning")
code("df.head()")
code("df.dtypes")
code("print('\\n'.join('- ' + line for line in cleaning_log))")
code("df[['temp','atemp','humidity','windspeed','casual','registered','count']].describe().round(2)")
code("""# Outliers by the 1.5*IQR rule. They are inspected, not removed: busy hours are real demand.
for c in ['temp','humidity','windspeed','count']:
    q1, q3 = df[c].quantile([.25, .75]); i = q3 - q1
    print(f"{c:10s} {((df[c] < q1-1.5*i) | (df[c] > q3+1.5*i)).sum():4d} outlier rows")""")

md("""## Outlier analysis
A busy 17:00 is normal and a busy 03:00 is not, so each hour is also compared with the same hour and day type.""")
chart("Outliers in rentals by hour", """fig, ax = plt.subplots(2, 1, figsize=(11, 7), sharex=True, sharey=True)
for a, flag, name in zip(ax, [1, 0], ['Working days', 'Non-working days']):
    sns.boxplot(data=df[df.workingday == flag], x='hour', y='count', ax=a, color='#2a78d6', fliersize=2); a.set_title(name)""",
      """grp = df.groupby(['hour', 'workingday'])['count']
q1, q3 = grp.transform('quantile', .25), grp.transform('quantile', .75)
high, low = df['count'] > q3 + 1.5*(q3-q1), df['count'] < q1 - 1.5*(q3-q1)
q = df['count'].quantile([.25, .75]); overall = df['count'] > q.iloc[1] + 1.5*(q.iloc[1]-q.iloc[0])
print(f"Against all hours: {overall.sum()} high outliers. Against the same hour and day type: {high.sum()} high, {low.sum()} low.")
top = df[high | low].groupby('date').size().sort_values(ascending=False).head(8)
info = df.groupby('date').agg(holiday=('holiday','max'), workingday=('workingday','max'), worst_weather=('weather','max'), rentals=('count','sum'))
print(info.loc[top.index].assign(outlier_hours=top.values).to_string())""")
chart("Where the unusual hours fall", """kind = pd.Series(np.select([high, low], ['Unusually high', 'Unusually low'], 'Typical'), index=df.index)
share = (pd.crosstab(df.weather, kind, normalize='index').loc[[1,2,3]] * 100).reindex(columns=['Unusually high','Unusually low'], fill_value=0)
share.rename(index=WEATHER).plot.barh(ax=plt.gca()); plt.gca().invert_yaxis(); plt.xlabel('% of hours in that weather'); plt.ylabel(''); plt.title('Unusual hours by weather')""",
      """print(share.round(1).to_string())
print(f"Share of unusual hours in 2012: {(df[high|low].year == 2012).mean():.0%}")""")
code("""# Would removing them help the model? Judged on validation months only; test months are untouched.
from app.model import prepare, VARIANTS, scores, VALID_START, TEST_START
x = prepare(df); tr = x.datetime < VALID_START; va = (x.datetime >= VALID_START) & (x.datetime < TEST_START)
tg = x[tr].groupby(['hour','workingday'])['count']
a, b = tg.transform('quantile', .25), tg.transform('quantile', .75)
keep = x[tr]['count'].between(a - 1.5*(b-a), b + 1.5*(b-a))
for key in ['linear', 'linear_sqrt']:
    for name, rows in [('all rows', x[tr]), ('outliers removed', x[tr][keep])]:
        m = VARIANTS[key][1]().fit(rows, rows['count'])
        s = scores(x[va]['count'], m.predict(x[va]))
        print(f"{VARIANTS[key][0]:42s} {name:17s} RMSE {s['rmse']:.1f}  MAE {s['mae']:.1f}")""")

md("## 2. Distributions")
chart("Hourly rentals", """sns.histplot(df['count'], bins=50); plt.title('Distribution of hourly rentals')""",
      """print(f"Mean {df['count'].mean():.1f}, median {df['count'].median():.0f}: strongly right-skewed, so a few busy hours pull the mean up.")""")
chart("Weather variables", """fig, ax = plt.subplots(1, 3, figsize=(11, 3.4))
for a, c, t in zip(ax, ['temp','humidity','windspeed'], ['Temperature (°C)','Humidity (%)','Wind speed']):
    sns.boxplot(y=df[c], ax=a); a.set_title(t); a.set_ylabel('')""",
      """print(f"Temperature {df.temp.min()} to {df.temp.max()} °C. Wind speed has a long upper tail and {(df.windspeed==0).mean():.0%} zeros.")""")

md("## 3. Time patterns")
chart("Hour of day", """g = df.groupby(['hour','workingday'])['count'].mean().unstack()
plt.plot(g.index, g[1], marker='o', label='Working day'); plt.plot(g.index, g[0], marker='s', label='Non-working day')
plt.xticks(range(24)); plt.xlabel('Hour'); plt.ylabel('Average rentals'); plt.legend(); plt.title('Average rentals by hour')""",
      """print(f"Working days peak at {g[1].idxmax()}:00 ({g[1].max():.0f}); non-working days peak at {g[0].idxmax()}:00 ({g[0].max():.0f}). Commuting versus leisure.")""")
chart("Weekday by hour", """h = df.pivot_table(index='weekday', columns='hour', values='count', aggfunc='mean')
h.index = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
sns.heatmap(h, cmap='Blues', cbar_kws={'label':'Average rentals'}); plt.title('Demand by day and hour')""",
      """day = df.groupby(np.where(df.holiday==1,'Holiday',np.where(df.workingday==1,'Working day','Weekend')))['count'].mean().round(1); print(day.to_string())""")
chart("Monthly trend", """m = df.groupby(['year','month'])['count'].mean().unstack(0)
plt.plot(m.index, m[2011], marker='o', label='2011'); plt.plot(m.index, m[2012], marker='s', label='2012')
plt.xticks(range(1,13)); plt.xlabel('Month'); plt.ylabel('Average rentals per hour'); plt.legend(); plt.title('Monthly demand, by year')""",
      """y = df.groupby('year')['count'].mean(); print(f"Average hourly demand grew {y[2012]/y[2011]-1:.0%} from 2011 to 2012.")""")
chart("Season", """sns.boxplot(x=df.season.map(SEASONS), y=df['count'], order=list(SEASONS.values()), color='#2a78d6'); plt.xlabel('Months'); plt.title('Hourly rentals by quarter (Kaggle season code)')""",
      """print(df.groupby(df.season.map(SEASONS))['count'].mean().round(1).to_string())""")

md("## 4. Weather, holidays and user type")
chart("Temperature", """t = df.groupby(df.temp.round())['count'].mean(); plt.plot(t.index, t.values, marker='o')
plt.xlabel('Temperature (°C, rounded)'); plt.ylabel('Average rentals'); plt.title('Rentals against temperature')""",
      """print(f"Correlation with count: temp {df.temp.corr(df['count']):.2f}, humidity {df.humidity.corr(df['count']):.2f}, windspeed {df.windspeed.corr(df['count']):.2f}. The curve is not a straight line at the hot end.")""")
chart("Humidity and wind", """fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
for a, c in zip(ax, ['humidity','windspeed']):
    a.scatter(df[c], df['count'], s=4, alpha=.2); a.set_xlabel(c); a.set_ylabel('count')""",
      """print('Both relationships are very noisy; neither variable explains demand on its own.')""")
chart("Weather category", """w = df.groupby('weather')['count'].mean()
plt.barh([WEATHER[i] for i in w.index], w.values); plt.gca().invert_yaxis(); plt.xlabel('Average rentals'); plt.title('Rentals by weather category')""",
      """print(df.groupby('weather')['count'].agg(['count','mean']).round(1).to_string()); print('Category 4 has a single hour, so its average means nothing.')""")
chart("Casual and registered riders", """g = df.groupby('hour')[['casual','registered']].mean()
plt.plot(g.index, g.registered, label='Registered'); plt.plot(g.index, g.casual, label='Casual'); plt.legend(); plt.xticks(range(24)); plt.title('Average riders by hour and type')""",
      """print(f"Registered riders make up {df.registered.sum()/df['count'].sum():.0%} of rentals. (casual+registered=count, so neither is a model input.)")""")
md("## 5. Correlation")
chart("Correlation heatmap", """plt.figure(figsize=(8,6))
sns.heatmap(df[['hour','temp','atemp','humidity','windspeed','weather','holiday','workingday','count']].corr(), annot=True, fmt='.2f', cmap='vlag', center=0); plt.title('Correlation matrix')""",
      """print(f"temp and atemp correlate at {df.temp.corr(df.atemp):.2f}, so only temp is used. Hour has a non-linear effect that one correlation number understates.")""")
chart("Pair plot", """sns.pairplot(df[['temp','humidity','windspeed','count']].sample(1500, random_state=1), corner=True, plot_kws={'s':8,'alpha':.3})""",
      """print('Random sample of 1,500 rows.')""")

md("## 6. Model: baseline and Linear Regression (chronological split)")
code("""model = DemandModel(df)
print(model.split); print('Selected on validation:', model.selected)
table = pd.DataFrame({(v['label'], s): v[s] for v in model.metrics.values() for s in ('validation','test')}).T.round(3)
table""")
chart("Actual and predicted, daily totals", """p = model.test_predictions
d = p.groupby(p.datetime.dt.normalize())[['actual','predicted']].sum().reset_index(drop=True)
plt.plot(d.actual, label='Actual'); plt.plot(d.predicted, label='Predicted'); plt.xlabel('Test day number (Jul-Dec 2012, days 1-19)'); plt.ylabel('Rentals per day'); plt.legend(); plt.title('Test period')""",
      """err = p.predicted - p.actual; print(f"Mean error {err.mean():.1f} rentals per hour (negative means under-prediction).")""")
chart("Actual against predicted", """plt.scatter(p.actual, p.predicted, s=5, alpha=.25); plt.plot([0,1000],[0,1000], color='#444', lw=1); plt.xlabel('Actual'); plt.ylabel('Predicted')""",
      """print('Points below the line at high values show the model underfits peaks.')""")
chart("Error by hour", """e = (p.predicted-p.actual).groupby(p.hour).mean(); plt.bar(e.index, e.values); plt.xticks(range(24)); plt.xlabel('Hour'); plt.ylabel('Mean error'); plt.title('Bias by hour')""",
      """print(f"Largest under-prediction at {e.idxmin()}:00 ({e.min():.0f}).")""")
md("""## 7. Where the linear model underfits
- Demand depends on **combinations** (hour and day type, temperature and hour). A linear model only captures those we add by hand.
- Effects are closer to **multiplicative**: rain removes a share of demand, not a fixed number of bikes.
- Peaks are under-predicted, while quiet night hours tend to be over-predicted.
- A square-root target narrows the gap but night hours are still over-predicted and sharp peaks remain hard.
- Growth between years is represented by a single straight trend term.""")

Path("notebooks").mkdir(exist_ok=True)
nbf.write(nb, "notebooks/01_eda_and_model.ipynb")
