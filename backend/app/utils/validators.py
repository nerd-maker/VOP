"""
Input validators for drug properties and SMILES strings.
SMILES validation uses RDKit. Returns canonical SMILES or raises HTTP 422.
"""
import re
from typing import Optional

from fastapi import HTTPException


def validate_smiles(smiles: Optional[str]) -> Optional[str]:
    """
    Validate a SMILES string using RDKit.
    Returns the canonical SMILES if valid, None if smiles is None/empty.
    Raises HTTP 422 if SMILES is invalid.
    """
    if smiles is None or smiles.strip() == "":
        return None

    try:
        from rdkit import Chem

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Invalid SMILES string: {smiles!r}. "
                    "Use standard SMILES notation (e.g. CC(=O)Oc1ccccc1C(=O)O for aspirin)."
                ),
            )
        # Return canonical SMILES for consistency
        return Chem.MolToSmiles(mol)
    except ImportError:
        # Fallback: basic SMILES pattern validation if RDKit is not installed
        pattern = r"^[A-Za-z0-9@+\-\[\]\(\)\\\/#=%\.\*:~]+$"
        if not re.match(pattern, smiles):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Invalid SMILES string: {smiles!r}. "
                    "Use standard SMILES notation (e.g. CC(=O)Oc1ccccc1C(=O)O for aspirin)."
                ),
            )
        return smiles  # Return as-is without canonicalization


def extract_properties_from_smiles(smiles: Optional[str]) -> dict:
    """
    Auto-extract molecular properties from SMILES if not provided by user.
    Returns dict with 'molecular_weight' and 'logP' keys if extractable.
    """
    if smiles is None:
        return {}
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors

        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return {}
        return {
            "molecular_weight": round(Descriptors.MolWt(mol), 2),
            "logP": round(Descriptors.MolLogP(mol), 2),
        }
    except ImportError:
        return {}


def validate_molecular_weight(mw: float) -> bool:
    """Validate molecular weight is within reasonable drug range (50–2000 g/mol)."""
    return 50.0 <= mw <= 2000.0


def validate_logP(logP: float) -> bool:
    """Validate logP is within typical drug range (-5 to 10)."""
    return -5.0 <= logP <= 10.0


def validate_protein_binding(pb: float) -> bool:
    """Validate protein binding percentage (0–100%)."""
    return 0.0 <= pb <= 100.0


def validate_dose(dose_mg: float) -> bool:
    """Validate dose in mg (must be positive, max 5000 mg)."""
    return 0 < dose_mg <= 5000


VALID_SPECIES = {"rat_wistar", "rabbit_nzw", "human_indian", "human_western"}
VALID_ADMIN_ROUTES = {"oral", "iv", "im", "transdermal", "inhalation"}
VALID_DRUG_CLASSES = {"TB Drug", "Antidiabetic", "Cardiovascular", "Antibiotic", "CNS", "Other"}


def validate_species(species: str) -> bool:
    """Validate species string against allowed values."""
    return species in VALID_SPECIES


def validate_admin_route(route: str) -> bool:
    """Validate administration route against allowed values."""
    return route in VALID_ADMIN_ROUTES
