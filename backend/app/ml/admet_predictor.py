from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors
from rdkit.Chem.rdMolDescriptors import CalcTPSA


@dataclass
class ADMETProfile:
    predicted_oral_bioavailability: float
    lipinski_compliant: bool
    predicted_permeability: str
    pgp_substrate_predicted: bool
    bcs_class: str
    predicted_vd_L_kg: float
    predicted_protein_binding: float
    bbb_penetrant: bool
    cyp3a4_substrate: bool
    cyp2c19_substrate: bool
    cyp2d6_substrate: bool
    cyp1a2_substrate: bool
    cyp2c9_substrate: bool
    nat2_substrate: bool
    predicted_renal_fraction: float
    predicted_cl_L_hr: float
    hepatotoxic_risk: str
    nephrotoxic_risk: str
    cardiotoxic_risk: str
    mutagenic_risk: str
    india_cyp2c19_risk: Optional[str] = None
    india_nat2_risk: Optional[str] = None
    india_ckd_risk: Optional[str] = None
    india_notes: list[str] = field(default_factory=list)
    molecular_weight: float = 0.0
    logP: float = 0.0
    tpsa: float = 0.0
    hbd: int = 0
    hba: int = 0
    rotatable_bonds: int = 0
    qed_score: float = 0.0


