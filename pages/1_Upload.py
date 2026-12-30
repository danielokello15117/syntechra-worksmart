import io
from pathlib import Path
import pandas as pd
import streamlit as st
st.title('Upload transactions')
st.caption('Maximum file size: 10 MB. CSV or XLSX. Source files are not modified.')
upload=st.file_uploader('Choose file',type=['csv','xlsx'])
if st.button('Load bundled synthetic sample'):
    st.session_state['df']=pd.read_csv(Path(__file__).resolve().parents[1]/'sample_data'/'synthetic_transactions.csv',dtype='string')
    st.session_state.pop('issues',None)
    for key in ('working','audit','excluded'): st.session_state.pop(key,None)
if upload is not None:
    if upload.size > 10*1024*1024: st.error('File exceeds 10 MB.')
    else:
        try:
            raw=upload.getvalue()
            if upload.name.lower().endswith('.csv'):
                df=pd.read_csv(io.BytesIO(raw),dtype='string')
            else:
                workbook=pd.ExcelFile(io.BytesIO(raw))
                sheet=st.selectbox('Choose worksheet',workbook.sheet_names)
                df=pd.read_excel(io.BytesIO(raw),sheet_name=sheet,dtype='string')
            st.session_state['df']=df
            st.session_state.pop('issues',None)
            for key in ('working','audit','excluded'): st.session_state.pop(key,None)
            st.success(f'Loaded {len(df):,} rows.')
        except Exception as exc: st.error(f'Unable to read file: {exc}')
if 'df' in st.session_state:
    st.write('Detected columns:',', '.join(st.session_state.df.columns))
    st.dataframe(st.session_state.df.head(30),use_container_width=True)
    st.info('Column mapping and cleaning approval are planned next; this skeleton expects the sample column names.')
