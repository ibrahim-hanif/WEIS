#%%[markdown]
#
# PURPOSE: Tower optimization for all 4 MADE4WIND turbine design
#
# TODO:
# 1. 

#%%
import os
from weis import weis_main
from wisdem.inputs.validation import load_yaml

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import openmdao.api as om

from Drive4Wind.post_processing.color_schemes import plot_rcParams_update, loc_clr_scheme_m4w, read_color_scheme
clrs_m4w = read_color_scheme( loc_clr_scheme_m4w )

#%%
TEST_RUN = False # will reduce the # and duration of simulations

flag_GBO = False # if to perform gradient-based optimization

wt_optim = False # True = optimized / False = basecase

#%%
# MADE4WIND designs

designs = [
    "UN-basecase",      # 0
    "UN-optimized",     # 1

    "CA-basecase",      # 2
    "CA-optimized"      # 3
]

analyse_design = designs[ 1 ] # NOTE: USER DEFINED

print(f"Analysing turbine: {analyse_design}")

#%%
## File management
run_dir = os.path.dirname( os.path.abspath(__file__) )

# -- geometry

ref_yaml = os.path.join(
    run_dir, "..", "M4W_01_base_case_UN_TLPwamit",
    "M4W-" + analyse_design + ".yaml"
)
ref_yaml_fname = "ref"

optim_yaml_folder = "outputs/" + analyse_design
optim_yaml_fname = "optim"
optim_yaml = os.path.join(
    optim_yaml_folder, optim_yaml_fname + ".yaml"
)

if wt_optim: geo_input = optim_yaml
else: geo_input = ref_yaml

fname_wt_input = os.path.join(run_dir, geo_input)

# -- modelling
if "UN" in analyse_design:
    str_modelOpts = os.path.join(
        run_dir, "..", "M4W_MODEL_OPTS-UN.yaml"
    )
    
elif "CA" in analyse_design:
    str_modelOpts = os.path.join(
        run_dir, "..", "M4W_MODEL_OPTS-CA.yaml"
    )

fname_modeling_options = os.path.join(run_dir, str_modelOpts)

# -- analysis
if flag_GBO:
    fname_analysis_options = os.path.join(run_dir, "analysisOpt.yaml")
    print(f" ... running optimization ('{optim_yaml_fname}') ... ")
else:
    fname_analysis_options = os.path.join(run_dir, "analysisNOopt.yaml")
    print(f" ... running analysis ('{ref_yaml_fname}') ... ")

# overrides
# -- all designs
all_designs_data_csv = pd.read_csv(
    os.path.join(
        run_dir, "..", "M4W_00_learn_raft","TLP_Acciona",
        "M4W-WT-designs-data.csv"
    ),
)
this_design_data_dict = dict(
    zip(
        all_designs_data_csv["data"],
        all_designs_data_csv[analyse_design]
    )
)

# -- analysis
override_analysis = {}
override_analysis["general"] = {}
override_analysis["general"]["folder_output"] = optim_yaml_folder
if flag_GBO:
    override_analysis["general"]["fname_output"] = optim_yaml_fname
else:
    override_analysis["general"]["fname_output"] = ref_yaml_fname

# -- modeling
override_modeling = {}
override_modeling["General"] = {}
override_modeling["General"]["potential_flow_modeling"] = {}
override_modeling["General"]["potential_flow_modeling"]["bem_file_base"] = this_design_data_dict["raft_platform_hydroPath"]

override_modeling["WISDEM"] = {}
override_modeling["WISDEM"]["DriveSE"] = {}
own_hub_loads = override_modeling["WISDEM"]["DriveSE"][
    "own_hub_loads"] = True

# override_modeling["DLC_driver"] = {}
# DLCs = override_modeling["DLC_driver"]["DLCs"] = [{}]
# DLCs[0] = {
#     "DLC": "6.1",
#     "n_seeds": 1,
#     "wind_speed": [50.0],
#     "analysis_time": 1.,
#     "transient_time": 0.,
# }

