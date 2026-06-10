"""
Tools for extracting data from PDF and Excel files, then writing to an output Excel.
"""
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

# ── Lazy imports ──────────────────────────────────────────────────────────────

def _pdfplumber():
    import pdfplumber
    return pdfplumber

def _openpyxl():
    import openpyxl
    return openpyxl

def _pandas():
    import pandas as pd
    return pd


# ── PDF extraction ────────────────────────────────────────────────────────────

def extract_pdf(file_path: str) -> str:
    """Extract all text and tables from a PDF file."""
    pdfplumber = _pdfplumber()
    try:
        results = []
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text() or ""
                tables = page.extract_tables()
                results.append(f"=== Page {i} ===")
                if text.strip():
                    results.append(text.strip())
                for j, table in enumerate(tables, 1):
                    results.append(f"--- Tableau {j} ---")
                    for row in table:
                        cleaned = [str(c or "").strip() for c in row]
                        results.append(" | ".join(cleaned))
        content = "\n".join(results)
        return content if content.strip() else "Aucun contenu extrait du PDF."
    except Exception as e:
        logger.error("PDF extraction error: %s", e)
        return f"Erreur lors de la lecture du PDF : {e}"


# ── Excel extraction ──────────────────────────────────────────────────────────

def extract_excel(file_path: str) -> str:
    """Extract all sheets and data from an Excel file."""
    pd = _pandas()
    try:
        xl = pd.ExcelFile(file_path)
        results = []
        for sheet in xl.sheet_names:
            df = xl.parse(sheet)
            results.append(f"=== Feuille : {sheet} ===")
            results.append(df.to_string(index=False))
        return "\n\n".join(results) if results else "Aucun contenu dans le fichier Excel."
    except Exception as e:
        logger.error("Excel extraction error: %s", e)
        return f"Erreur lors de la lecture du fichier Excel : {e}"


# ── Excel writer ──────────────────────────────────────────────────────────────

def write_to_excel(rows: list[dict]) -> str:
    """
    Append rows to the output Excel file.
    rows: list of dicts mapping column names to values.
    Returns the path of the updated file.
    """
    from config.columns import COLUMNS, OUTPUT_EXCEL_PATH

    if not COLUMNS:
        return (
            "❌ Aucune colonne configurée. "
            "Veuillez définir COLUMNS dans config/columns.py avant d'utiliser cet outil."
        )

    openpyxl = _openpyxl()
    output_path = Path(OUTPUT_EXCEL_PATH)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    col_names = [c["name"] for c in COLUMNS]

    if output_path.exists():
        wb = openpyxl.load_workbook(output_path)
        ws = wb.active
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Extractions"
        ws.append(col_names)

    for row_data in rows:
        row = [row_data.get(col, "") for col in col_names]
        ws.append(row)

    wb.save(output_path)
    return f"✅ {len(rows)} ligne(s) ajoutée(s) dans {output_path} ({ws.max_row - 1} total)."


def get_excel_status() -> str:
    """Return the current content of the output Excel as a text summary."""
    from config.columns import OUTPUT_EXCEL_PATH

    output_path = Path(OUTPUT_EXCEL_PATH)
    if not output_path.exists():
        return "Le fichier de sortie n'existe pas encore."

    pd = _pandas()
    try:
        df = pd.read_excel(output_path)
        return f"Fichier : {output_path}\nLignes : {len(df)}\n\n{df.to_string(index=False)}"
    except Exception as e:
        return f"Erreur lors de la lecture du fichier de sortie : {e}"


# ── Tool definitions ──────────────────────────────────────────────────────────

EXTRACT_PDF_TOOL = {
    "name": "extract_pdf",
    "description": (
        "Extrait le texte et les tableaux d'un fichier PDF. "
        "Utilise cet outil quand l'utilisateur envoie un PDF à traiter."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "Chemin local vers le fichier PDF.",
            }
        },
        "required": ["file_path"],
    },
}

EXTRACT_EXCEL_TOOL = {
    "name": "extract_excel",
    "description": (
        "Lit et extrait les données d'un fichier Excel (.xlsx ou .xls). "
        "Utilise cet outil quand l'utilisateur envoie un fichier Excel source à traiter."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "Chemin local vers le fichier Excel.",
            }
        },
        "required": ["file_path"],
    },
}

WRITE_TO_EXCEL_TOOL = {
    "name": "write_to_excel",
    "description": (
        "Écrit des données structurées dans le fichier Excel de sortie. "
        "Après avoir extrait et analysé les informations d'un document, "
        "utilise cet outil pour saisir les données dans les colonnes configurées."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "rows": {
                "type": "array",
                "description": "Liste de lignes à ajouter. Chaque ligne est un objet dont les clés sont les noms de colonnes.",
                "items": {
                    "type": "object",
                    "description": "Un enregistrement avec les valeurs pour chaque colonne.",
                },
            }
        },
        "required": ["rows"],
    },
}

GET_EXCEL_STATUS_TOOL = {
    "name": "get_excel_status",
    "description": (
        "Affiche le contenu actuel du fichier Excel de sortie. "
        "Utilise cet outil quand l'utilisateur veut voir les données déjà saisies."
    ),
    "input_schema": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}
