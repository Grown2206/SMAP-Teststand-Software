import pandas as pd
from sqlalchemy.orm import Session
from backend.database import models

def get_cycle_data_as_dataframe(db: Session, test_run_id: int) -> pd.DataFrame:
    """
    Lädt alle Zyklusdaten für einen bestimmten Testlauf und gibt sie als DataFrame zurück.
    Wird hauptsächlich für Berichte verwendet.
    """
    query = db.query(models.TestCycleData).filter(models.TestCycleData.test_run_id == test_run_id).order_by(models.TestCycleData.id)
    df = pd.read_sql(query.statement, db.bind)
    return df

def get_last_n_cycles_as_dataframe(db: Session, test_run_id: int, n: int) -> pd.DataFrame:
    """
    Lädt die letzten 'n' Zyklusdatenpunkte für einen Testlauf.
    Dies ist eine effiziente Methode für die Live-Anomalieerkennung.
    """
    query = db.query(models.TestCycleData)\
        .filter(models.TestCycleData.test_run_id == test_run_id)\
        .order_by(models.TestCycleData.id.desc())\
        .limit(n)
    
    df = pd.read_sql(query.statement, db.bind)
    
    # Die Abfrage liefert die Daten in absteigender Reihenfolge (neueste zuerst).
    # Für statistische Berechnungen (z.B. gleitender Mittelwert) müssen wir sie umkehren.
    if not df.empty:
        return df.iloc[::-1].reset_index(drop=True)
    return df
