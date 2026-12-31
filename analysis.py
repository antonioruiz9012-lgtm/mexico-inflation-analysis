"""Offline INPC analysis. All classifiers use contemporaneous observations."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'original' / 'datos.csv'
DIGEST = '3e6fb8f2d9c8ac0b2bf15df66ccf551365791472554d025516de3e1cc91e122b'
MONTHS = 'Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split()
IDS = [865541,865542,*range(865548,865562)]
FEATURES = [865542,865548,865551,865555,865556,865560]


def load():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Snapshot changed. Check source metadata before rerunning.')
    with SOURCE.open(encoding='latin1',newline='') as f:
        rows = list(csv.reader(f))
    if [int(x) for x in rows[11][1:17]] != IDS:
        raise ValueError('Unexpected series order')
    index = pd.date_range('2018-01-01','2025-12-01',freq='MS',name='month')
    if [r[0] for r in rows[12:108]] != [f'{MONTHS[d.month-1]} {d.year}' for d in index]:
        raise ValueError('Missing, duplicate or out-of-order month')
    levels = pd.DataFrame([r[1:17] for r in rows[12:108]],index=index,columns=IDS).astype(float)
    if not (levels>0).all().all():
        raise ValueError('Invalid index levels')
    return levels


def evaluate(changes, historical=False):
    # No January 2018 monthly target exists in this snapshot.
    x = changes[FEATURES].copy()
    x['month_number'] = x.index.month
    x.columns = x.columns.map(str)
    target = changes[865541]
    if historical:
        # Audit only. Reproduce the original threshold and split exactly.
        threshold = target.median()
        train,test = train_test_split(x.index,random_state=42,test_size=.25,
                                      stratify=target>threshold)
    else:
        train = x.index[x.index.year<2024]
        test = x.index[x.index.year>=2024]
        threshold = target.loc[train].median()
    y = (target>threshold).astype(int)
    model = make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000))
    model.fit(x.loc[train],y.loc[train])
    output = pd.DataFrame({'actual':y.loc[test],
                           'logistic':model.predict(x.loc[test]),
                           'majority':int(y.loc[train].mode().iloc[0])})
    result = {'threshold_pct':float(threshold),'train':len(train),'test':len(test)}
    for col in ['logistic','majority']:
        result[col] = {'correct':int((output.actual==output[col]).sum()),
                       'matrix':confusion_matrix(output.actual,output[col],labels=[0,1]).tolist()}
    return result,output.sort_index()


def plot(annual,path):
    fig,ax = plt.subplots(figsize=(10,5.2))
    fig.subplots_adjust(left=.09,right=.96,top=.76,bottom=.22)
    fig.text(.09,.88,'Mexico’s annual inflation peaked at 8.70% in this sample',
             fontsize=18,weight='bold',color='#14334b')
    fig.text(.09,.81,'Year-over-year change in the national consumer price index (%)',fontsize=11)
    ax.plot(annual.index,annual,color='#00746c',lw=2.6)
    for date in [annual.idxmax(),annual.index[-1]]:
        val=annual.loc[date]
        ax.scatter(date,val,color='#a54921',s=45,zorder=3)
        ax.annotate(f'{date:%b %Y}   {val:.2f}%',(date,val),xytext=(-105,12 if date==annual.idxmax() else -26),
                    textcoords='offset points',weight='bold',color='#903710')
    ax.set_xticks(annual.index[::12],annual.index[::12].strftime("%Y"))
    ax.set_ylim(0,10)
    ax.set_yticks(range(0,11,2))
    ax.grid(axis='y',color='#dae4e7')
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=8)
    fig.text(.09,.066,'Fuente: INEGI, Índice Nacional de Precios al Consumidor y sus Componentes. Series 865541.',
             fontsize=9,color='#45576a')
    fig.text(.09,.025,'Independent calculations from the March 2026 extract. Annual changes require 12 prior months.',
             fontsize=9,color='#45576a')
    fig.savefig(path,dpi=155)
    plt.close(fig)


def run(folder):
    levels = load()
    mom = levels.pct_change(fill_method=None)*100
    annual = levels[865541].pct_change(12,fill_method=None)*100
    folder.mkdir(exist_ok=True,parents=True)
    result = {'months':len(levels),'monthly_changes':int(mom[865541].count()),
              'annual_changes':int(annual.count())}
    for label,series in [('monthly',mom[865541]),('annual',annual)]:
        for kind,date in [('peak',series.idxmax()),('low',series.idxmin()),('last',series.index[-1])]:
            result[label+'_'+kind] = [date.strftime('%Y-%m'),float(series.loc[date])]
    pd.DataFrame({'inpc':levels[865541],'mom_pct':mom[865541],'yoy_pct':annual}).to_csv(
        folder/'inflation.csv',float_format='%.9f',lineterminator='\n')
    for label in ['chronological','historical']:
        result[label],table = evaluate(mom.iloc[1:],historical=label=='historical')
        table.to_csv(folder/(label+'.csv'),lineterminator='\n')
    plot(annual.dropna(),folder/'inflation.png')
    summary = json.dumps(result,indent=2)
    (folder/'summary.json').write_text(summary+'\n',encoding='utf8',newline='\n')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'results')
    print(json.dumps(run(parser.parse_args().out)))
