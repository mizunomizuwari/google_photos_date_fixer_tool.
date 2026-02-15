# Google Photos Date Fixer Tool / Googleフォト整理・日時修復ツール

This tool organizes photos and videos (e.g., exported from Google Takeout) into folders by year based on their shooting date. It intelligently retrieves dates from Exif metadata, JSON sidecar files, or filenames.

本ツールは、Googleフォト（Takeoutなど）からエクスポートされた写真や動画を、撮影日時に基づいて年ごとのフォルダに自動整理するスクリプトです。Exif情報、JSONサイドカーファイル、ファイル名からインテリジェントに撮影日を特定します。

---

## 🇺🇸 English Guide

### Features
*   **Smart Date Extraction**: Retrieves Shooting Date/Creation Date from Exif (Images) or Metadata (Videos).
*   **Google Takeout Support**: If Exif is missing or "too old" (default: before 2000), it checks for corresponding `.json` sidecar files (Google Photos export format) to get the accurate date.
*   **Metadata Reconstruction**: 
    *   **Images**: If `DateTimeOriginal` is missing, it injects the identified date into the Exif.
    *   **Videos**: If the QuickTime creation tag (`©day`) is missing, it injects the identified date using `mutagen`.
*   **Filename Fallback**: If no metadata is found, it looks for 8-digit dates (e.g., `20201231`) in the filename.
*   **Logging**: Generates a `process_log.csv` detailing the source, destination, and method used for every file.

### Supported Formats
*   Images: `.jpg`, `.jpeg`, `.png`, `.heic`
*   Videos: `.mp4`, `.mov`

### Requirements
*   Python 3.x
*   Dependencies:
    ```bash
    pip install Pillow piexif pillow-heif hachoir mutagen
    ```

### Usage
1.  Run the script:
    ```bash
    python google_photo_date_fixer_tool.py
    ```
2.  **Step 1**: Paste the path to your **SOURCE** folder (containing mixed photos/jsons) when prompted.
3.  **Step 2**: Paste the path to your **OUTPUT** folder (where you want organized folders).
4.  The script will process files and create folders like `2023`, `2024`, `Unknown` in the output directory.

### Detailed Processing Flow

1.  **File Scanning**:
    *   Recursively scans the input folder for supported files.
2.  **Date Identification Phase**:
    *   **Priority 1: Internal Metadata**: Tries to read `DateTimeOriginal` (Images) or `creation_date` (Videos).
    *   **Priority 2: Reliability Check (Threshold: Jan 1, 2000)**:
        *   If the date from Priority 1 is missing or older than year 2000, it searches for a Google Photos JSON sidecar.
        *   If JSON is found: Takes the date from JSON.
        *   If no JSON: Scans the filename for an 8-digit date pattern (YYYYMMDD).
3.  **Organization Phase**:
    *   Determines the destination folder based on the Year (e.g., `Output/2023/`).
    *   Copies the file to the destination.
4.  **Metadata Repair Phase (Post-Copy)**:
    *   The script checks the *copied* file in the destination.
    *   **Images**: Checks if `DateTimeOriginal` Exif tag is empty. If empty, it writes the identified date.
    *   **Videos**: Checks if `©day` (Creation Date) atom is empty. If empty, it writes the identified date in ISO format.
    *   *Note: This ensures that even if the date came from a filename or JSON, the file itself is patched to hold that date internally.*

---

## 🇯🇵 日本語ガイド (Japanese Guide)

### 概要
Googleフォトからダウンロードしたデータ（Google Takeout）は、撮影日時情報がファイル自体から失われていることや、Exif情報が不正確な場合があります。このツールは、JSONファイルやファイル名を駆使して正しい撮影日時を復元し、整理します。

### 特徴
*   **高精度な日時特定**: 画像のExifや動画のメタデータから撮影日時を取得します。
*   **Google Takeout完全対応**: Exifがない場合、またはExifの日付が古い（2000年以前）場合、同梱されている `.json` ファイル（サイドカーファイル）を確認し、正しい日時を採用します。
*   **メタデータの復元 (強制書き込み)**:
    *   **画像**: Exifの `DateTimeOriginal` が空の場合、特定した日時を書き込みます。
    *   **動画**: 動画コンテナの作成日タグ（`©day`）が空の場合、特定した日時を書き込みます。
*   **ファイル名からの推測**: メタデータもJSONもない場合、ファイル名に含まれる8桁の数字（例: `20201231`）から日付を推測します。
*   **ログ出力**: 処理結果を `process_log.csv` に保存し、どの判定ロジックが使われたかを確認できます。

### 対応フォーマット
*   画像: `.jpg`, `.jpeg`, `.png`, `.heic`
*   動画: `.mp4`, `.mov`

### 動作環境
*   Python 3.x
*   必要なライブラリのインストール:
    ```bash
    pip install Pillow piexif pillow-heif hachoir mutagen
    ```

### 使い方
1.  スクリプトを実行します:
    ```bash
    python google_photo_date_fixer_tool.py
    ```
2.  **Step 1**: 写真が保存されている**元フォルダ**のパスを入力（ペースト）してEnterを押します。
3.  **Step 2**: 整理後の写真を保存したい**出力先フォルダ**のパスを入力してEnterを押します。
4.  実行後、出力先フォルダに `2023`, `2024` などの年別フォルダが作成され、ファイルが移動（コピー）されます。

### 詳細処理フロー

スクリプトは以下の手順で各ファイルを処理します：

1.  **ファイルスキャン**:
    *   指定フォルダ内の対応ファイルをすべてリストアップします。
2.  **日時特定フェーズ**:
    *   **優先度1: 内部メタデータ**: 画像のExifまたは動画のヘッダーから日時取得を試みます。
    *   **優先度2: 信頼性チェック (基準: 2000年1月1日)**:
        *   優先度1で日時が取れなかった、または2000年以前（信頼性が低い）場合、Google PhotosのJSONサイドカーファイルを探します。
        *   JSONがある場合: JSON内の `photoTakenTime` を採用します。
        *   JSONがない場合: ファイル名から8桁の日付（YYYYMMDD）を探します。
3.  **整理（コピー）フェーズ**:
    *   特定した日時の「年」フォルダ（例: `Output/2023/`）を作成します。
    *   ファイルをそのフォルダにコピーします。
4.  **メタデータ修復フェーズ (コピー後)**:
    *   コピー先のファイルを確認します。
    *   **画像の場合**: `DateTimeOriginal` タグが空であれば、特定した日時を書き込みます。
    *   **動画の場合**: `©day` (Creation Date) タグが空であれば、特定した日時を書き込みます。
    *   *※これにより、元々日時情報を持っていなかったファイル（LINEで受信した画像や、メタデータが消えた動画など）も、正しい日時情報を持つようになります。*
