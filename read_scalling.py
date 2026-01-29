import pandas as pd
import os
from io import StringIO

def scale_target_readings(input_folder, output_folder, scale_factor=0.5):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    def process_file(content):
        # Split sections and filter out empty ones
        sections = [s.strip() for s in content.split('\n\n') if s.strip()]
        if len(sections) < 3:  # Need at least 3 sections
            return content
            
        # Keep first two sections unchanged
        result_sections = sections[:2]
        
        # Process only the third section
        lines = sections[2].split('\n')
        new_lines = []
        
        # Add header
        new_lines.append(lines[0])
        
        # Process remaining lines
        for line in lines[1:]:
            parts = line.split(',')
            if len(parts) >= 8 and parts[3] == 'Target':
                # Scale VoltageDifference
                try:
                    voltage = float(parts[6])
                    scaled_voltage = voltage * scale_factor
                    parts[6] = f"{scaled_voltage}"
                except (ValueError, IndexError):
                    pass
                
                # Scale readings
                readings = parts[7:]  # Get all readings as separate items
                
                scaled_readings = []
                for x in readings:
                    x = x.strip()
                    if x and '...' not in x:  # Skip empty or truncated values
                        try:
                            num = float(x)
                            # Convert 0 to 1500 before scaling
                            if num == 0:
                                num = 1500
                            scaled = num * scale_factor
                            scaled_readings.append(f"{scaled}")
                        except ValueError:
                            scaled_readings.append(x)
                
                # Add truncation marker if original had it
                if any('...' in x for x in readings):
                    scaled_readings.append('...(line too long; chars omitted)')
                
                # Join scaled readings and update line
                result = ','.join(scaled_readings)
                parts[7] = result
                line = ','.join(parts[:8]) + ',' + result
            
            new_lines.append(line)
        
        result_sections.append('\n'.join(new_lines))
        
        # Join sections with exactly two newlines
        return '\n\n\n'.join(result_sections)
    
    for filename in os.listdir(input_folder):
        if filename.endswith('.csv'):
            file_path = os.path.join(input_folder, filename)
            output_path = os.path.join(output_folder, filename)
            
            with open(file_path, 'r') as f:
                content = f.read()
            
            processed_content = process_file(content)
            
            with open(output_path, 'w', newline='') as f:
                f.write(processed_content)

input_folder = 'v3'
output_folder = 'v3_scaled'
scale_target_readings(input_folder, output_folder)