# Google Photos Date Fixer Tool / Googleフォト整理・日時修復ツール

This tool organizes photos and videos (e.g., exported from Google Takeout) into folders by year based on their shooting date. It intelligently retrieves dates from Exif metadata, JSON sidecar files, or filenames.

本ツールは、Googleフォト（Takeoutなど）からエクスポートされた写真や動画を、撮影日時に基づいて年ごとのフォルダに自動整理するスクリプトです。Exif情報、JSONサイドカーファイル、ファイル名からインテリジェントに撮影日を特定します。

---

## 🇺🇸 English Guide

### Features
*   **Smart Date Extraction**: Retrieves Shooting Date/Creation Date from Exif (Images) or Metadata (Videos).
*   **Google Takeout Support**: If Exif is missing or "too old" (default: before 2000), it checks for corresponding `.json` sidecar files (Google Photos export format) to get the accurate date.
*   **Exif Restoration**: When a date is recovered from JSON, it writes that date back into the image file's Exif (JPG/JPEG only).
*   **Filename Fallback**: If no metadata is found, it looks for 8-digit dates (e.g., `20201231`) in the filename.
*   **Logging**: Generates a `process_log.csv` detailing the source, destination, and method used for every file.

### Supported Formats
*   Images: `.jpg`, `.jpeg`, `.png`, `.heic`
*   Videos: `.mp4`, `.mov`

### Requirements
*   Python 3.x
*   Dependencies:
    ```bash
    pip install Pillow piexif pillow-heif hachoir
    ```

### Usage
1.  Run the script:
    ```bash
    python google_photo_date_fixer_tool.py
    ```
2.  **Step 1**: Paste the path to your **SOURCE** folder (containing mixed photos/jsons) when prompted.
3.  **Step 2**: Paste the path to your **OUTPUT** folder (where you want organized folders).
4.  The script will process files and create folders like `2023`, `2024`, `Unknown` in the output directory.

### Detailed Specifications (Logic)

The tool determines the "Shooting Date" based on the following priority order:

1.  **Exif / Internal Metadata check**:
    *   **Images**: Reads `DateTimeOriginal` via Pillow/piexif.
    *   **Videos**: Reads `creation_date` via hachoir.
2.  **"Old Date" Verification (Threshold: Jan 1, 2000)**:
    *   If the date found in step 1 is **older than 2000**, the tool considers it potentially unreliable (common with scanned photos or older digital cameras with reset clocks).
    *   It then searches for a matching Google Photos JSON sidecar file (e.g., `IMG_001.jpg` -> `IMG_001.jpg.json`).
    *   If a JSON date is found, it **overwrites** the date from Step 1.
3.  **JSON Sidecar check**:
    *   If Step 1 yields no date, it searches for a matching JSON file.
    *   Logic handles filenames with duplicate counters (e.g., `IMG_001(1).json`).
    *   **Action**: If a valid date is found in JSON, it is applied. Additionally, for `.jpg/.jpeg` files, this date is **written back** to the file's Exif metadata.
4.  **Filename Regex**:
    *   If no date is found yet, it searches the filename for an 8-digit sequence (e.g., `20210520`).
    *   **Action**: If found, it writes this date to the file's Exif (for supported images).
5.  **Fallback**:
    *   If all fails, the file is moved to an `Unknown` folder.

---

## 🇯🇵 日本語ガイド (Japanese Guide)

### 概要
Googleフォトからダウンロードしたデータ（Google Takeout）は、撮影日時情報がファイル自体から失われていることや、Exif情報が不正確な場合があります。このツールは、JSONファイルやファイル名を駆使して正しい撮影日時を復元し、整理します。

### 特徴
*   **高精度な日時特定**: 画像のExifや動画のメタデータから撮影日時を取得します。
*   **Google Takeout完全対応**: Exifがない場合、またはExifの日付が古い（2000年以前）場合、同梱されている `.json` ファイル（サイドカーファイル）を確認し、正しい日時を採用します。
*   **Exif情報の復元**: JSONから日時を取得できた場合、その日時を画像ファイルのExifに書き込みます（JPG/JPEGのみ）。これにより、将来他のソフトで開いた際も正しい日付で認識されます。
*   **ファイル名からの推測**: メタデータもJSONもない場合、ファイル名に含まれる8桁の数字（例: `20201231`）から日付を推測します。
*   **ログ出力**: 処理結果を `process_log.csv` に保存し、どの判定ロジックが使われたかを確認できます。

### 対応フォーマット
*   画像: `.jpg`, `.jpeg`, `.png`, `.heic`
*   動画: `.mp4`, `.mov`

### 動作環境
*   Python 3.x
*   必要なライブラリのインストール:
    ```bash
    pip install Pillow piexif pillow-heif hachoir
    ```

### 使い方
1.  スクリプトを実行します:
    ```bash
    python google_photo_date_fixer_tool.py
    ```
2.  **Step 1**: 写真が保存されている**元フォルダ**のパスを入力（ペースト）してEnterを押します。
3.  **Step 2**: 整理後の写真を保存したい**出力先フォルダ**のパスを入力してEnterを押します。
4.  実行後、出力先フォルダに `2023`, `2024` などの年別フォルダが作成され、ファイルが移動（コピー）されます。

### 詳細仕様（判定ロジック）

以下の優先順位で「撮影日時」を決定します。

1.  **Exif / 内部メタデータの確認**:
    *   **画像**: Pillow/piexif を使用して `DateTimeOriginal` を読み取ります。
    *   **動画**: hachoir を使用して `creation_date` を読み取ります。
2.  **「古い日付」の検証ルール (基準日: 2000年1月1日)**:
    *   取得したExif日時が **2000年以前** の場合、信頼性が低い（スキャン画像やカメラ設定ミスなど）とみなし、Google PhotosのJSONファイルを探しに行きます。
    *   対応するJSONが見つかり、有効な日時が記載されている場合、Exifの日付よりも**JSONの日付を優先**します。
3.  **JSONサイドカーの確認**:
    *   Exif情報がない場合、同名の `.json` ファイルを探します。
    *   ファイル名に `(1)` などの連番がついている場合も柔軟に対応します。
    *   **処理**: JSONから日時が特定できた場合、その日時を採用します。また、`.jpg/.jpeg` ファイルの場合は、その日時を**Exif情報としてファイルに書き込み**ます。
4.  **ファイル名解析**:
    *   上記で日時が見つからない場合、ファイル名に「8桁の数字（YYYYMMDD）」が含まれているか確認します。
    *   **処理**: 見つかった場合、その日時を採用し、可能であればExifに書き込みます。
5.  **不明 (Unknown)**:
    *   いずれの方法でも日時が特定できない場合、`Unknown` フォルダに振り分けられます。