# -- geometry
extr_loads_df = pd.read_csv(
    this_design_data_dict["extreme_loads_path"]
)
F_aero_hub = np.array(
        extr_loads_df["Characteristic_Load"][:3]
    ).reshape(3,1)
M_aero_hub = np.array(
        extr_loads_df["Characteristic_Load"][3:]
    ).reshape(3,1)

override_geometry = {}
if own_hub_loads:
    # F
    if "optimized" not in analyse_design:
        override_geometry["drivese.F_aero_hub"] = F_aero_hub
    else: # TODO: better work around inshaAllah
        override_geometry["drivese.F_aero_hub"] = override_geometry[
            'wisdem.wt.wt_rna.drivese.lss.F_aero_hub'] = F_aero_hub
    # M
    if "optimized" not in analyse_design:
        override_geometry["drivese.M_aero_hub"] = M_aero_hub
    else:
        override_geometry["drivese.M_aero_hub"] = override_geometry[
            'wisdem.wt.wt_rna.drivese.lss.M_aero_hub'] = M_aero_hub

#%%
# run WEIS
wt_opt, modeling_options, opt_options = weis_main(
    fname_wt_input, 
    fname_modeling_options, 
    fname_analysis_options,
    geometry_override=override_geometry,
    analysis_override=override_analysis,
    modeling_override=override_modeling,
    test_run=TEST_RUN
)

# %%[markdown]
# # Post-process
#%%
# directories
folder_results = override_analysis["general"]["folder_output"]
fname_results = override_analysis["general"]["fname_output"]
csv_name = fname_results + ".csv"
csv_file = os.path.join( run_dir, folder_results, csv_name )

# N2
loc_n2 = os.path.join(
    os.path.join(run_dir,folder_results), "n2.html")
om.n2(wt_opt, outfile=loc_n2, show_browser=True);

# plt.rcParams.update( plot_rcParams_update )
linewidth = 3
params_plot_rc = {
        "font.size": 24,
        "axes.labelsize": 24,
        "legend.fontsize": 24, # 16 for pdf of `var_with_iter` plot
        "lines.linewidth": linewidth,
        "lines.markersize": 10, #linewidth*3,
    }
plt.rcParams.update( params_plot_rc )

#%%
# Drivetrain utilities
from Drive4Wind.utilities.utilities_drivetrain import plot_drivetrain_constraints

lst_DTconstrs = [
    "constr_lss_vonmises", "constr_bedplate_vonmises",
    "constr_shaft_deflection", "constr_shaft_angle",
    "constr_mb1_defl", "constr_mb2_defl",
    "constr_stator_deflection", "constr_stator_angle"]
fig_DTconstrs, ax_DTconstrs = plot_drivetrain_constraints(
    csv_file,lst_constrs=lst_DTconstrs,flag_WTnamespace=True)

# save
if 0: #flag_save_plots:
    str_extn = ".png"

    path_plot_dt_constr = os.path.join(
        run_dir, folder_results, fname_results + "_DT_constrs" + str_extn )
    fig_DTconstrs.savefig(
        path_plot_dt_constr,
        bbox_inches="tight",
        dpi=300
    )

# fig_DTconstrs

#%%
# Tower constraints
from Drive4Wind.utilities.plot_tower_data import plot_tower_constraints_stress_utils

fig_TowerConstrs, ax = plot_tower_constraints_stress_utils(
    csv_file,
    figsize=(5.0,10.0),
    colors=["tab:blue","tab:green","tab:red"]
)

if 0: #flag_save_plots: 
    str_extn = ".png"

    path_plot_tower_constr = os.path.join(
            run_dir, folder_results, fname_results + "_tower_constrs" + str_extn )
    fig_TowerConstrs.savefig(
        path_plot_tower_constr,
        bbox_inches="tight",
        dpi=300
    )

