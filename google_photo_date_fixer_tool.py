import os
import json
import shutil
import re
import csv
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# --- External Libraries ---
from PIL import Image
import piexif
from pillow_heif import register_heif_opener
from hachoir.metadata import extractMetadata
from hachoir.parser import createParser
from mutagen.mp4 import MP4, MP4FreeForm

# Enable HEIC support for reading
register_heif_opener()

# --- Global Settings ---
EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic', '.mp4', '.mov'}
JST = timezone(timedelta(hours=9))
THRESHOLD_DATE = datetime(2000, 1, 1)

def get_exif_date(file_path):
    """
    Extract date from file's internal metadata.
    """
    try:
        if file_path.suffix.lower() in ['.jpg', '.jpeg', '.heic', '.png']:
            img = Image.open(file_path)
            exif_info = img.info.get("exif")
            if not exif_info:
                return None
            exif_dict = piexif.load(exif_info)
            
            dt_str = exif_dict.get("Exif", {}).get(piexif.ExifIFD.DateTimeOriginal)
            if not dt_str:
                dt_str = exif_dict.get("0th", {}).get(piexif.ImageIFD.DateTime)
            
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

def write_metadata_to_file(file_path, dt):
    """
    Conditional forced write to metadata.
    Fixes PNG exception and MP4 1970 Epoch issues.
    """
    ext = file_path.suffix.lower()
    
    # --- IMAGE CASE (JPG/JPEG/PNG) ---
    if ext in ['.jpg', '.jpeg', '.png']:
        try:
            dt_str = dt.strftime('%Y:%m:%d %H:%M:%S')
            img = Image.open(file_path)
            
            # Safely load Exif
            exif_data = img.info.get("exif")
            exif_dict = piexif.load(exif_data) if exif_data else {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}}
            
            # Check if DateTimeOriginal exists
            current_val = exif_dict.get("Exif", {}).get(piexif.ExifIFD.DateTimeOriginal)
            
            if not current_val:
                exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = dt_str.encode('utf-8')
                exif_bytes = piexif.dump(exif_dict)
                
                if ext == '.png':
                    # For PNG, we must save with the new Exif binary chunk
                    img.save(file_path, exif=exif_bytes)
                else:
                    img.close() # Close before piexif.insert
                    piexif.insert(exif_bytes, str(file_path))
                return True, "Tag written successfully"
            else:
                if ext != '.png': img.close()
                return True, "Tag already exists"
        except Exception as e:
            return False, f"Image write error: {str(e)}"

    # --- VIDEO CASE (MP4/MOV) ---
    elif ext in ['.mp4', '.mov']:
        try:
            video = MP4(file_path)
            # Check for \xa9day (Creation Date)
            if "\xa9day" not in video or not video["\xa9day"]:
                # IMPORTANT: Mutagen expects a LIST of strings. 
                # Also Google Photos prefers ISO format without UTC offset for local time interpretation.
                date_formatted = dt.strftime('%Y-%m-%dT%H:%M:%SZ')
                video["\xa9day"] = [date_formatted] 
                video.save()
                return True, "Tag written successfully (MP4)"
            else:
                return True, "Tag already exists"
        except Exception as e:
            return False, f"Video write error: {str(e)}"
            
    return False, "Unsupported for write"

# --- JSON and Filename Logic (Consistent with previous versions) ---
def get_json_date_flexible(file_path):
    base_name_only = file_path.stem 
    parent_dir = file_path.parent
    suffix_match = re.search(r'\(\d+\)', base_name_only)
    suffix_str = suffix_match.group(0) if suffix_match else ""
    pure_base_name = base_name_only.replace(suffix_str, "") if suffix_str else base_name_only
    try:
        for p in parent_dir.iterdir():
            if p.suffix.lower() == '.json' and p.name.startswith(pure_base_name):
                try:
                    with open(p, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        if 'photoTakenTime' in data and 'timestamp' in data['photoTakenTime']:
                            ts = int(data['photoTakenTime']['timestamp'])
                            return datetime.fromtimestamp(ts, JST).replace(tzinfo=None), p.name
                except: continue
    except: return None, None
    return None, None

def get_filename_date(file_path):
    match = re.search(r'(\d{8})', file_path.name)
    if match:
        try: return datetime.strptime(match.group(1), '%Y%m%d')
        except: return None
    return None

def main():
    print("=== Google Photos Date Fixer (Final Patch) ===")
    input_dir_str = input("Source folder:\n> ").strip()
    output_dir_str = input("Output folder:\n> ").strip()

    input_dir, output_dir = Path(input_dir_str), Path(output_dir_str)
    if not input_dir.exists(): print("Error!"); sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    log_file_path = output_dir / 'process_log.csv'
    
    with open(log_file_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['OriginalPath', 'DateSource', 'FoundDate', 'NewPath', 'Status', 'Message'])

        for root, _, files in os.walk(input_dir):
            for file in files:
                file_path = Path(root) / file
                if file_path.suffix.lower() not in EXTENSIONS: continue

                dt = get_exif_date(file_path)
                source = "Exif" if dt else "None"
                message = ""

                if not dt or dt < THRESHOLD_DATE:
                    if dt: message = f"Exif old ({dt.year}). "
                    json_dt, json_name = get_json_date_flexible(file_path)
                    if json_dt:
                        dt, source = json_dt, ("JSON (Override)" if dt else "JSON")
                        message += f"Used JSON: {json_name}"
                    else:
                        fn_dt = get_filename_date(file_path)
                        if fn_dt: dt, source = fn_dt, "FileName"

                if dt:
                    year_dir = output_dir / dt.strftime('%Y')
                    dest_path = year_dir / file
                    os.makedirs(year_dir, exist_ok=True)
                    
                    if dest_path.exists():
                        status, message = "Skipped", "Exists"
                    else:
                        shutil.copy2(file_path, dest_path)
                        success, write_msg = write_metadata_to_file(dest_path, dt)
                        message = (message + " | " if message else "") + write_msg
                        status = "Success"
                    dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    status, dt_str, source = "Unknown", "Unknown", "Unknown"
                    dest_path = output_dir / "Unknown" / file
                    os.makedirs(dest_path.parent, exist_ok=True)
                    shutil.copy2(file_path, dest_path)

                writer.writerow([file_path, source, dt_str, dest_path, status, message])
                print(f"[{status}] {file}")

if __name__ == "__main__":
    main()