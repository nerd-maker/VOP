from app.services.bridging_service import WesternPKInput, WesternToIndianBridgingService


def test_bridging_report_for_cyp2c19_contains_indigen_and_positive_auc_delta():
    service = WesternToIndianBridgingService()
    report = service.generate_report(
        WesternPKInput(
            drug_name="Demo CYP2C19 Drug",
            drug_version_id="dv-1",
            western_Cmax_ug_mL=3.1,
            western_AUC_ug_hr_mL=29.4,
            western_T_half_hr=4.8,
            western_CL_L_hr=5.1,
            western_Vd_L=46.0,
        ),
        {"cyp2c19_substrate": True, "renal_fraction": 0.2},
        {
            "cyp2c19_pm_freq": 0.08,
            "cyp3a5_expressor_freq": 0.55,
            "nat2_slow_acetylator_freq": 0.55,
            "mean_gfr_mL_min": 95.4,
        },
    )

    assert report.AUC_delta_pct > 0
    assert "IndiGen" in report.cdsco_bridging_statement
    assert "CYP2C19" in report.cdsco_bridging_statement

