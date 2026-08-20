# gprMax Installation
Open the Command Prompt with administrative privileges and navigate to the following directory.
D:\Edvard_Gadderus\

run the following command
D:\Edvard_Gadderus>conda update conda
D:\Edvard_Gadderus>conda install git
D:\Edvard_Gadderus>git clone https://github.com/gprMax/gprMax.git
D:\Edvard_Gadderus>cd gprMax
D:\Edvard_Gadderus>conda env create -f conda_env.yml(if you face anyproblem here, use replace conda_env.yml with the provide conda_env.yml)	
D:\Edvard_Gadderus>conda activate gprMax
(gprMax) D:\Edvard_Gadderus\gprMax>python setup.py build
(gprMax) D:\Edvard_Gadderus\gprMax>python setup.py install

Run the sample cylinder_Ascan_2D.in file provided with gprMax to verify that the installation was performed correctly.
(gprMax) D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/cylinder_Ascan_2D.in
The simulation will start and may take a while to finish. Then you can view the simulation results (in the .out file) with the following command.
(gprMax) D:\Edvard_Gadderus\gprMax>python -m tools.plot_Ascan user_models/cylinder_Ascan_2D.out
Some plot window will popout.

Good news — you have successfully installed gprMax.

copy all the provided folder on this location
D:\Edvard_Gadderus\gprMax\user_models\

so you folder structure will be like this
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_0
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_1
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_2
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_3
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_4
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_5
D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_6

# For phase 6
To run the simulation, …
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_6/vivaldi_v3_phase6_absorber_sweep.in -n 5
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_6/vivaldi_v3_phase6_reflector_and_final.in -n 3

To analyse the simulation output, run the following file. It will save the results in the same directory in PNG format.
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_6\analyze_phase6.py"

# For phase 5
To run the simulation, …
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/vivaldi_v3_phase5_spacing_sweep.in -n 5 
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/vivaldi_v3_phase5_isolation_wall.in -n 10

To analyse the simulation output, run the following file. It will save the results in the same directory in PNG format.
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_5\analyze_phase5_spacing_coupling.py"

# For phase 4
To run the simulation, …
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_4/vivaldi_v3_phase4_bscan.in -n 46

or run in parts
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_4/vivaldi_v3_phase4_bscan_1To10.in -n 10
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_4/vivaldi_v3_phase4_bscan_11To20.in -n 10
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_4/vivaldi_v3_phase4_bscan_21To30.in -n 10
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_4/vivaldi_v3_phase4_bscan_31To40.in -n 10
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_4/vivaldi_v3_phase4_bscan_41To46.in -n 6

To analyse the simulation output, run the following file. It will save the results in the same directory in PNG format.
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_4\analyze_phase4_bscan.py"

# For phase 3
To run the simulation, …
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_3/vivaldi_v3_phase3_dualpol_array.in -n 4

To analyse the simulation output, run the following file. It will save the results in the same directory in PNG format.
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_3\analyze_phase3_dualpol.py"

# For phase 2
To run the simulation, …
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case1_dry_sand.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case2_moist_soil.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case3_wet_clay.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case4_water.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case4_water_dl_0p5mm.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case6_moist_soil_debye.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case7_water_debye.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case7_water_debye_dl_0p5mm.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_2/vivaldi_v3_phase2_case8_rough_interface_peplinski.in

To analyse the simulation output, run the following file. It will save the results in the same directory in PNG format.
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_2\analyze_phase2_comparison.py"
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_2\plot_excitation_pulse.py"

# For phase 1
To run the simulation, …
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_1/vivaldi_v3_final.in
D:\Edvard_Gadderus\gprMax>python -m gprMax user_models/gpr_vivladi_phase_1/gprMax vivaldi_v3_final_pml_20.in

To analyse the simulation output, run the following file. It will save the results in the same directory in PNG format.
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_1\plot_vivaldi_v3_final_params.py
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_1\plot_vivaldi_v3_final_pattern.py
python "D:\Edvard_Gadderus\gprMax\user_models\gpr_vivladi_phase_1\plot_excitation_pulse.py