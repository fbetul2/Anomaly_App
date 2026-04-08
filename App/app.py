import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from core.loader import load_data, get_tables
from core.repair import delete_records, update_single_column
from core.detectors import run_ml_analysis
from core.db import get_db_connection 
from core.reporting import create_instant_report
from logger_utils import AuditLogger 
import time
import os 

st.set_page_config(page_title="Anomali Tespiti", layout="wide")
st.title("İLİŞKİSEL VERİ TABANINDA ANOMALİ TESPİTİ VE OTOMATİK DÜZELTME")

if 'df' not in st.session_state: st.session_state.df = None
if 'table_name' not in st.session_state: st.session_state.table_name = None
if 'db_config' not in st.session_state: st.session_state.db_config = {}

st.sidebar.title("KONTROL PANELİ")

with st.sidebar.expander("Veritabanı Bağlantısı", expanded=not bool(st.session_state.db_config)):
    host = st.text_input("Host", "localhost")
    user = st.text_input("Kullanıcı Adı", "root")
    password = st.text_input("Şifre", type="password")
    database = st.text_input("Veritabanı Adı")
    
    if st.button("Bağlan"):
        try:
            test_config = {
                "host": host, 
                "user": user, 
                "password": password, 
                "database": database
            }
            conn = get_db_connection(manual_config=test_config)
            if conn.is_connected():
                st.session_state.db_config = test_config
                st.success("Bağlantı Başarılı")
                AuditLogger.log_event("Sistem Girisi", f"Kullanici baglandi: {database}", "SUCCESS")
                conn.close()
                st.rerun()
        except Exception as e:
            st.error(f"Bağlantı Hatası: {e}")
            AuditLogger.log_error("Veritabani Baglantisi", str(e))

if st.session_state.db_config:
    tables = get_tables()
    
    if tables:
        selected_table = st.sidebar.selectbox("Tablo Seçiniz:", tables)

        if st.sidebar.button("Veriyi Getir / Yenile", type="primary"):
            with st.spinner('Veriler yükleniyor...'):
                st.session_state.table_name = selected_table
                st.session_state.df = load_data(selected_table)
                if 'generated_report_path' in st.session_state:
                    del st.session_state['generated_report_path']

                AuditLogger.log_event("Veri Yukleme", f"Tablo: {selected_table}", "SUCCESS")
                st.rerun()

        st.sidebar.divider()
        st.sidebar.header("Raporlama")
        
        if st.session_state.table_name:
            if st.sidebar.button("Raporu Hazırla (PDF)"):
                with st.spinner("Rapor oluşturuluyor..."):
                    try:
                        report_path = create_instant_report(st.session_state.db_config, st.session_state.table_name)
                        
                        if report_path and os.path.exists(report_path):
                            st.session_state['generated_report_path'] = report_path
                            st.sidebar.success("Rapor Hazır")
                            AuditLogger.log_event("Raporlama", "PDF olusturuldu", "SUCCESS")
                        else:
                            st.sidebar.error(f"Rapor oluşturulamadı: {report_path}")
                            
                    except Exception as e:
                        st.sidebar.error(f"Hata: {e}")
                        AuditLogger.log_error("Raporlama", str(e))
            
            if 'generated_report_path' in st.session_state:
                file_path = st.session_state['generated_report_path']
                if os.path.exists(file_path):
                    with open(file_path, "rb") as pdf_file:
                        st.sidebar.download_button(
                            label="PDF Raporunu İndir",
                            data=pdf_file,
                            file_name=os.path.basename(file_path),
                            mime="application/pdf"
                        )
                else:
                    st.sidebar.warning("Dosya yolu hatası.")
        else:
            st.sidebar.info("Önce veriyi getirin.")

    else:
        st.sidebar.warning("Tablo bulunamadı.")
else:
    st.info("Bağlantı bekleniyor.")

