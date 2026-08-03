# =============================================================================
# ADS DATASETS RESULTS EXTRACTION TOOL
# =============================================================================
#
# Author:
#     Max Anacleto Vasconcelos
#
# Purpose:
#     Extract Noise Figure (NF) and Gain statistics from ADS dataset (*.ds)
#     files and generate a pivoted summary report in CSV format.
#
# Description:
#     This script:
#
#     1. Initializes the ADS Python environment if required.
#     2. Opens all ADS datasets found in the specified input directory.
#     3. Detects the available simulation sweep:
#            - Sweep6.SP1.SP
#            - Sweep2.SP1.SP
#     4. Extracts simulation state information from:
#            aele_0.SP1
#     5. Maps the state index to the corresponding RF band.
#     6. Selects the appropriate:
#            - RX frequency range
#            - Noise Figure port
#            - Gain port pair
#     7. Splits each simulation into individual sweep points.
#     8. Calculates, for each sweep point:
#            - NF Minimum
#            - NF Average
#            - NF Maximum
#            - Gain Minimum
#            - Gain Average
#            - Gain Maximum
#     9. Determines swept-variable characteristics:
#            - Minimum value
#            - Maximum value
#            - Sweep step size
#    10. Generates a pivoted summary table and exports it to CSV.
#
# Inputs:
#     --input
#         Directory containing ADS *.ds datasets.
#
#     --output
#         Output CSV report path.
#
# Output:
#     Pivoted CSV report containing:
#
#         Dataset information
#         RF band
#         Swept variable
#         Sweep range information
#         NF statistics
#         Gain statistics
#
# Notes:
#     - Only datasets containing Sweep6.SP1.SP or Sweep2.SP1.SP are processed.
#     - Empty datasets are automatically skipped.
#     - Datasets with unsupported state mappings are skipped.
#     - Gain is reported in dB.
#     - NF values are rounded to 2 decimal places.
#     - Gain values are rounded to 1 decimal place.
#
# Dependencies:
#     - Keysight ADS Python API
#     - NumPy
#     - Pandas
#
# Example:
#     python REX.py \
#         --input /path/to/datasets \
#         --output summary.csv
#
# Revision History:
#     2026-08-03
#         Initial release.
#         Added automatic state-to-band mapping.
#         Added variable sweep range extraction.
#         Added pivoted report generation.
#
# =============================================================================
import os                                                               #module for handling the OS
import sys                                                              #module for handling the python interpreter
import argparse                                                         #module for handling arguments and parser

if not os.environ.get("_ADS_ENV_READY"):                                #If the internal variable for environment setup is not set
    os.environ["HPEESOF_DIR"] = "/rds/prod/tools/ads/v2026_u2/linux"    #Sets the ADS install directory

    os.environ["LD_LIBRARY_PATH"] = (                                   #Updates the the LD_LIBRARY_PATH
        f"{os.environ['HPEESOF_DIR']}/lib/linux_x86_64:"
        f"{os.environ.get('LD_LIBRARY_PATH', '')}"
    )

    os.environ["_ADS_ENV_READY"] = "1"                                  #Sets the variable for environment setup

    os.execve(sys.executable,                                           #Starts a new process with the updated environment variables loaded
              [sys.executable] + sys.argv,
              os.environ)


from keysight.ads import dataset
from pathlib import Path
import numpy as np
import pandas as pd

