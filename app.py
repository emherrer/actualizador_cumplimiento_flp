import streamlit as st
import pandas as pd
from unidecode import unidecode

st.title("📊 Actualizador de Archivo Cumplimiento FLP")

dash_file = st.file_uploader("Subir Archivo Dashboard", type=["xlsx"])
flp_file = st.file_uploader("Subir Archivo FLP", type=["xlsx"])

if dash_file and flp_file:
    
    st.info("Procesando archivos...")
    
    # ---------------------------
    # Leer archivos Excel
    # ---------------------------
    dash_df = pd.read_excel(dash_file)
    flp_df = pd.read_excel(flp_file, skiprows=1)
    
    # ---------------------------
    # Normalizar texto de columnas clave
    # ---------------------------
    dash_df["nombre_norm"] = dash_df["Nombre Empleado"].str.lower().str.strip().map(unidecode)

    flp_df["nombre_norm"] = flp_df["Nombre"].str.lower().str.strip().map(unidecode)
    flp_df["apellido_norm"] = flp_df["Apellido"].str.lower().str.strip().map(unidecode)
    flp_df["usuario_norm"] = flp_df["ID de la Usuario"].str.lower().str.strip().map(unidecode)

    # -----------------------------------
    # Construcción de nombre_final (FLP)
    # -----------------------------------
    def construir_nombre_estandar(row):
        nombre = row["nombre_norm"]
        apellido = row["apellido_norm"]
        
        partes = nombre.split()
        nombre1 = partes[0] if partes else ""
        
        if nombre1 and apellido:
            return f"{apellido} {nombre1}"
        
        return apellido


    flp_df["nombre_final"] = flp_df.apply(construir_nombre_estandar, axis=1)

    # -----------------------------------
    # Validacion de nombre_final (FLP)
    # -----------------------------------
    flp_df["n_tokens"] = flp_df["nombre_final"].map(lambda x: len(x.split()))

    # ----------------------------------------
    # Construcción de nombre_final (DASHBOARD)
    # ----------------------------------------
    PREPOSICIONES = {"de"} # de guevera

    def clave_dashboard_avanzado(nombre):
        partes = nombre.split()
        
        if len(partes) < 2:
            return nombre
        
        nombre1 = partes[0]
        
        # detectar apellido compuesto
        if partes[-2] in PREPOSICIONES and len(partes) >= 3:
            apellido1 = partes[-4] 
        else:
            apellido1 = partes[-2]
        
        return f"{apellido1} {nombre1}"

    dash_df["nombre_final"] = dash_df["nombre_norm"].map(clave_dashboard_avanzado)

    # -----------------------------------
    # Validacion de nombre_final (DASHBOARD)
    # -----------------------------------
    dash_df["n_tokens"] = dash_df["nombre_final"].map(lambda x: len(x.split()))

    # ---------------------------------------
    # Agregacion de Metricas: evita duplicados
    # ---------------------------------------
    lst_flp =["usuario_norm", "Nombre", "Apellido", "ACN", "CTP", "OVCC"]
    lst_dash= ["Nombre Empleado", "ACN / META", "CTP / META", "OVCC / META"]

    flp_grouped = flp_df.groupby("nombre_final")[lst_flp].sum().reset_index()
    dash_grouped = dash_df.groupby("nombre_final")[lst_dash].sum().reset_index()

    #Validacion FLP
    duplicados_flp = sum(flp_grouped["nombre_final"].value_counts()>1)

    #Validacion DASHBOARD
    duplicados_dash = sum(dash_grouped["nombre_final"].value_counts()>1)

    # -----------------------
    # Merge FLP y DASHBOARD
    # ----------------------
    df_final = dash_grouped.merge(flp_grouped, on="nombre_final", 
                                how="left", suffixes=("_dash", "_flp"))

    df_final["apellido"] = df_final["nombre_final"].map(lambda x: x.split()[0])
    df_final["nombre"] = df_final["nombre_final"].map(lambda x: x.split()[1])

    # -------------------------
    # Actualizar Columnas META
    # ------------------------
    def actualizar_meta(valor, nuevo):
        try:
            _, meta = str(valor).split('/')
            nuevo = int(nuevo) if pd.notna(nuevo) else 0
            return f"{nuevo}/{meta}"
        except:
            return valor
        

    df_final["ACN / CORR"] = df_final.apply(
        lambda x: actualizar_meta(x["ACN / META"], x["ACN"]),
        axis=1
    )

    df_final["CTP / CORR"] = df_final.apply(
        lambda x: actualizar_meta(x["CTP / META"], x["CTP"]),
        axis=1
    )

    df_final["OVCC / CORR"] = df_final.apply(
        lambda x: actualizar_meta(x["OVCC / META"], x["OVCC"]),
        axis=1
    )
    
    # Descargar
    output = "dashboard_actualizado.xlsx"
    df_final.to_excel(output, index=False)

    with open(output, "rb") as f:
        st.download_button("⬇ Descargar resultado", f, file_name=output)

    st.success("Proceso completado")