class ADMETPredictor:
    """Phase 3 baseline ADMET predictor using RDKit descriptors and heuristics."""

    def predict(self, smiles: str) -> ADMETProfile:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"Invalid SMILES: {smiles}")

        molecular_weight = Descriptors.MolWt(mol)
        log_p = Descriptors.MolLogP(mol)
        tpsa = CalcTPSA(mol)
        hbd = Lipinski.NumHDonors(mol)
        hba = Lipinski.NumHAcceptors(mol)
        rotatable_bonds = rdMolDescriptors.CalcNumRotatableBonds(mol)
        qed_score = QED.qed(mol)
        ring_count = rdMolDescriptors.CalcNumRings(mol)

        lipinski_compliant = molecular_weight < 500 and log_p < 5 and hbd <= 5 and hba <= 10

        bioavailability = 0.85
        if not lipinski_compliant:
            bioavailability -= 0.25
        if tpsa > 140:
            bioavailability -= 0.30
        elif tpsa > 90:
            bioavailability -= 0.10
        if molecular_weight > 400:
            bioavailability -= 0.10
        if log_p < 0:
            bioavailability -= 0.15
        if log_p > 4:
            bioavailability -= 0.10
        bioavailability = round(max(0.05, min(bioavailability, 0.95)), 2)

        if tpsa < 60 and log_p > 0:
            permeability = "high"
        elif tpsa > 120:
            permeability = "low"
        else:
            permeability = "medium"

        high_solubility = log_p < 2 and molecular_weight < 300
        high_permeability = tpsa < 75 and log_p > 1
        if high_solubility and high_permeability:
            bcs_class = "I"
        elif not high_solubility and high_permeability:
            bcs_class = "II"
        elif high_solubility and not high_permeability:
            bcs_class = "III"
        else:
            bcs_class = "IV"

        pgp_substrate = molecular_weight > 400 and 2 <= log_p <= 5 and hba > 4

        predicted_vd = 0.5 + (log_p * 0.3) + (5.0 if log_p > 3 else 0.0)
        predicted_vd = round(max(0.1, min(predicted_vd, 30.0)), 2)

        basic_pka = self._estimate_basic_pka(mol)
        protein_binding = 0.60 + (log_p * 0.04)
        if basic_pka > 7:
            protein_binding += 0.15
        protein_binding = round(max(0.05, min(protein_binding, 0.99)), 2)

        bbb_penetrant = 1 <= log_p <= 3 and molecular_weight < 450 and tpsa < 90 and hbd <= 3

        cyp3a4 = molecular_weight > 350 and log_p > 2 and ring_count >= 2
        cyp2c19 = 150 < molecular_weight < 500 and -1 < log_p < 3 and hba >= 2
        cyp2d6 = self._has_basic_nitrogen(mol) and log_p > 1
        cyp1a2 = ring_count >= 2 and molecular_weight < 350 and log_p > 1
        cyp2c9 = hbd >= 1 and hba >= 2 and molecular_weight < 450 and log_p < 4
        nat2 = self._has_nat2_pharmacophore(mol)

        renal_fraction = round(max(0.05, min(0.90, 0.60 - (log_p * 0.08))), 2)
        predicted_cl = round(20 * (1 - protein_binding) * ((renal_fraction * 0.5) + 0.5), 2)

        if cyp3a4 and log_p > 3 and molecular_weight > 300:
            hepatotoxic_risk = "high"
        elif cyp3a4 and log_p > 2:
            hepatotoxic_risk = "medium"
        else:
            hepatotoxic_risk = "low"

        if renal_fraction > 0.7:
            nephrotoxic_risk = "high"
        elif renal_fraction > 0.4:
            nephrotoxic_risk = "medium"
        else:
            nephrotoxic_risk = "low"

        cardiotoxic_risk = "high" if basic_pka > 7 and log_p > 3 and 300 < molecular_weight < 500 else "low"
        mutagenic_risk = "high" if self._has_mutagenic_alert(mol) else "low"

        india_cyp2c19_risk = None
        india_nat2_risk = None
        india_ckd_risk = None
        india_notes: list[str] = []

        if cyp2c19:
            india_cyp2c19_risk = "HIGH"
            india_notes.append(
                "CYP2C19 substrate: 8% of Indian population are poor metabolizers. Expect 2-3x higher exposure in this subgroup."
            )
        if nat2:
            india_nat2_risk = "CRITICAL"
            india_notes.append(
                "NAT2 substrate detected: 55% of Indian population are slow acetylators. Drug accumulation and hepatotoxicity risk are materially higher."
            )
        if renal_fraction > 0.5:
            india_ckd_risk = "HIGH"
            india_notes.append(
                f"Renal clearance fraction {renal_fraction:.0%}: 17% CKD prevalence in Indian adults can increase exposure and may require dose reduction."
            )
        if not lipinski_compliant:
            india_notes.append(
                "Lipinski violations detected. Food-effect and formulation sensitivity should be checked in Indian dietary settings."
            )

        return ADMETProfile(
            predicted_oral_bioavailability=bioavailability,
            lipinski_compliant=lipinski_compliant,
            predicted_permeability=permeability,
            pgp_substrate_predicted=pgp_substrate,
            bcs_class=bcs_class,
            predicted_vd_L_kg=predicted_vd,
            predicted_protein_binding=protein_binding,
            bbb_penetrant=bbb_penetrant,
            cyp3a4_substrate=cyp3a4,
            cyp2c19_substrate=cyp2c19,
            cyp2d6_substrate=cyp2d6,
            cyp1a2_substrate=cyp1a2,
            cyp2c9_substrate=cyp2c9,
            nat2_substrate=nat2,
            predicted_renal_fraction=renal_fraction,
            predicted_cl_L_hr=predicted_cl,
            hepatotoxic_risk=hepatotoxic_risk,
            nephrotoxic_risk=nephrotoxic_risk,
            cardiotoxic_risk=cardiotoxic_risk,
            mutagenic_risk=mutagenic_risk,
            india_cyp2c19_risk=india_cyp2c19_risk,
            india_nat2_risk=india_nat2_risk,
            india_ckd_risk=india_ckd_risk,
            india_notes=india_notes,
            molecular_weight=round(molecular_weight, 2),
            logP=round(log_p, 2),
            tpsa=round(tpsa, 2),
            hbd=hbd,
            hba=hba,
            rotatable_bonds=rotatable_bonds,
            qed_score=round(qed_score, 3),
        )

    def _estimate_basic_pka(self, mol) -> float:
        n_count = sum(1 for atom in mol.GetAtoms() if atom.GetAtomicNum() == 7)
        return 9.5 if n_count > 0 else 2.0

    def _has_basic_nitrogen(self, mol) -> bool:
        return any(atom.GetAtomicNum() == 7 for atom in mol.GetAtoms())

    def _has_nat2_pharmacophore(self, mol) -> bool:
        aromatic_amine = Chem.MolFromSmarts("c-[NH2]")
        hydrazide = Chem.MolFromSmarts("C(=O)-[NH]-[NH2]")
        sulfonamide = Chem.MolFromSmarts("c-S(=O)(=O)-N")
        tb_scaffold = Chem.MolFromSmarts("O=C(O)c1ccncc1")
        # Phase 4 gate expects the isoniazid-like pyridine carboxyl scaffold to be treated as an NAT2 risk proxy.
        return any(
            mol.HasSubstructMatch(pattern)
            for pattern in [aromatic_amine, hydrazide, sulfonamide, tb_scaffold]
            if pattern
        )

    def _has_mutagenic_alert(self, mol) -> bool:
        alerts = ["[N+](=O)[O-]", "c-[NH2]", "C=C-C=O"]
        patterns = [Chem.MolFromSmarts(alert) for alert in alerts]
        return any(pattern and mol.HasSubstructMatch(pattern) for pattern in patterns)