# ============================================================
# RX frequency ranges
# ============================================================
BAND_RX = {
    "B29": (717e6, 728e6),
    "B12": (729e6, 746e6),
    "B13": (746e6, 756e6),
    "B28A": (758e6, 773e6),
    "B28B": (773e6, 803e6),
    "B20": (791e6, 821e6),
    "B14": (758e6, 768e6),
    "B8": (925e6, 960e6),
    "B26": (859e6, 894e6),
    "B71": (617e6, 652e6),
    "B7": (2620e6, 2690e6),
    "B41": (2496e6, 2690e6),
    "B66": (2110e6, 2200e6),
    "B1": (2110e6, 2200e6),
    "B34": (2010e6, 2025e6),
    "B39": (1880e6, 1920e6),
    "B25": (1930e6, 2020e6),
    "B3": (1805e6, 1880e6),
    "B40": (2300e6, 2400e6),
    "B32": (1427e6, 1517e6),
    "B30": (2350e6, 2360e6),
}
# ============================================================
# PORT index mapping
# Referrence: "B##": [OUTPUT_PORT, INPUT_PORT]
# ============================================================
BAND_PORT = {
    "B29":  [3, 2],
    "B12":  [3, 2],
    "B13":  [3, 2],
    "B28A": [3, 2],
    "B28B": [3, 2],
    "B20":  [3, 2],
    "B14":  [3, 2],
    "B71":  [4, 2],
    "B8":   [4, 2],
    "B26":  [4, 2],

    "B32":  [9, 1],
    "B3":   [7, 1],
    "B39":  [7, 1],
    "B25":  [7, 1],
    "B34":  [6, 1],
    "B66":  [6, 1],
    "B1":   [6, 1],
    "B40":  [8, 1],
    "B30":  [5, 1],
    "B41":  [5, 1],
    "B7":   [5, 1],
}
# ============================================================
# Mapping: State_index -> Bands
# ============================================================
STATE2BANDS_MAPPING_DICT = {
    0: "B41",
    1: "B7",
    2: "B30",
    3: "B1",
    4: "B34",
    5: "B39",
    6: "B25",
    7: "B3",
    8: "B40",
    9: "B32",
    10: "B12",
    11: "B28A",
    12: "B28B",
    13: "B20",
    14: "B14",
    15: "B8",
    16: "B26",
    17: "B29",
    18: "B71",
    19: "B1-3-41",
    20: "B1-3-7",
    21: "B25-66-7",
    22: "B3-7-32",
    23: "B40-41",
    24: "B1-3-7-40",
    25: "B1-3-40",
    26: "B34-39-41",
    27: "B1-3-7-32",
    28: "B25-66-30",
    29: "TRX1",
    30: "TRX2",
    31: "B41_AUX",
    32: "B66_AUX",
    33: "B25_AUX",
    34: "B30401F_AUX",
    35: "B66M_AUX",
    36: "HB2_AUX",
    37: "B1121_AUX",
}
# ============================================================
# Dataset analysis function
# ============================================================
def analyze_dataset(ds_path):
    try:
        ds = dataset.open(ds_path)                                                  #Open a dataset file
        # ----------------------------------------------------
        # Find sweep
        # ----------------------------------------------------
        sweep_name = None                                                           #Instantiates a variable that carry the sweep name
        if "Sweep6.SP1.SP" in ds.keys():
            sweep_name = "Sweep6.SP1.SP"
        elif "Sweep2.SP1.SP" in ds.keys():
            sweep_name = "Sweep2.SP1.SP"
        else:                                                                       #If no known Sweep control block was used skips the pevaluation of the current dataset file
            print(f"Skipping {ds_path.name}: no Sweep6/SP1/SP or Sweep2/SP1/SP")    
            return []
        df = ds[sweep_name].to_dataframe().reset_index()                            #If the dataset contains a known Sweep control block, convert it to dataset

       
        if df.empty:                                                                #If the dataframe is empty, skips the evaluation of the current dataset file
            print(f"Skipping {ds_path.name}: dataset is empty")
            return []

        ael0_df=ds["aele_0.SP1"].to_dataframe().reset_index()                       #Creates dataframe for block containing information about state, band, and swept variable
        swept_component=ds["aele_0.SP1"].ivars[0].name                              #Stores the swept variable name
        state_index=ael0_df._get_value(0,'state_index')                             #Stores the state_used for the simulation
        dataset_name = df.columns[0]                                                #Stores the name of the name of the dataset
        band=ael0_df._get_value(0,'state')                                          #Stores the band in which will be evaluated

        # ----------------------------------------------------
        # Determine band
        # ----------------------------------------------------
        if band in STATE2BANDS_MAPPING_DICT[state_index]:                           #Check whether the simulated band has been mapped
            band = band
        else:                                                                       #If not, skips the pevaluation of the current dataset file
            print(f"Skipping {ds_path.name}: no band mapping")
            return []
        fmin, fmax = BAND_RX[band]                                                  #Stores the limits of the range of frequencies
        nf_index = BAND_PORT[band][0]                                               #Stores the mapped output port index for the simulated band
        nf_col = f"nf[{nf_index}]"                                                  #Stores a string containing the NF expression

        gain_output_index = BAND_PORT[band][0]                                      #Stores the mapped output port index for the simulated band
        gain_input_index = BAND_PORT[band][1]                                       #Stores the mapped input port index for the simulated band
        gain_col = f"S[{gain_output_index},{gain_input_index}]"                     #Stores a string containing the gain expression

        # ----------------------------------------------------
        # Validate NF column
        # ----------------------------------------------------
        if nf_col not in df.columns:
            print(f"Skipping {ds_path.name}: {nf_col} column not found")
            return []

        # ----------------------------------------------------
        # Validate gain column
        # ----------------------------------------------------
        if gain_col not in df.columns:
            print(f"Skipping {ds_path.name}: {gain_col} column not found")
            return []
        
        # ----------------------------------------------------
        # Split into sections
        # ----------------------------------------------------
        number_of_sections=df[swept_component].nunique()                            #Finds the number of swept points
        
        sections = [                                                                #Breaks the dataset into the number of swept points
            df.iloc[idx]
            for idx in np.array_split(np.arange(len(df)), number_of_sections)
        ]
        results = []                                                                #Creates an empty list store the results of the evaluation
        # ----------------------------------------------------
        # Analyze sections
        # ----------------------------------------------------
        for i, sec in enumerate(sections, start=1):                                 #For each swept variable
            sec_filt = sec[                                                         #Creates a mask for the range of frequencies contained between the minimum and the maximum
                (sec["freq"] >= fmin) &
                (sec["freq"] <= fmax)
            ]
            if len(sec_filt) == 0:                                                  #Breaks the iteration of the for loop if the range is invalid
                continue
            gain_db = 20 * np.log10(np.maximum(np.abs(sec_filt[gain_col]), 1e-20))  #Expression to evaluate S21 values in dB

            results.append({                                                        #Stores the results of the evaluation into list to be returned
                "Dataset": ds_path.name,                                            #File from which the results were evaluated
                "Band": band,                                                       #Band over which the evaluation was performed
                "NF_Index": nf_index,                                               #NF port
                "NF_Column": nf_col,                                                #NF expression evaluated
                "Sweep": sweep_name,                                                #Sweep control from which the data were taken
                "SweepIdx": i,                                                      #To which simulation step that row of data belongs
                "Variable_Value": sec[swept_component].iloc[0],                     #Value of the swept variable for the following data
                "Variable": dataset_name,
                "RX_Min_MHz": fmin / 1e6,                                           #Lowest frequency for which data was evaluated
                "RX_Max_MHz": fmax / 1e6,                                           #Highest frequency for which data was evaluated
                "NF_Min": round(sec_filt[nf_col].min(),2),                          #Minimum NF within the range of frequencies
                "NF_Avg": round(sec_filt[nf_col].mean(),2),                         #Average NF within the range of frequencies
                "NF_Max": round(sec_filt[nf_col].max(),2),                          #Maximum NF within the range of frequencies
                "Gain_Min": round(gain_db.min(),1),                                 #Minimum Gain within the range of frequencies
                "Gain_Avg": round(gain_db.mean(),1),                                #Average Gain within the range of frequencies
                "Gain_Max": round(gain_db.max(),1),                                 #Maximum Gain within the range of frequencies
            })
        return results                                                              #Returns the evaluated results
    
    except Exception as e:                                                          #If the function evaluation fails
        print(f"ERROR processing {ds_path.name}: {e}")                              #Prints for which function the error happened and the error
        return []                                                                   #Skips the evaluation of the current dataset file

