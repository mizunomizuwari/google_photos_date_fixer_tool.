import os
import json
import shutil
import re
import csv
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Import libraries
from PIL import Image
import piexif
from pillow_heif import register_heif_opener
from hachoir.metadata import extractMetadata
from hachoir.parser import createParser

register_heif_opener()

# --- Settings ---
EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic', '.mp4', '.mov'}
JST = timezone(timedelta(hours=9))
THRESHOLD_DATE = datetime(2000, 1, 1) # If date is before 2000, must check JSON

def get_exif_date(file_path):
    """Get photo date from file's internal metadata (Exif)"""
    try:
        if file_path.suffix.lower() in ['.jpg', '.jpeg', '.heic']:
            img = Image.open(file_path)
            exif_dict = piexif.load(img.info.get("exif", b""))
            dt_str = exif_dict.get("0th", {}).get(piexif.ImageIFD.DateTime)
            if not dt_str:
                dt_str = exif_dict.get("Exif", {}).get(piexif.ExifIFD.DateTimeOriginal)
            
            if dt_str:
                return datetime.strptime(dt_str.decode('utf-8'), '%Y:%m:%d %H:%M:%S')
        
        elif file_path.suffix.lower() in ['.mp4', '.mov']:
            parser = createParser(str(file_path))
            if parser:
                with parser:
                    metadata = extractMetadata(parser)
                    if metadata and metadata.has('creation_date'):
                        return metadata.get('creation_date')
    except Exception:
        return None
    return None

def get_json_date_flexible(file_path):
    """Find the matching JSON file and get the date"""
    base_name_only = file_path.stem 
    parent_dir = file_path.parent
    
    # Check for branch numbers like (1)
    suffix_match = re.search(r'\(\d+\)', base_name_only)
    suffix_str = suffix_match.group(0) if suffix_match else ""
    pure_base_name = base_name_only.replace(suffix_str, "") if suffix_str else base_name_only

    try:
        for p in parent_dir.iterdir():
            if p.suffix.lower() == '.json':
                target_json_name = p.name
                # Rule for Google Takeout's JSON naming
                if suffix_str:
                    if not (pure_base_name in target_json_name and suffix_str in target_json_name):
                        continue
                else:
                    if not target_json_name.startswith(base_name_only):
                        continue

                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        if 'photoTakenTime' in data and 'timestamp' in data['photoTakenTime']:
                            ts = int(data['photoTakenTime']['timestamp'])
                            return datetime.fromtimestamp(ts, JST).replace(tzinfo=None), p.name
                except (KeyError, ValueError, json.JSONDecodeError):
                    continue
    except Exception:
        return None, None
    return None, None

def get_filename_date(file_path):
    """Try to find a date (YYYYMMDD) in the file name"""
    match = re.search(r'(\d{8})', file_path.name)
    if match:
        try:
            return datetime.strptime(match.group(1), '%Y%m%d')
        except ValueError:
            return None
    return None

def write_exif_date(file_path, dt):
    """Save the found date into the image file's Exif"""
    if file_path.suffix.lower() in ['.jpg', '.jpeg', '.heic']:
        try:
            dt_str = dt.strftime('%Y:%m:%d %H:%M:%S')
            exif_dict = {"Exif": {piexif.ExifIFD.DateTimeOriginal: dt_str.encode('utf-8')}}
            exif_bytes = piexif.dump(exif_dict)
            if file_path.suffix.lower() == '.heic': return False
            piexif.insert(exif_bytes, str(file_path))
            return True
        except Exception:
            return False
    return False

def main():
    print("=== Google Photos Date Fixer Tool ===")
    input_dir_str = input("Step 1: Paste the path of your SOURCE folder (where photos are):\n> ").strip()
    output_dir_str = input("Step 2: Paste the path of your OUTPUT folder (where to save):\n> ").strip()

    input_dir, output_dir = Path(input_dir_str), Path(output_dir_str)
    if not input_dir.exists():
        print("Error: Source folder not found! Please check the path."); sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    log_file_path = output_dir / 'process_log.csv'
    
    # Create the Log File
    with open(log_file_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['OriginalPath', 'DateSource', 'FoundDate', 'NewPath', 'Status', 'Message'])

        print(f"\nStart processing... Log file will be saved at: {log_file_path}")
        
        for root, _, files in os.walk(input_dir):
            for file in files:
                file_path = Path(root) / file
                # Skip files with unsupported extensions
                if file_path.suffix.lower() not in EXTENSIONS: continue

                # Try to get date from Exif
                dt = get_exif_date(file_path)
                source = "Exif" if dt else "None"
                message = ""

                # Special Rule: If date is missing or too old (before 2014), use JSON
                if not dt or dt < THRESHOLD_DATE:
                    if dt: message = f"Exif was too old ({dt.year}). Used JSON instead."
                    
                    json_dt, json_name = get_json_date_flexible(file_path)
                    if json_dt:
                        dt = json_dt
                        source = "JSON (Override)" if "old" in message else "JSON"
                        message += f"Found date in: {json_name}"
                        write_exif_date(file_path, dt)
                    elif not dt:
                        # Final check: File name
                        fn_dt = get_filename_date(file_path)
                        if fn_dt:
                            dt = fn_dt
                            source = "FileName"
                            write_exif_date(file_path, dt)

                # Decide where to put the file
                if dt:
                    year_dir = output_dir / dt.strftime('%Y')
                    dest_path = year_dir / file
                    dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    year_dir = output_dir / "Unknown"
                    dest_path = year_dir / file
                    source = "Unknown"
                    dt_str = "Unknown"

                status = "Success"
                try:
                    os.makedirs(year_dir, exist_ok=True)
                    if dest_path.exists():
                        status = "Skipped"
                        message = (message + " | " if message else "") + "File already exists in output folder"
                    else:
                        shutil.copy2(file_path, dest_path)
                except Exception as e:
                    status = "Error"
                    message = str(e)

                writer.writerow([file_path, source, dt_str, dest_path, status, message])
                print(f"[{status}] {file} (Source: {source})")

if __name__ == "__main__":
    main()
    print(f"\nFinished! Please check the output folder.")