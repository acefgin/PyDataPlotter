import pandas as pd
import numpy as np
import os
from pathlib import Path
import argparse

def convert_excel_to_template_csv(excel_file, output_csv):
    """
    Convert Excel file to template CSV format matching template.csv structure
    """
    # Read first sheet of Excel file with specific columns
    df = pd.read_excel(excel_file, sheet_name=0, skiprows=7)  # Skip header rows
    
    # Rename columns based on Excel structure
    df.columns = ['SampleId', 'RunId', 'Well', 'Type', 'TargetName', 'Result', 'VoltageDif', 'Readings'] + \
                 [f'Reading_{i}' for i in range(len(df.columns)-8)]  # Additional reading columns
    
    # Create output lines list
    output_lines = []
    
    # Part 1: Header row and basic information
    header1 = "SampleId,RunId,Barcode,CreatedDate,OverallResult,Assay.Name,Assay.Version,Assay.Classification,Comments"
    output_lines.append(header1)
    
    # Basic info line
    sample_id = df['SampleId'].iloc[0]
    run_id = df['RunId'].iloc[0]
    basic_info = f"{sample_id},{run_id},,,,,,,"
    output_lines.append(basic_info)
    
    # Double empty line between sections
    output_lines.append("")
    output_lines.append("")
    
    # Part 2: Lysis data header and data
    header2 = "SampleId,RunId,LysisType,LysisReadings"
    output_lines.append(header2)
    
    # Empty Lysis data rows (maintain structure without data)
    output_lines.append(f"{sample_id},{run_id},Time,")
    output_lines.append(f"{sample_id},{run_id},Temp,")
    
    # Double empty line between sections
    output_lines.append("")
    output_lines.append("")
    
    # Part 3: Target data header and data
    header3 = "SampleId,RunId,Well,Type,TargetName,Result,VoltageDifference,Readings"
    output_lines.append(header3)
    
    # Convert reading columns to string and combine
    reading_cols = [col for col in df.columns if col.startswith('Reading_')]
    
    def combine_readings(row):
        readings = [str(row[col]) for col in reading_cols if pd.notna(row[col])]
        return ','.join(readings)
    
    # Time data
    if any(df['Type'].str.strip() == 'Time'):
        time_row = df[df['Type'].str.strip() == 'Time'].iloc[0]
        time_readings = combine_readings(time_row)
        output_lines.append(f"{sample_id},{run_id},0,Time,,,0,{time_readings}")
    
    # CartTemp data
    if any(df['Type'].str.strip() == 'CartTemp'):
        temp_row = df[df['Type'].str.strip() == 'CartTemp'].iloc[0]
        temp_readings = combine_readings(temp_row)
        output_lines.append(f"{sample_id},{run_id},0,CartTemp,,,0,{temp_readings}")
    
    # AdcTemp data
    if any(df['Type'].str.strip() == 'AdcTemp'):
        adc_row = df[df['Type'].str.strip() == 'AdcTemp'].iloc[0]
        adc_readings = combine_readings(adc_row)
        output_lines.append(f"{sample_id},{run_id},0,AdcTemp,,,0,{adc_readings}")
    
    # Target data rows
    target_rows = df[df['Type'].str.strip() == 'Target'].sort_values('Well')
    for _, row in target_rows.iterrows():
        readings = combine_readings(row)
        target_line = f"{row['SampleId']},{row['RunId']},{row['Well']},Target,{row['TargetName']},{row['Result']},{row['VoltageDif']},{readings}"
        output_lines.append(target_line)
    
    # Write all lines to CSV file
    with open(output_csv, 'w', newline='') as f:
        for line in output_lines:
            f.write(line + '\n')

def process_folder(input_folder, output_folder):
    """
    Process all Excel files in the input folder and save CSV files to output folder
    
    Args:
        input_folder (str): Path to folder containing Excel files
        output_folder (str): Path to folder where CSV files will be saved
    """
    # Create output folder if it doesn't exist
    Path(output_folder).mkdir(parents=True, exist_ok=True)
    
    # Get all .xlsx files in input folder
    excel_files = list(Path(input_folder).glob('*.xlsx'))
    
    if not excel_files:
        print(f"No Excel files found in {input_folder}")
        return
    
    # Process each Excel file
    for excel_file in excel_files:
        try:
            # Create output CSV path with same name but .csv extension
            output_csv = Path(output_folder) / f"{excel_file.stem}.csv"
            
            # Convert Excel to CSV
            convert_excel_to_template_csv(str(excel_file), str(output_csv))
            print(f"Successfully converted {excel_file.name} to {output_csv.name}")
            
        except Exception as e:
            print(f"Error processing {excel_file.name}: {str(e)}")
            import traceback
            traceback.print_exc()

def parse_args():
    """
    Parse command line arguments
    """
    parser = argparse.ArgumentParser(description='Convert Excel files to CSV format')
    parser.add_argument('-i', '--input', 
                        type=str, 
                        required=True,
                        help='Input folder path containing Excel files')
    parser.add_argument('-o', '--output', 
                        type=str, 
                        required=True,
                        help='Output folder path for CSV files')
    return parser.parse_args()

def main():
    # Parse command line arguments
    args = parse_args()
    
    try:
        process_folder(args.input, args.output)
        print("Finished processing all Excel files")
    except Exception as e:
        print(f"Error occurred during folder processing: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 