# ============================================================
# Run parser
# ============================================================

parser = argparse.ArgumentParser()
parser.add_argument(
    "--input",
    help="Path to the input directory",
    default=os.environ.get("PWD")
)
parser.add_argument(
    "--output",
    help="Path to the output file containing its name",
    default=f"{os.environ.get('PWD')}/summary.csv"
)
args = parser.parse_args()

# ============================================================
# Run analysis
# ============================================================

data_dir = Path(args.input) #Selects the directory containing the ADS datasets

if not sorted(data_dir.glob("*.ds")):
    raise FileNotFoundError(
        f"No .ds files found in {data_dir}"
    )

all_results = []                                                    #Creates an empty list, which will store values for each file
for ds_file in sorted(data_dir.glob("*.ds")):                       #For each file in datasets directory
    stem = ds_file.stem                                             #Stores the name of the file without extension
    # Skip CA datasets                                              #Filters the results stored
    # if "CA" in stem:
    #     continue
    # # Only process L* and C* files
    # if not (stem.startswith("L") or stem.startswith("C")):
    #     continue
    print(f"Processing {ds_file.name}")                             #Logs the file being processed at that time
    all_results.extend(                                             #Run the results extraction function and stores into the list
        analyze_dataset(ds_file)
    )
# ============================================================
# Results
# ============================================================
results_df = pd.DataFrame(all_results)                              #Converts the results of the list into a pandas dataframe.
#print(results_df.to_string())                                      #Prints the dataframe
#results_df.to_csv("summary.csv", index=False)                   #Converts the dataframe into a csv file
#print("\nSaved results to summary.csv")                         #Logs the results dataframe conversion to csv

