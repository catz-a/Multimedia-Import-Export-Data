'''
Program name: import_export_data.py
Programmer: Alfredo Catzin
Date: 2025-09-24
Version: 1.1
Description: import/export script
'''
import csv
import argparse

BASELIGHT_FILE = 'Baselight_export_fall2025.txt'
XYTECH_FILE = 'Xytech_fall2025.txt'
OUTPUT_FILE = 'output.csv'


def parse_args():
    parser = argparse.ArgumentParser(description='Import/export Baselight to Xytech paths with frame ranges')
    parser.add_argument('--baselight', metavar='FILE', default=BASELIGHT_FILE, help='Baselight input file')
    parser.add_argument('--xytech', metavar='FILE', default=XYTECH_FILE, help='Xytech input file')
    parser.add_argument('--output', metavar='FILE', default=OUTPUT_FILE, help='Output CSV file')
    return parser.parse_args()


def parse_baselight(path):
    '''
    Reads a Baselight file and returns file paths and their associated frames.
    Returns (list) file_paths, (list) frames_list
    '''
    file_paths = []
    frames_list = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split(' ')
            if len(parts) < 2:
                continue
            file_paths.append(parts[0])
            frames_list.append([int(frame) for frame in parts[1:]])
    return file_paths, frames_list


def parse_xytech(path):
    '''
    Reads an Xytech file and returns a dict mapping trimmed path suffix -> full hpsans path.
    Using a dict makes lookups O(1) instead of O(n).
    '''
    xytech_map = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if '/hpsans' in line:
                parts = line.split('/')
                # strip the first two components (/hpsans13/production/...) to get the suffix
                suffix = '/'.join(parts[3:])
                xytech_map[suffix] = line
    return xytech_map


def match_paths(baselight_paths, xytech_map):
    '''
    Matches each Baselight path to its corresponding Xytech hpsans path.
    Returns (list) matched_paths aligned with baselight_paths; None if no match found.
    '''
    matched = []
    for path in baselight_paths:
        parts = path.split('/')
        suffix = '/'.join(parts[2:])  # remove /baselightfilesystem1/<name>/
        matched.append(xytech_map.get(suffix))
    return matched


def build_frame_ranges(frames):
    '''
    Converts a flat list of frame numbers into a list of range strings (e.g. "37-39", "70").
    '''
    ranges = []
    if not frames:
        return ranges
    start = frames[0]
    prev = frames[0]
    for frame in frames[1:]:
        if frame == prev + 1:
            prev = frame
        else:
            ranges.append(f'{start}-{prev}' if start != prev else str(start))
            start = frame
            prev = frame
    ranges.append(f'{start}-{prev}' if start != prev else str(start))
    return ranges


def write_output(output_path, matched_paths, frames_list):
    '''
    Writes matched paths and their frame ranges to the output CSV.
    Skips any entries where no Xytech match was found.
    '''
    skipped = 0
    with open(output_path, 'w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        for path, frames in zip(matched_paths, frames_list):
            if path is None:
                skipped += 1
                continue
            for frame_range in build_frame_ranges(frames):
                writer.writerow([path, frame_range])
    if skipped:
        print(f'Warning: {skipped} Baselight path(s) had no matching Xytech location and were skipped.')


def main():
    args = parse_args()
    baselight_paths, frames_list = parse_baselight(args.baselight)
    xytech_map = parse_xytech(args.xytech)
    matched_paths = match_paths(baselight_paths, xytech_map)
    write_output(args.output, matched_paths, frames_list)
    print(f'Done. Output written to {args.output}')


if __name__ == '__main__':
    main()