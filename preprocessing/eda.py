import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os

# Пути к файлам
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(CURRENT_DIR)
DATA_PATH = os.path.join(PROJECT_DIR, 'trainmodel', 'worldhappiness.csv')

# PNG-графики складываем в отдельную папку graphs/
GRAPHS_DIR = os.path.join(PROJECT_DIR, 'graphs')
os.makedirs(GRAPHS_DIR, exist_ok=True)
HEATMAP_PATH = os.path.join(GRAPHS_DIR, 'correlation_heatmap.png')
SCATTER_PATH = os.path.join(GRAPHS_DIR, 'scatter_plots.png')

def main():
    print("Этап: Исследовательский анализ данных ")
    
    if not os.path.exists(DATA_PATH):
        print(f"Ошибка: Файл {DATA_PATH} не найден.")
        print("Сначала запустите preprocessing.py")
        return

    print("1. Загрузка очищенных данных...")
    df = pd.read_csv(DATA_PATH)
    
    print("\n2. Расчет корреляции Пирсона с целевой переменной (Happiness_Score):")
    numeric_df = df.select_dtypes(include=['number'])
    corr_with_target = numeric_df.corr()['Happiness_Score'].sort_values(ascending=False)
    
    for feature, corr_value in corr_with_target.items():
        if feature != 'Happiness_Score':
            print(f"  {feature:25} : {corr_value:.4f}")

    print("\n3. Построение корреляционной матрицы")
    plt.figure(figsize=(12, 10))
    correlation_matrix = numeric_df.corr()
    
    sns.heatmap(
        correlation_matrix, 
        annot=True, cmap='coolwarm', fmt=".2f", linewidths=0.5, square=True, vmin=-1, vmax=1,
        cbar_kws={"shrink": 0.8}
    )
    plt.title('Correlation Matrix of Features', fontsize=16, fontweight='bold', pad=15)
    plt.xticks(rotation=45, ha='right', fontsize=10)
    plt.yticks(rotation=0, fontsize=10)
    plt.subplots_adjust(left=0.20, right=0.90, top=0.90, bottom=0.25)
    plt.savefig(HEATMAP_PATH, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Тепловая карта сохранена: {HEATMAP_PATH}")

    print("\n4. Построение графиков разброса для ключевых признаков")
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    sns.regplot(
        x='GDP_per_capita', y='Happiness_Score', data=df, 
        ax=axes[0], scatter_kws={'alpha':0.6, 'color': '#1f77b4'}, line_kws={'color': 'red'}
    )
    axes[0].set_title('Happiness Score vs GDP per Capita', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('GDP per Capita', fontsize=12)
    axes[0].set_ylabel('Happiness Score', fontsize=12)
    axes[0].grid(True, linestyle='--', alpha=0.6)

    sns.regplot(
        x='Healthy_life_expectancy', y='Happiness_Score', data=df, 
        ax=axes[1], scatter_kws={'alpha':0.6, 'color': '#2ca02c'}, line_kws={'color': 'red'}
    )
    axes[1].set_title('Happiness Score vs Healthy Life Expectancy', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('Healthy Life Expectancy', fontsize=12)
    axes[1].set_ylabel('Happiness Score', fontsize=12)
    axes[1].grid(True, linestyle='--', alpha=0.6)

    plt.tight_layout()
    plt.savefig(SCATTER_PATH, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Графики разброса сохранены: {SCATTER_PATH}")
    
    print("EDA завершена успешно!")

if __name__ == "__main__":
    main()