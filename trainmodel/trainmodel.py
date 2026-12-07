import os
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score


CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(CURRENT_DIR, 'worldhappiness.csv')

# PNG-графики складываем в отдельную папку graphs/ (рядом с trainmodel/)
GRAPHS_DIR = os.path.join(os.path.dirname(CURRENT_DIR), 'graphs')
os.makedirs(GRAPHS_DIR, exist_ok=True)


def load_prepared_data():
    """Загружает предобработанный датасет из своей папки."""
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(
            f"Файл {DATA_PATH} не найден. "
            "Сначала запустите preprocessing/preprocessing.py"
        )
    return pd.read_csv(DATA_PATH)


def split_and_scale(df):
    """Хронологическое разделение выборки и масштабирование признаков."""
    train_df = df[df['Year'] <= 2017].copy()
    test_df = df[df['Year'] > 2017].copy()

    X_train = train_df.drop(columns=['Happiness_Score', 'Year'])
    y_train = train_df['Happiness_Score']

    X_test = test_df.drop(columns=['Happiness_Score', 'Year'])
    y_test = test_df['Happiness_Score']

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    return X_train_scaled, X_test_scaled, y_train, y_test, scaler, X_train.columns


def get_models():
    """Возвращает словарь моделей для обучения."""
    models = {
        "Linear Regression": LinearRegression(),
        "Ridge Regression": Ridge(alpha=1.0),
        "Lasso Regression": Lasso(alpha=0.05),
        "ElasticNet": ElasticNet(alpha=0.05, l1_ratio=0.5, random_state=42),
        "Random Forest": RandomForestRegressor(n_estimators=100, max_depth=5, random_state=42)
    }
    return models


def evaluate_models(models, X_train, y_train, X_test, y_test):
    """Обучает модели и возвращает таблицу с метриками."""
    results = []

    print("\n=== Результаты обучения и прогнозирования ===")
    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)

        results.append({"Model": name, "MAE": mae, "R2": r2})
        print(f"{name:20} | MAE: {mae:.4f} | R2: {r2:.4f}")

    return pd.DataFrame(results)


def plot_metrics(results_df):
    """Строит и сохраняет графики сравнения моделей."""
    plt.figure(figsize=(12, 5))

    plt.subplot(1, 2, 1)
    sns.barplot(x='Model', y='MAE', hue='Model', data=results_df, palette='Blues_r', legend=False)
    plt.title('Mean Absolute Error (MAE)')
    plt.xticks(rotation=45, ha='right')
    plt.ylabel('MAE')

    plt.subplot(1, 2, 2)
    sns.barplot(x='Model', y='R2', hue='Model', data=results_df, palette='Greens_r', legend=False)
    plt.title('R-squared (R2)')
    plt.xticks(rotation=45, ha='right')
    plt.ylabel('R2 ')

    plt.tight_layout()
    plot_path = os.path.join(GRAPHS_DIR, 'model_comparison_metrics.png')
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.show()
    print(f"График метрик сохранён: {plot_path}")


def plot_feature_importance(model, feature_names):
    """Строит и сохраняет график важности признаков (Random Forest)."""
    importance_df = pd.DataFrame({
        'Feature': feature_names,
        'Importance': model.feature_importances_
    }).sort_values(by='Importance', ascending=False)

    print("\nВажность признаков (Random Forest)")
    print(importance_df.head(10).to_string(index=False))

    plt.figure(figsize=(10, 12))
    sns.barplot(x='Importance', y='Feature', hue='Feature', data=importance_df.head(10), palette='viridis', legend=False)
    plt.title('Топ 10 важнейших признаков')
    plt.xlabel('Importance Score')
    plt.ylabel('Feature')
    plt.tight_layout()

    plot_path = os.path.join(GRAPHS_DIR, 'feature_importance.png')
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    plt.show()
    print(f"График важности сохранён: {plot_path}")


def save_artifacts(models, best_name, scaler, feature_names):
    """Сохраняет все обученные модели, лучшую модель, скейлер и признаки."""
    print("\nАртефакты сохранены:")

    # 1. Все пять моделей — по отдельным файлам (для переключения в приложении)
    for name, model in models.items():
        safe_name = name.lower().replace(' ', '_')
        model_path = os.path.join(CURRENT_DIR, f'happiness_{safe_name}.joblib')
        joblib.dump(model, model_path)
        print(f"  - Модель {name}: {model_path}")

    # 2. Лучшая модель (по MAE) — под историческим именем файла
    best_model = models[best_name]
    best_path = os.path.join(CURRENT_DIR, 'happiness_model.joblib')
    joblib.dump(best_model, best_path)
    print(f"  - Лучшая модель ({best_name}): {best_path}")

    # 3. Скейлер и список признаков
    scaler_path = os.path.join(CURRENT_DIR, 'happiness_scaler.joblib')
    features_path = os.path.join(CURRENT_DIR, 'happiness_features.joblib')
    joblib.dump(scaler, scaler_path)
    joblib.dump(list(feature_names), features_path)
    print(f"  - Скейлер: {scaler_path}")
    print(f"  - Признаки: {features_path}")


def main():
    """Основной пайплайн обучения."""
    print("=" * 50)
    print("Этап 1: Загрузка подготовленных данных...")
    df = load_prepared_data()
    print(f"Размер датасета: {df.shape}")

    print("\nЭтап 2: Разделение на выборки и масштабирование...")
    X_train, X_test, y_train, y_test, scaler, feature_names = split_and_scale(df)
    print(f"Train size: {X_train.shape[0]}, Test size: {X_test.shape[0]}")

    print("\nЭтап 3: Обучение моделей...")
    models = get_models()
    results_df = evaluate_models(models, X_train, y_train, X_test, y_test)

    print("\nСводная таблица результатов")
    print(results_df.to_string(index=False))

    # Лучшая модель — с минимальной ошибкой MAE
    best_name = results_df.loc[results_df['MAE'].idxmin(), 'Model']
    print(f"\nЛучшая модель: {best_name} "
          f"(MAE {results_df['MAE'].min():.4f})")

    print("\nЭтап 4: Визуализация результатов...")
    plot_metrics(results_df)

    print("\nЭтап 5: Анализ важности признаков...")
    importance_model = models["Random Forest"]
    plot_feature_importance(importance_model, feature_names)

    print("\nЭтап 6: Сохранение артефактов...")
    save_artifacts(models, best_name, scaler, feature_names)

    print("=" * 50)
    print("Обучение завершено успешно!")
    print("=" * 50)


if __name__ == "__main__":
    main()