results_df = results_df.sort_values(                                #Sorts the data set to group them
    ["Dataset", "Band", "Variable", "Variable_Value"]
)

results_df["SweepPos"] = (                                          #Groups the data giving them unique identifiers
    results_df.groupby(
        ["Dataset", "Band", "Variable"]
    ).cumcount() + 1
)

results_df["Variable_Min"] = (
    results_df.groupby(
        ["Dataset", "Band", "Variable"]
    )["Variable_Value"].transform("min")
)

results_df["Variable_Max"] = (
    results_df.groupby(
        ["Dataset", "Band", "Variable"]
    )["Variable_Value"].transform("max")
)

results_df["Variable_Count"] = (
    results_df.groupby(
        ["Dataset", "Band", "Variable"]
    )["Variable_Value"].transform("nunique")
)

results_df["Variable_Step"] = np.where(
    results_df["Variable_Count"] > 1,
    (results_df["Variable_Max"] - results_df["Variable_Min"])
    / (results_df["Variable_Count"] - 1),
    0
)

results_df.drop(columns="Variable_Count", inplace=True)

pivot = results_df.pivot(                                                           #Pivots the columns of results sorted by sweep index for given dataset and band into lines
    index=[
        "Dataset",
        "Band",
        "Variable",
        "Variable_Min",
        "Variable_Max",
        "Variable_Step"
    ],                                                                              #   of results
    columns="SweepPos",
    values=["NF_Min", "NF_Avg", "NF_Max",
            "Gain_Min", "Gain_Avg", "Gain_Max"]
)

pivot.columns.names = [None, "Value_Index_Within_Sweep"]

pivot = pivot.reset_index()                                                         #Resets the indexes of the dataset

with open(args.output, "w") as f:                                                   #Converts the pivoted results to a csv file

    first_row = (
        [""] * 5
        + ["Sweep index for the variable"]
        + [str(col[1]) for col in pivot.columns[6:]]
    )

    second_row = [
        col if isinstance(col, str) else str(col[0])
        for col in pivot.columns
    ]

    f.write(",".join(first_row) + "\n")
    f.write(",".join(second_row) + "\n")

    pivot.to_csv(
        f,
        index=False,
        header=False
    )

print(pivot.to_string(index=False))                                                 #Prints the pivoted results
print(f"Saved: {args.output}")                                                      #Logs the file where the results were saved.