import pandas as pd
import numpy as np
import os
import logging
from datetime import datetime

def setup_logging():
    """Configure logging to both file and console"""
    # Create logs directory if it doesn't exist
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # Generate log filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_filename = os.path.join('logs', f'sensitivity_analysis_{timestamp}.log')
    
    # Configure file handler (detailed logging)
    file_handler = logging.FileHandler(log_filename, mode='w', encoding='utf-8')
    file_formatter = logging.Formatter('%(asctime)s - %(message)s', '%Y-%m-%d %H:%M:%S')
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)
    
    # Configure console handler (critical info only)
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter('%(message)s')
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(logging.INFO)
    
    # Configure logger
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return log_filename

def log_detail(message):
    """Log detailed information (to file only)"""
    logging.debug(message)

def load_and_process_file(filepath):
    # Read all lines from file
    with open(filepath, 'r') as f:
        lines = f.readlines()
    
    # Find Target data rows
    target_data = {}
    for line in lines:
        if 'Target' in line and 'Ch_' in line:
            parts = line.strip().split(',')
            channel = parts[4]  # Ch_1, Ch_2 etc
            # Extract numerical data
            data = []
            for val in parts[7:]:  # Numerical data starts from column 8
                try:
                    val_float = float(val)
                    if val_float > 0:  # Only include valid readings
                        data.append(val_float)
                except (ValueError, IndexError):
                    continue
            if data:
                # Calculate representative statistics
                data_array = np.array(data)
                target_data[channel] = {
                    'median': np.median(data_array),
                    'mean': np.mean(data_array),
                    'p75': np.percentile(data_array, 75),
                    'p25': np.percentile(data_array, 25),
                    'valid_points': len(data_array)
                }
                
    return target_data

def calculate_v3_v4_ratio(v3_file, v4_file, metric='median'):
    """
    Calculate v3/v4 ratio using specified metric
    metric options: 'median', 'mean', 'p75', 'p25'
    """
    v3_data = load_and_process_file(v3_file)
    v4_data = load_and_process_file(v4_file)
    
    ratios = {}
    stats = {}
    for channel in v3_data:
        if channel in v4_data:
            v3_val = v3_data[channel][metric]
            v4_val = v4_data[channel][metric]
            
            if v4_val != 0:
                ratios[channel] = v3_val / v4_val
                stats[channel] = {
                    'v3_value': v3_val,
                    'v4_value': v4_val,
                    'v3_points': v3_data[channel]['valid_points'],
                    'v4_points': v4_data[channel]['valid_points']
                }
            
    return ratios, stats

def get_test_info(filename):
    # Extract device number and test type from filename
    parts = filename.split()
    device = parts[1]  # NB1, NB2 etc
    test_type = None
    if 'MS2' in filename:
        test_type = 'MS2'
    elif 'A2' in filename:
        test_type = 'A2'
    sample_type = 'NTC' if 'NTC' in filename else 'PC'
    return device, test_type, sample_type

def find_matching_files(v3_dir, v4_dir):
    matching_pairs = []
    
    # Get all v3 and v4 files
    v3_files = [f for f in os.listdir(v3_dir) if f.endswith('.csv')]
    v4_files = [f for f in os.listdir(v4_dir) if f.endswith('.csv')]
    
    # Find matching pairs
    for v3_file in v3_files:
        v3_device, v3_test, v3_sample = get_test_info(v3_file)
        for v4_file in v4_files:
            v4_device, v4_test, v4_sample = get_test_info(v4_file)
            
            # Match files with same device, test type and sample type
            if (v3_device == v4_device and 
                v3_test == v4_test and 
                v3_sample == v3_sample):
                matching_pairs.append((
                    os.path.join(v3_dir, v3_file),
                    os.path.join(v4_dir, v4_file)
                ))
    
    return matching_pairs

def analyze_ratios_by_group(all_metric_ratios, matching_pairs):
    """Analyze ratios grouped by device, test type, and sample type"""
    grouped_results = {}
    
    for idx, (v3_file, v4_file) in enumerate(matching_pairs):
        v3_device, v3_test, v3_sample = get_test_info(os.path.basename(v3_file))
        group_key = f"{v3_device}_{v3_test}_{v3_sample}"
        
        if group_key not in grouped_results:
            grouped_results[group_key] = {
                'ratios': [],
                'channels': {f'Ch_{i}': [] for i in range(1, 6)}
            }
        
        # Get ratios for this pair
        for metric in ['median']:  # Focus on median as it's more robust
            ratios = all_metric_ratios[metric][idx]
            for channel, ratio in ratios.items():
                grouped_results[group_key]['channels'][channel].append(ratio)
                grouped_results[group_key]['ratios'].append(ratio)
    
    return grouped_results