if st.session_state.df is not None:
    df = st.session_state.df
    table_name = st.session_state.table_name

    tab_home, tab1, tab2, tab3, tab4 = st.tabs([
        "1- Genel Bakış", "2- Eksik Veri", "3- Sayısal Anomali", "4- Kategorik Anomali", "5- AI Analizi"
    ])

    with tab_home:
        st.header(f"Veri Kalite Paneli: {table_name}")
    
        total_rows = df.shape[0]
        total_cols = df.shape[1]
    
        memory_usage = df.memory_usage(deep=True).sum() / (1024 ** 2)
        
        total_null = df.isnull().sum().sum()
        null_ratio = (total_null / df.size) * 100 if df.size > 0 else 0
        duplicates = df.duplicated().sum()
        
        num_cols = len(df.select_dtypes(include=[np.number]).columns)
        cat_cols = len(df.select_dtypes(include=['object', 'category']).columns)
        other_cols = total_cols - (num_cols + cat_cols)

        k1, k2, k3, k4, k5 = st.columns(5)
        
        k1.metric("Satır Sayısı", f"{total_rows:,}")
        k2.metric("Sütun Sayısı", total_cols)
        k3.metric("Bellek (MB)", f"{memory_usage:.2f} MB") 
        k4.metric("Eksik Veri Oranı", f"%{null_ratio:.2f}") 
        k5.metric("Tekrar Eden", duplicates)
        
        st.divider()
        g1, g2 = st.columns([1, 2]) 
        
        with g1:
            st.subheader("Sütun Tipleri Dağılımı")
            type_df = pd.DataFrame({
                "Tip": ["Sayısal", "Kategorik", "Diğer"],
                "Adet": [num_cols, cat_cols, other_cols]
            })
            fig_type = px.pie(
                type_df, 
                values="Adet", 
                names="Tip", 
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set2
            )
            fig_type.update_layout(margin=dict(t=0, b=0, l=0, r=0), height=300)
            st.plotly_chart(fig_type, use_container_width=True)
            
        with g2:
            st.subheader("Veri Ön İzleme Tablosu")
            st.dataframe(df.head(8), use_container_width=True)

    with tab1:
        st.header("Eksik Veri Yönetimi")
        missing_df = df.isnull().sum().to_frame(name="Eksik")
        missing_df = missing_df[missing_df["Eksik"] > 0]
        
        if missing_df.empty: st.success("Eksik veri yok.")
        else:
            c1, c2 = st.columns(2)
            target_col = c1.selectbox("Sütun:", missing_df.index)
            pk_col = c2.selectbox("ID:", df.columns, key="pk_selector_tab1")
            
            is_numeric = False
            try:
                pd.to_numeric(df[target_col].dropna(), errors='raise')
                is_numeric = True
            except: is_numeric = False

            if 'editor_data' not in st.session_state or st.session_state.get('cur_col_t1') != target_col:
                temp = df[df[target_col].isnull()].copy()
                temp.insert(0, "Seç", False)
                st.session_state['editor_data'] = temp
                st.session_state['cur_col_t1'] = target_col

            c_btn1, c_btn2, c_space = st.columns([1, 1, 8])
            with c_btn1:
                if st.button("Tümünü Seç", key="t1_all", use_container_width=True):
                    st.session_state['editor_data']["Seç"] = True
                    st.rerun()
            with c_btn2:
                if st.button("Temizle", key="t1_clr", use_container_width=True):
                    st.session_state['editor_data']["Seç"] = False
                    st.rerun()

            edited_df = st.data_editor(st.session_state['editor_data'], key="ed_t1", use_container_width=True)
            st.session_state['editor_data'] = edited_df
            
            ids_update = edited_df[edited_df["Seç"]][pk_col].tolist()
            
            if ids_update:
                st.divider()
                c3, c4, c5 = st.columns([2, 1, 1])
                opts = ["Satırları Sil", "Sabit Değer"]
                if is_numeric: opts = ["Ortalama", "Medyan", "Interpolasyon", "Önceki Değer"] + opts
                else: opts = ["Mod (En Sık)", "Önceki Değer"] + opts
                
                method = c3.selectbox("Yöntem:", opts)
                custom_val = c4.text_input("Değer:", "0") if "Sabit" in method else None
                
                with c5:
                    st.write("")
                    st.write("")
                    if st.button("UYGULA", type="primary", use_container_width=True):
                        series = df[target_col].copy()
                        if is_numeric: series = pd.to_numeric(series, errors='coerce')
                        
                        filled = series 
                        if "Ortalama" in method: filled = series.fillna(series.mean())
                        elif "Medyan" in method: filled = series.fillna(series.median())
                        elif "Mod" in method: filled = series.fillna(series.mode()[0])
                        elif "Sabit" in method: filled = series.fillna(float(custom_val) if is_numeric else custom_val)
                        
                        cnt = 0
                        err = None
                        
                        if "Sil" in method:
                            cnt, err = delete_records(table_name, pk_col, ids_update)
                            if not err:
                                AuditLogger.log_event("Kayit Silme (Eksik Veri)", f"{cnt} adet silindi.", "SUCCESS")
                        else:
                            prog = st.progress(0)
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            try:
                                for i, uid in enumerate(ids_update):
                                    row_idx = df[df[pk_col] == uid].index[0]
                                    val = filled.iloc[row_idx]
                                    if pd.isna(val): continue
                                    if hasattr(val, 'item'): val = val.item()
                                    cursor.execute(f"UPDATE {table_name} SET {target_col} = %s WHERE {pk_col} = %s", (val, uid))
                                    cnt += 1
                                    prog.progress((i+1)/len(ids_update))
                                conn.commit()
                                AuditLogger.log_event("Onarim (Eksik Veri)", f"{cnt} adet onarildi: {method}", "SUCCESS")
                            except Exception as e:
                                err = str(e)
                                AuditLogger.log_error("Tab1 Update", err)
                            finally:
                                conn.close()
                        
                        if err: st.error(err)
                        else:
                            st.success(f"İşlem Başarılı! {cnt} kayıt.")
                            del st.session_state['editor_data']
                            st.session_state.df = load_data(table_name)
                            st.rerun()

    with tab2:
        st.header("Sayısal Anomali Tespiti")
        
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        cat_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        if not num_cols: 
            st.warning("Sayısal sütun yok.")
        else:
            c1, c2, c3 = st.columns(3)
           
            target_t2 = c1.selectbox("Analiz Sütunu (Sayısal):", num_cols, key="t2_col")
         
            group_col = c2.selectbox("Gruplandırma (Kategori):", [None] + cat_cols, key="t2_group")
        
            pk_t2 = c2.selectbox("ID Sütunu:", df.columns, key="t2_pk")

       
            outliers = pd.DataFrame()
            
            if group_col:
              
                for group_name in df[group_col].dropna().unique():
             
                    sub_df = df[df[group_col] == group_name]
                    
                    if len(sub_df) > 1: 
                        Q1 = sub_df[target_t2].quantile(0.25)
                        Q3 = sub_df[target_t2].quantile(0.75)
                        IQR = Q3 - Q1
                       
                        lower = Q1 - 3.0 * IQR 
                        upper = Q3 + 3.0 * IQR
                        

                        local_outs = sub_df[(sub_df[target_t2] < lower) | (sub_df[target_t2] > upper)]
                        outliers = pd.concat([outliers, local_outs])
            else:

                Q1 = df[target_t2].quantile(0.25)
                Q3 = df[target_t2].quantile(0.75)
                IQR = Q3 - Q1
                lower, upper = Q1 - 3.0 * IQR, Q3 + 3.0 * IQR
                outliers = df[(df[target_t2] < lower) | (df[target_t2] > upper)]


            st.divider()
            
            if outliers.empty: 
                st.success("Seçilen kriterlere göre anomali bulunamadı.")
            else:
                st.error(f"Toplam Anomali: {len(outliers)}")
                
     
                if 'ed_t2_data' not in st.session_state or st.session_state.get('cur_col_t2') != target_t2:
                    temp = outliers.copy()
                    temp.insert(0, "Seç", False)
                    st.session_state['ed_t2_data'] = temp
                    st.session_state['cur_col_t2'] = target_t2
                
       
                c_btn1, c_btn2, _ = st.columns([1, 1, 8])
                with c_btn1:
                    if st.button("Tümünü Seç", key="num_all"):
                        st.session_state['ed_t2_data']["Seç"] = True
                        st.rerun()
                with c_btn2:
                    if st.button("Temizle", key="num_clr"):
                        st.session_state['ed_t2_data']["Seç"] = False
                        st.rerun()

                
                ed_t2 = st.data_editor(st.session_state['ed_t2_data'], key="ed_t2", use_container_width=True)
                st.session_state['ed_t2_data'] = ed_t2
                
                ids_fix = ed_t2[ed_t2["Seç"]][pk_t2].tolist()

                if ids_fix:
                    st.divider()
                    st.markdown(" Onarım İşlemleri")
                    c3, c4, c5 = st.columns([2, 2, 1])
                    
          
                    met_t2 = c3.selectbox("Yöntem:", ["Medyan (Grup Bazlı)", "Ortalama (Grup Bazlı)", "Sil", "Sınırla (Capping)"])
                    
                    with c5:
                        st.write("")
                        st.write("")
                        if st.button("UYGULA", key="btn_t2", type="primary"):
                            cnt = 0
                            err = None
                            
                     
                            if "Sil" in met_t2:
                                cnt, err = delete_records(table_name, pk_t2, ids_fix)
                                if not err: AuditLogger.log_event("Silme (Sayisal)", f"{cnt} silindi", "SUCCESS")
                            
                      
                            else:
                                prog = st.progress(0)
                                conn = get_db_connection()
                                cursor = conn.cursor()
                                try:
                                    total_ops = len(ids_fix)
                                    for i, uid in enumerate(ids_fix):
                                      
                                        if group_col:
                                        
                                            row_cat = df[df[pk_t2] == uid][group_col].values[0]
                                           
                                            subset = df[df[group_col] == row_cat][target_t2].dropna()
                                        else:
                                            subset = df[target_t2].dropna()
                                        
                                        new_val = 0
                                        if "Medyan" in met_t2: new_val = subset.median()
                                        elif "Ortalama" in met_t2: new_val = subset.mean()
                                        elif "Sınırla" in met_t2: 
                                         
                                            Q3_loc = subset.quantile(0.75)
                                            IQR_loc = Q3_loc - subset.quantile(0.25)
                                            new_val = Q3_loc + 3.0 * IQR_loc

                        
                                        if hasattr(new_val, 'item'): new_val = new_val.item()
                                        
                                        cursor.execute(f"UPDATE {table_name} SET {target_t2} = %s WHERE {pk_t2} = %s", (new_val, uid))
                                        cnt += 1
                                        prog.progress((i + 1) / total_ops)
                                    
                                    conn.commit()
                                    AuditLogger.log_event("Onarim (Grup Bazli)", f"{cnt} onarildi: {met_t2}", "SUCCESS")
                                    
                                except Exception as e:
                                    err = str(e)
                                finally:
                                    conn.close()

                            if not err:
                                st.success(f"İşlem Tamamlandı: {cnt} kayıt.")
                                del st.session_state['ed_t2_data']
                                st.session_state.df = load_data(table_name)
                                st.rerun()
                            else:
                                st.error(err)
    with tab3:
        st.header("Kategorik Veri Temizleme")
        candidates = df.select_dtypes(include=['object', 'category']).columns.tolist()
        cat_cols = [c for c in candidates if df[c].nunique() < len(df)*0.5]
        
        if not cat_cols: st.warning("Uygun sütun yok.")
        else:
            c1, c2 = st.columns(2)
            tgt_t3 = c1.selectbox("Sütun:", cat_cols)
            pk_t3 = c2.selectbox("ID:", df.columns)
            
            vc = df[tgt_t3].value_counts().reset_index()
            vc.columns = ["Değer", "Adet"]
            vc["Yüzde"] = (vc["Adet"] / len(df)) * 100
            
            c_gr, c_inp = st.columns([3, 1])
            with c_gr: st.plotly_chart(px.bar(vc, x="Değer", y="Adet"), use_container_width=True)
            with c_inp: thresh = st.number_input("Eşik (%)", 0.0, 100.0, 1.0)
            
            rares = vc[vc["Yüzde"] < thresh]["Değer"].tolist()
            outs = df[df[tgt_t3].isin(rares)].copy()

            if outs.empty: st.success("Seçilen kriterlere göre anomali bulunamadı.")
            else:
                st.error(f"Tespit: {len(outs)}")
                if 'ed_t3_data' not in st.session_state or st.session_state.get('cur_t3') != tgt_t3:
                    temp = outs.copy()
                    temp.insert(0, "Seç", False)
                    st.session_state['ed_t3_data'] = temp
                    st.session_state['cur_t3'] = tgt_t3

                c_btn1, c_btn2, c_space = st.columns([1, 1, 8])
                with c_btn1:
                    if st.button("Tümünü Seç", key="cat_all", use_container_width=True):
                        st.session_state['ed_t3_data']["Seç"] = True
                        st.rerun()
                with c_btn2:
                    if st.button("Temizle", key="cat_clr", use_container_width=True):
                        st.session_state['ed_t3_data']["Seç"] = False
                        st.rerun()

                ed_t3 = st.data_editor(st.session_state['ed_t3_data'], key="ed_t3", use_container_width=True)
                st.session_state['ed_t3_data'] = ed_t3
                ids_fix_t3 = ed_t3[ed_t3["Seç"]][pk_t3].tolist()

                if ids_fix_t3:
                    st.divider()
                    c3, c4, c5 = st.columns([2, 2, 1])
                    act_t3 = c3.selectbox("İşlem:", ["Yeni Değer Gir", "Mod", "Sil"])
                    val_t3 = c4.text_input("Değer:") if "Yeni" in act_t3 else None
                    
                    with c5:
                        st.write("")
                        st.write("")
                        if st.button("UYGULA", key="btn_t3", type="primary", use_container_width=True):
                            is_del = ("Sil" in act_t3)
                            target_val = val_t3 if not is_del and "Yeni" in act_t3 else (df[tgt_t3].mode()[0] if not is_del else None)

                            if is_del:
                                cnt, err = delete_records(table_name, pk_t3, ids_fix_t3)
                                if not err: AuditLogger.log_event("Silme (Kategorik)", f"{cnt} silindi", "SUCCESS")
                            else:
                                prog = st.progress(0)
                                cnt, err = update_single_column(table_name, pk_t3, tgt_t3, ids_fix_t3, target_val, prog)
                                if not err: AuditLogger.log_event("Onarim (Kategorik)", f"{cnt} onarildi", "SUCCESS")
                            
                            if not err:
                                st.success("Başarılı")
                                del st.session_state['ed_t3_data']
                                st.session_state.df = load_data(table_name)
                                st.rerun()
                            else: st.error(err)

    with tab4:
        st.header("Yapay Zeka Analizi")
        if df.isnull().values.any(): st.error("Lütfen önce eksik verileri temizleyin.")
        else:
            cols = [c for c in df.columns if "id" not in c.lower()]
            c1, c2 = st.columns([3, 1])
            feats = c1.multiselect("Veriler:", cols, default=cols[:5])
            pk_ml = c2.selectbox("ID:", df.columns, key="ml_pk")

            if len(feats) < 2: st.warning("En az 2 veri seçin.")
            else:
                st.divider()
                c_set, c_vis = st.columns([1, 2])
                
                # --- AYARLAR KISMI ---
                with c_set:
                    st.subheader("Ayarlar")
                    algo = st.selectbox("Algoritma:", ["Isolation Forest", "LOF", "One-Class SVM"])
                    sens = st.select_slider("Hassasiyet:", ["Düşük", "Orta", "Yüksek"], value="Orta")
                    cont = {"Düşük": 0.01, "Orta": 0.05, "Yüksek": 0.1}[sens]
                    
                    if st.button("ANALİZ ET", type="primary", use_container_width=True):
                        with st.spinner("Taranıyor..."):
                            real_algo = {"Isolation Forest":"Isolation Forest (Genel)", "LOF":"Local Outlier Factor (Yoğunluk)", "One-Class SVM":"One-Class SVM (Sınır Çizme)"}[algo]
                            out, df_full, plt_df, err = run_ml_analysis(df, feats, real_algo, cont, {'n_estimators':100, 'nu':cont})
                            
                            if err: st.error(err)
                            else:
                                st.session_state['ml_res'] = out
                                st.session_state['ml_all'] = df_full
                                st.session_state['ml_plt'] = plt_df
                                AuditLogger.log_event("AI Analizi", f"{len(out)} anomali bulundu", "SUCCESS")

                # --- GÖRSELLEŞTİRME VE YAZILI SONUÇ KISMI (Burayı Düzenledim) ---
                with c_vis:
                    if 'ml_plt' in st.session_state and st.session_state['ml_plt'] is not None:
                        # Sayısal verileri çekip yazıya döküyoruz
                        plt_data = st.session_state['ml_plt']
                        n_norm = len(plt_data[plt_data['Durum'] == 'Normal'])
                        n_anom = len(plt_data[plt_data['Durum'] == 'Anomali'])
                        
                        # İSTEDİĞİN KISIM: Tablo değil, YAZI olarak gösterimi
                        st.markdown(f"##### 📊 Analiz Sonucu: :green[{n_norm} Normal] | :red[{n_anom} Anomali]")
                        
                        # Grafik
                        fig = px.scatter(plt_data, x='X', y='Y', color='Durum', color_discrete_map={'Normal':'#00CC96', 'Anomali':'#EF553B'})
                        st.plotly_chart(fig, use_container_width=True)

                # --- SONUÇ LİSTESİ VE DÜZELTME KISMI ---
                if 'ml_res' in st.session_state and not st.session_state['ml_res'].empty:
                    res = st.session_state['ml_res']
                    st.divider()
                    st.error(f"{len(res)} Anomali Tespit Edildi")
                    
                    c_fix, c_inf = st.columns([2, 3])
                    with c_fix:
                        if st.button("OTONOM ONAR (Medyan)", type="primary", use_container_width=True):
                            ids = res[pk_ml].tolist()
                            full_data = st.session_state['ml_all']
                            with st.status("Onarılıyor..."):
                                for col in feats:
                                    if pd.api.types.is_numeric_dtype(full_data[col]):
                                        med = full_data[col].median()
                                        update_single_column(table_name, pk_ml, col, ids, med, None)
                            
                            AuditLogger.log_event("Otonom Onarim", f"{len(ids)} kayit onarildi", "SUCCESS")
                            st.success("Tamamlandı")
                            time.sleep(1)
                            del st.session_state['ml_res']
                            st.session_state.df = load_data(table_name)
                            st.rerun()

                    if 'ed_t4_data' not in st.session_state:
                        temp = res.drop(columns=['Anomali_Durumu']).copy()
                        temp.insert(0, "Seç", False)
                        st.session_state['ed_t4_data'] = temp
                    
                    c_b1, c_b2, c_sp = st.columns([1, 1, 8])
                    with c_b1:
                        if st.button("Tümünü Seç", key="ai_all", use_container_width=True):
                            st.session_state['ed_t4_data']["Seç"] = True
                            st.rerun()
                    with c_b2:
                        if st.button("Temizle", key="ai_clr", use_container_width=True):
                            st.session_state['ed_t4_data']["Seç"] = False
                            st.rerun()

                    ed_ml = st.data_editor(st.session_state['ed_t4_data'], key="ed_ml", use_container_width=True)
                    st.session_state['ed_t4_data'] = ed_ml
                    
                    # --- HATA DÜZELTME (KeyError Çözümü) ---
                    sel_rows = ed_ml[ed_ml["Seç"]]
                    if pk_ml in sel_rows.columns:
                        ids_del = sel_rows[pk_ml].tolist()
                    else:
                        ids_del = sel_rows.index.tolist()
                    
                    if ids_del:
                        st.warning(f"{len(ids_del)} kayıt silinecek.")
                        if st.button("SEÇİLENLERİ SİL", type="primary", use_container_width=True):
                            cnt, err = delete_records(table_name, pk_ml, ids_del)
                            if not err:
                                AuditLogger.log_event("Silme (AI)", f"{cnt} silindi", "SUCCESS")
                                st.success("Silindi")
                                del st.session_state['ml_res']
                                st.session_state.df = load_data(table_name)
                                st.rerun()
                            else: st.error(err)