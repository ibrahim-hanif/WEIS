#%%[markdown]
#
# PURPOSE: test `windIO` MADE4WIND turbines based on first `raft` models
#
# TODO:
# 1. DONE: how to incl point_inertia (as in raft yaml)
# 2. DONE: final weis geo yaml matching raft
# 3. TODO: DLCs in the modeling options

#%%
import os
from weis import weis_main
from wisdem.inputs.validation import load_yaml

import matplotlib.pyplot as plt
import pandas as pd

from Drive4Wind.post_processing.color_schemes import plot_rcParams_update, loc_clr_scheme_m4w, read_color_scheme
clrs_m4w = read_color_scheme( loc_clr_scheme_m4w )

#%%
# TEST_RUN will reduce the number and duration of simulations
TEST_RUN = False

flag_GBO = False

wt_m4w = False # NOTE: NOT USED; turbine to analyse: True = m4w / False = iea15mw

#%%
# MADE4WIND designs

designs = [
    "UN-basecase",      # 0
    "UN-optimized",     # 1

    "CA-basecase",      # 2
    "CA-optimized"      # 3
]

analyse_design = designs[ 0 ] # NOTE: USER DEFINED

windio_yaml = "M4W-" + analyse_design + ".yaml"

print(f"Analysing turbine: {analyse_design}")

#%%
## File management
run_dir = os.path.dirname( os.path.abspath(__file__) )
# -- geometry
if wt_m4w:
    geo_input = "geometryOpt.yaml"
else:
    geo_input = windio_yaml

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
else:
    fname_analysis_options = os.path.join(run_dir, "analysisNOopt.yaml")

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
override_analysis["general"]["folder_output"] = "outputs/" + analyse_design

# -- modeling
override_modeling = {}
override_modeling["General"] = {}
override_modeling["General"]["potential_flow_modeling"] = {}
override_modeling["General"]["potential_flow_modeling"]["bem_file_base"] = this_design_data_dict["raft_platform_hydroPath"]

#%%
# run WEIS
wt_opt, modeling_options, opt_options = weis_main(
    fname_wt_input, 
    fname_modeling_options, 
    fname_analysis_options,
    analysis_override=override_analysis,
    modeling_override=override_modeling,
    test_run=TEST_RUN
)

# %%[markdown]
# # Post-process
#%%
# directories
folder_results = opt_options["general"]["folder_output"]
csv_name = opt_options["general"]["fname_output"] + ".csv"
csv_file = os.path.join( run_dir, folder_results, csv_name )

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
if False: #flag_save_plots:
    path_plot_dt_constr = os.path.join(
        run_dir, folder_results, "iea15_DT_constrs.pdf" )
    fig_DTconstrs.savefig( path_plot_dt_constr )

# fig_DTconstrs

#%%
# Tower constraints
from Drive4Wind.utilities.plot_tower_data import plot_tower_constraints_stress_utils

fig_TowerConstrs, ax = plot_tower_constraints_stress_utils(
    csv_file,
    figsize=(5.0,10.0),
    colors=["tab:blue","tab:green","tab:red"]
)

if False: #flag_save_plots: 
    path_plot_tower_constr = os.path.join(
            run_dir, folder_results, "iea15_tower_constrs.pdf" )
    fig_TowerConstrs.savefig(
        path_plot_tower_constr,
        bbox_inches="tight",
        dpi=300
    )

# fig_TowerConstrs

# %%