def print_group_statistics(grouped_results):
    """Print statistics for each group and find most reliable ratio"""
    logging.info("\nDetailed Analysis by Groups:")
    
    best_groups = []
    for group, data in grouped_results.items():
        device, test, sample = group.split('_')
        ratios = np.array(data['ratios'])
        
        # Calculate statistics
        mean_ratio = np.mean(ratios)
        std_ratio = np.std(ratios)
        cv = std_ratio / mean_ratio  # Coefficient of variation
        
        # Log group statistics
        log_detail(f"\n{group}:")
        log_detail(f"Overall: {mean_ratio:.2f} ± {std_ratio:.2f} (CV: {cv:.3f})")
        
        # Channel-wise analysis
        channel_stats = {}
        for channel, values in data['channels'].items():
            if values:
                ch_mean = np.mean(values)
                ch_std = np.std(values)
                ch_cv = ch_std / ch_mean
                channel_stats[channel] = {'mean': ch_mean, 'std': ch_std, 'cv': ch_cv}
                log_detail(f"{channel}: {ch_mean:.2f} ± {ch_std:.2f} (CV: {ch_cv:.3f})")
        
        # Store group statistics for final analysis
        best_groups.append({
            'group': group,
            'mean': mean_ratio,
            'std': std_ratio,
            'cv': cv,
            'n_samples': len(ratios),
            'channel_stats': channel_stats
        })
    
    # Find most reliable ratio
    best_groups.sort(key=lambda x: (x['cv'], -x['n_samples']))
    
    logging.info("\nRecommended Sensitivity Ratios:")
    for group in best_groups[:3]:
        logging.info(f"\n{group['group']}:")
        logging.info(f"Ratio: {group['mean']:.2f} ± {group['std']:.2f}")
        logging.info(f"CV: {group['cv']:.3f}, Samples: {group['n_samples']}")
        
        # Show channel-wise ratios for best group
        if group == best_groups[0]:
            logging.info("Channel-wise ratios:")
            for channel, stats in group['channel_stats'].items():
                logging.info(f"{channel}: {stats['mean']:.2f} ± {stats['std']:.2f}")

def main():
    # Setup logging
    log_filename = setup_logging()
    logging.info("Starting sensitivity analysis...")
    log_detail(f"Log file: {log_filename}")
    
    # Find and process all matching file pairs
    v3_dir = "v3"
    v4_dir = "v4"
    matching_pairs = find_matching_files(v3_dir, v4_dir)
    
    if not matching_pairs:
        logging.warning("No matching file pairs found!")
        return

    # Calculate ratios for each matching pair using different metrics
    metrics = ['median', 'mean', 'p75', 'p25']
    all_metric_ratios = {metric: [] for metric in metrics}

    for v3_file, v4_file in matching_pairs:
        # Log file info
        v3_name = os.path.basename(v3_file)
        v4_name = os.path.basename(v4_file)
        logging.info(f"\nAnalyzing pair {len(all_metric_ratios['median']) + 1}:")
        logging.info(f"V3: {v3_name} vs V4: {v4_name}")
        
        # Log detailed info to file
        log_detail("\nDetailed processing information:")
        log_detail(f"V3 full path: {v3_file}")
        log_detail(f"V4 full path: {v4_file}")
        
        pair_averages = []
        for metric in metrics:
            ratios, stats = calculate_v3_v4_ratio(v3_file, v4_file, metric)
            all_metric_ratios[metric].append(ratios)
            
            # Log detailed ratios to file
            log_detail(f"\n{metric.upper()} based ratios:")
            for channel, ratio in ratios.items():
                log_detail(
                    f"{channel}: {ratio:.2f} (V3: {stats[channel]['v3_value']:.1f}, "
                    f"V4: {stats[channel]['v4_value']:.1f}, "
                    f"Points - V3: {stats[channel]['v3_points']}, "
                    f"V4: {stats[channel]['v4_points']})"
                )
            
            # Calculate and store average ratio
            avg_ratio = np.mean(list(ratios.values()))
            pair_averages.append(avg_ratio)
            log_detail(f"Average {metric} ratio: {avg_ratio:.2f}")
        
        # Display summary for this pair
        logging.info("Average ratios:")
        for metric, avg in zip(metrics, pair_averages):
            logging.info(f"{metric.upper()}: {avg:.2f}")

    # Add new analysis
    grouped_results = analyze_ratios_by_group(all_metric_ratios, matching_pairs)
    print_group_statistics(grouped_results)
    
    # Calculate and display overall averages
    logging.info("\nOVERALL RESULTS:")
    for metric in metrics:
        all_values = [ratio for ratios in all_metric_ratios[metric] 
                     for ratio in ratios.values()]
        if all_values:
            overall_avg = np.mean(all_values)
            overall_std = np.std(all_values)
            logging.info(f"{metric.upper()}: {overall_avg:.2f} +/- {overall_std:.2f}")
    
    logging.info("\nAnalysis completed - See log file for details")

if __name__ == "__main__":
    main()