# fig_TowerConstrs

# %%
# Tower geometry
from Drive4Wind.utilities.plot_tower_data import plot_tower_geo_comparison


fig_TowerGeo, ax_TowerGeo = plot_tower_geo_comparison(
    optim_yaml,
    ref_yaml,
    m4w_label="Optimized", iea_label="Basecase",
    # colors= clrs_compr_tower
)

fig_TowerGeo.set_size_inches([13,8])
# 
for iplot in range(2):
    for iline in range(3):
        ax_TowerGeo[ iplot ].lines[ iline ].set_linewidth( linewidth )
        if iline != 0: ax_TowerGeo[ iplot ].lines[ iline ].set_marker(".")
        if iline == 1: ax_TowerGeo[ iplot ].lines[ iline ].set_linestyle("--")
#
ax_TowerGeo[0].legend()
# ax_TowerGeo[0].legend_.set_bbox_to_anchor( legend_anchor_box )
#
ax_TowerGeo[0].set_ylabel("Height along tower [m]")

if 0: #flag_save_plots: 
    str_extn = ".png"

    path_plot_tower_geo = os.path.join(
        run_dir, folder_results, fname_results + "_tower_geo" + str_extn )
    fig_TowerGeo.savefig(
        path_plot_tower_geo,
        bbox_inches="tight",
        dpi=300
    )

# fig_TowerGeo

# %%[markdown]
# ## Compare all tower designs: geometries, mass, bending frequencies
#%%

from pathlib import Path
from Drive4Wind.utilities.plot_tower_data import (
    parse_bowt_data_from_yaml,
)
from wisdem.commonse.fileIO import var_df2dict

