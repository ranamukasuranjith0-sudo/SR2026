"""
Configuration des colonnes du fichier Excel de sortie.
Modifiez COLUMNS pour définir les colonnes souhaitées.
Chaque entrée : { "name": "Nom colonne", "description": "Ce que l'agent doit y mettre" }
"""

COLUMNS: list[dict] = [
    # ⬇ Définissez vos colonnes ici — exemples à personnaliser
    # {"name": "Date", "description": "Date du document (format JJ/MM/AAAA)"},
    # {"name": "Fournisseur", "description": "Nom du fournisseur ou de l'émetteur"},
    # {"name": "Montant HT", "description": "Montant hors taxes en euros"},
    # {"name": "Montant TTC", "description": "Montant TTC en euros"},
    # {"name": "Référence", "description": "Numéro de référence ou de facture"},
    # {"name": "Description", "description": "Description courte du document"},
]

# Chemin vers le fichier Excel de sortie
OUTPUT_EXCEL_PATH = "data/extraction.xlsx"
