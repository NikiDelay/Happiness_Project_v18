import pandas as pd
import numpy as np
import os

# Пути к папкам
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))     
OUTPUT_DIR = os.path.join(os.path.dirname(CURRENT_DIR), 'trainmodel')  

def preprocessing():

    df_2015 = pd.read_csv(os.path.join(CURRENT_DIR, '2015.csv'))
    df_2016 = pd.read_csv(os.path.join(CURRENT_DIR, '2016.csv'))
    df_2017 = pd.read_csv(os.path.join(CURRENT_DIR, '2017.csv'))
    df_2018 = pd.read_csv(os.path.join(CURRENT_DIR, '2018.csv'))
    df_2019 = pd.read_csv(os.path.join(CURRENT_DIR, '2019.csv'))
    datasets = [(df_2015, 2015), (df_2016, 2016), (df_2017, 2017), (df_2018, 2018), (df_2019, 2019)]
    procdfs = []

    for df, year in datasets:
        df = df.copy()
        df['Year'] = year
        rename_map = {
            'Country': 'Country', 'Country or region': 'Country',
            'Happiness Score': 'Happiness_Score', 'Happiness.Score': 'Happiness_Score', 'Score': 'Happiness_Score',
            'Economy (GDP per Capita)': 'GDP_per_capita', 'Economy..GDP.per.Capita.': 'GDP_per_capita', 'GDP per capita': 'GDP_per_capita',
            'Family': 'Social_support', 'Social support': 'Social_support',
            'Health (Life Expectancy)': 'Healthy_life_expectancy', 'Health..Life.Expectancy.': 'Healthy_life_expectancy', 'Healthy life expectancy': 'Healthy_life_expectancy',
            'Freedom': 'Freedom', 'Freedom to make life choices': 'Freedom',
            'Trust (Government Corruption)': 'Corruption', 'Trust..Government.Corruption.': 'Corruption', 'Perceptions of corruption': 'Corruption',
            'Generosity': 'Generosity',
            'Region': 'Region'
        }

        df = df.rename(columns=rename_map)
        keepcols = ['Year', 'Country', 'Region', 'Happiness_Score', 'GDP_per_capita', 
                        'Social_support', 'Healthy_life_expectancy', 'Freedom', 'Generosity', 'Corruption']
        existcols = [col for col in keepcols if col in df.columns]
        df = df[existcols]
        procdfs.append(df)

    alldf = pd.concat(procdfs, ignore_index=True)
    
    # Восстановление Region для 2017-2019 
    regionmap = (alldf.dropna(subset=['Region'])
                      .drop_duplicates('Country')
                      .set_index('Country')['Region'].to_dict())
    aliases = {
        'Taiwan Province of China': 'Taiwan',
        'Hong Kong S.A.R., China': 'Hong Kong',
        'North Macedonia': 'Macedonia',
        'Trinidad & Tobago': 'Trinidad and Tobago',
        'Northern Cyprus': 'North Cyprus',
    }
    alldf['Country'] = alldf['Country'].replace(aliases)
    alldf['Region'] = alldf['Region'].fillna(alldf['Country'].map(regionmap))
    manualregion = {'Gambia': 'Sub-Saharan Africa'}
    alldf['Region'] = alldf['Region'].fillna(alldf['Country'].map(manualregion))
    left = alldf[alldf['Region'].isna()]['Country'].unique()
    print(f"Регион восстановлен. Осталось без региона: {len(left)}")
    if len(left) > 0:
        print("Страны без региона:", list(left))

    alldf['GDP_per_capita'] = alldf['GDP_per_capita'].replace(0.0, np.nan)
    numericcols = ['GDP_per_capita', 'Social_support', 'Healthy_life_expectancy', 
                    'Freedom', 'Generosity', 'Corruption']
    for col in numericcols:
        medianval = alldf[col].median()
        alldf[col] = alldf[col].fillna(medianval)
    dfencod = pd.get_dummies(alldf, columns=['Region'], drop_first=False)

    if 'Country' in dfencod.columns:
        dfencod = dfencod.drop(columns=['Country'])

    return dfencod

dfclean = preprocessing()

print("Итоговая информация о датасете")
print(f"Строк: {dfclean.shape[0]}, Столбцов: {dfclean.shape[1]}")
print("\nПервые 5 строк")
print(dfclean.head())

# Сохраняем результат в папку trainmodel/
os.makedirs(OUTPUT_DIR, exist_ok=True)
output_path = os.path.join(OUTPUT_DIR, 'worldhappiness.csv')
dfclean.to_csv(output_path, index=False)
print(f"\nФайл сохранён: {output_path}")