def compare_tower_geometries_and_summarize(
    ref_yaml,
    ref_csv="ref.csv",
    designs=None,
    working_dir=None,
):
    """
    Compare IEA15MW reference and optimized tower geometries,
    tower mass, and bending frequencies.

    Geometry:
        - Uses IEA15MW reference z-coordinates for all designs.
        - Diameter [m]
        - Thickness [mm]

    Structural properties:
        - Tower mass [kg]
        - Bending frequencies (FA, SS) [Hz]

    Returns
    -------
    df_geometry : pandas.DataFrame
        Comparative tower geometry table.

    df_summary : pandas.DataFrame
        Tower mass and bending frequency summary.
    """
    import ast

    if designs is None:
        designs = [
            "UN-basecase",
            "UN-optimized",
            "CA-basecase",
            "CA-optimized",
        ]

    if working_dir is None:
        working_dir = Path.cwd()
    else:
        working_dir = Path(working_dir)

    # --------------------------------------------------
    # Helper: extract values from CSV
    # --------------------------------------------------
    def get_csv_value(df, variable):
        """
        Extract a variable from either:
        - a CSV row indexed by variable name, or
        - a CSV column named after the variable.
        """
        dct = var_df2dict(df)
        value = dct[variable]

        if isinstance(value, str):
            try:
                value = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                value = float(value)

        return np.asarray(value, dtype=float).squeeze()

    # --------------------------------------------------
    # Reference IEA15MW geometry
    # --------------------------------------------------
    z_ref, d_ref, t_ref = parse_bowt_data_from_yaml(
        ref_yaml,
        towerORmonopile="tower",
    )

    z_ref = np.asarray(z_ref)

    geometries = {
        "IEA15MW": {
            "Diameter [m]": d_ref,
            "Thickness [mm]": t_ref,
        }
    }

    # --------------------------------------------------
    # Reference CSV
    # --------------------------------------------------
    ref_csv = Path(ref_csv)

    if not ref_csv.is_absolute():
        ref_csv = working_dir / ref_csv

    if not ref_csv.is_file():
        raise FileNotFoundError(f"Could not find {ref_csv}")

    df_ref_csv = pd.read_csv(ref_csv)#, index_col=0)

    summary = {}

    mass = get_csv_value(df_ref_csv, "towerse.tower_mass")
    f1 = get_csv_value(df_ref_csv, "floatingse.f1")
    f2 = get_csv_value(df_ref_csv, "floatingse.f2")

    summary["IEA15MW"] = {
        "Tower mass [kg]": float(mass),
        "Bending frequencies (FA, SS) [Hz]": (float(f1), float(f2)),
    }

    # --------------------------------------------------
    # Parse optimized designs
    # --------------------------------------------------
    for design in designs:

        design_folder = working_dir / "outputs" / design

        yaml_file = design_folder / "optim.yaml"
        csv_file = design_folder / "optim.csv"

        if not yaml_file.is_file():
            raise FileNotFoundError(f"Could not find {yaml_file}")

        if not csv_file.is_file():
            raise FileNotFoundError(f"Could not find {csv_file}")

        # Geometry
        z, d, t = parse_bowt_data_from_yaml(
            str(yaml_file),
            towerORmonopile="tower",
        )

        # Ensure geometry arrays have the same number of nodes
        if len(d) != len(z_ref) or len(t) != len(z_ref):
            raise ValueError(
                f"{design}: geometry array lengths do not match "
                f"the IEA15MW reference ({len(z_ref)} nodes)."
            )

        # Verify that the node heights correspond TODO
        # if not np.allclose(z, z_ref):
        #     raise ValueError(
        #         f"{design}: node heights differ from the IEA15MW reference."
        #     )

        geometries[design] = {
            "Diameter [m]": d,
            "Thickness [mm]": t,
        }

        # Structural properties
        df_csv = pd.read_csv(csv_file)#, index_col=0)

        mass = get_csv_value(df_csv, "towerse.tower_mass")
        f1 = get_csv_value(df_csv, "floatingse.f1")
        f2 = get_csv_value(df_csv, "floatingse.f2")

        summary[design] = {
            "Tower mass [kg]": float(mass),
            "Bending frequencies (FA, SS) [Hz]": (
                float(f1), float(f2)
            ),
        }

    # --------------------------------------------------
    # Geometry DataFrame
    # --------------------------------------------------
    data = {
        ("Height [m]", ""): z_ref,
    }

    for design, geometry in geometries.items():
        data[(design, "Diameter [m]")] = geometry["Diameter [m]"]
        data[(design, "Thickness [mm]")] = geometry["Thickness [mm]"]

    df_geometry = pd.DataFrame(data)
    df_geometry.columns = pd.MultiIndex.from_tuples(
        df_geometry.columns
    )

    # --------------------------------------------------
    # Structural summary DataFrame
    # --------------------------------------------------
    df_summary = pd.DataFrame.from_dict(
        summary,
        orient="index",
    )

    df_summary.index.name = "Design"

    return df_geometry, df_summary

# %%

ref_csv = f"outputs/{designs[0]}/ref.csv"

df_tower_geometry, df_tower_summary = compare_tower_geometries_and_summarize(
    ref_yaml=ref_yaml,
    ref_csv=ref_csv,
    designs=designs,
    working_dir=run_dir,
)

#%%
# post process

print("\nTOWER GEOMETRY")
print(df_tower_geometry.to_string(index=False))

print("\nTOWER STRUCTURAL PROPERTIES")
print(df_tower_summary.to_string())

loc_compr_tower_xlsx = "outputs/tower_comparison.xlsx"

# save
if 0:
    with pd.ExcelWriter(loc_compr_tower_xlsx) as writer:
        df_tower_geometry.to_excel(
            writer,
            sheet_name="Tower Geometry",
            index=True, # NOTE: Not yet implemented: writing to Excel with MultiIndex columns and no index ('index'=False).
        )

        df_tower_summary.to_excel(
            writer,
            sheet_name="Tower Properties",
        )
# %%
