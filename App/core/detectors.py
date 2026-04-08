import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from core.logger import logger

def run_ml_analysis(df, selected_features, algorithm, contamination, params):
    try:
        X = df[selected_features].copy()
        
     
        cat_features = X.select_dtypes(include=['object', 'category']).columns
        num_features = X.select_dtypes(include=['number']).columns

        preprocessor = ColumnTransformer(
            transformers=[
                ('num', StandardScaler(), num_features),
                ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat_features)
            ])
        
        X_processed = preprocessor.fit_transform(X)
        model = None
        preds = None

        if algorithm == "Isolation Forest (Genel)":
            model = IsolationForest(contamination=contamination, n_estimators=params['n_estimators'], random_state=42)
            preds = model.fit_predict(X_processed)
        
        elif algorithm == "Local Outlier Factor (Yoğunluk)":
            model = LocalOutlierFactor(contamination=contamination, n_neighbors=params['n_neighbors'])
            preds = model.fit_predict(X_processed)
        
        elif algorithm == "One-Class SVM (Sınır Çizme)":
            model = OneClassSVM(gamma='auto', nu=contamination)
            preds = model.fit_predict(X_processed)

        
        df_ml = df.copy()
        df_ml['Anomali_Durumu'] = ['Normal' if x == 1 else 'Anomali' for x in preds]
        outliers_ml = df_ml[df_ml['Anomali_Durumu'] == 'Anomali']

       
        plot_df = None
        if X_processed.shape[0] > 0:
            pca = PCA(n_components=2)
            X_dense = X_processed.toarray() if hasattr(X_processed, "toarray") else X_processed
            X_pca = pca.fit_transform(X_dense)
            plot_df = pd.DataFrame(data=X_pca, columns=['X', 'Y'])
            plot_df['Durum'] = df_ml['Anomali_Durumu']

        logger.info(f"ML Çalıştı: {algorithm}, Bulunan: {len(outliers_ml)}")
        return outliers_ml, df_ml, plot_df, None

    except Exception as e:
        logger.error(f"ML Hatası: {e}")
        return None, None, None, str(e)