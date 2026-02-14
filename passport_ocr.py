#!/usr/bin/env python3
"""Passport OCR CLI using Tesseract OCR.

This tool extracts text from passport images and parses common fields such as
passport number, names, nationality, date of birth, sex, and expiration date.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

DATE_PATTERN = re.compile(r"\b(\d{2}[./-]\d{2}[./-]\d{4}|\d{2}\s?[A-Z]{3}\s?\d{4})\b")
PASSPORT_NUMBER_PATTERN = re.compile(r"\b([A-Z0-9]{6,9})\b")


@dataclass
class PassportData:
    passport_number: Optional[str] = None
    surname: Optional[str] = None
    given_names: Optional[str] = None
    nationality: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex: Optional[str] = None
    expiration_date: Optional[str] = None
    mrz_line_1: Optional[str] = None
    mrz_line_2: Optional[str] = None
    raw_text: Optional[str] = None


class PassportOCR:
    def __init__(self, tesseract_cmd: Optional[str] = None) -> None:
        if tesseract_cmd:
            import pytesseract

            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    @staticmethod
    def preprocess(image_path: Path):
        import cv2

        image = cv2.imread(str(image_path))
        if image is None:
            raise FileNotFoundError(f"Unable to read image: {image_path}")

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.bilateralFilter(gray, 7, 31, 31)
        thresh = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            15,
        )

        h = gray.shape[0]
        mrz_region = thresh[int(h * 0.70) :, :]
        return thresh, mrz_region

    @staticmethod
    def _clean_mrz_text(text: str) -> list[str]:
        lines = [re.sub(r"[^A-Z0-9<]", "", line.strip().upper()) for line in text.splitlines()]
        lines = [line for line in lines if len(line) >= 30]
        return lines[-2:] if len(lines) >= 2 else lines

    def extract_text(self, image_path: Path) -> tuple[str, list[str]]:
        import pytesseract

        processed, mrz_region = self.preprocess(image_path)
        body_config = "--oem 3 --psm 6"
        mrz_config = "--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"

        full_text = pytesseract.image_to_string(processed, config=body_config)
        mrz_text_raw = pytesseract.image_to_string(mrz_region, config=mrz_config)
        mrz_lines = self._clean_mrz_text(mrz_text_raw)
        return full_text, mrz_lines

    @staticmethod
    def parse_fields(full_text: str, mrz_lines: list[str]) -> PassportData:
        data = PassportData(raw_text=full_text, mrz_line_1=None, mrz_line_2=None)

        if mrz_lines:
            data.mrz_line_1 = mrz_lines[0]
        if len(mrz_lines) > 1:
            data.mrz_line_2 = mrz_lines[1]

        if data.mrz_line_2 and len(data.mrz_line_2) >= 28:
            line2 = data.mrz_line_2
            data.passport_number = line2[0:9].replace("<", "") or None
            dob = line2[13:19]
            data.date_of_birth = f"{dob[4:6]}-{dob[2:4]}-{dob[0:2]}" if len(dob) == 6 else None
            data.sex = line2[20].replace("<", "") or None
            exp = line2[21:27]
            data.expiration_date = f"{exp[4:6]}-{exp[2:4]}-{exp[0:2]}" if len(exp) == 6 else None
            data.nationality = line2[10:13].replace("<", "") or None

        if data.mrz_line_1:
            line1 = data.mrz_line_1
            if "<<" in line1:
                _, names = line1.split("<", 1)
                name_parts = [p for p in names.split("<<") if p]
                if name_parts:
                    data.surname = name_parts[0].replace("<", " ").strip() or None
                if len(name_parts) > 1:
                    data.given_names = name_parts[1].replace("<", " ").strip() or None

        text_upper = full_text.upper()
        if not data.passport_number:
            matches = [m.group(1) for m in PASSPORT_NUMBER_PATTERN.finditer(text_upper)]
            data.passport_number = matches[0] if matches else None

        if not data.date_of_birth:
            date_matches = DATE_PATTERN.findall(text_upper)
            if date_matches:
                data.date_of_birth = date_matches[0]

        if not data.expiration_date:
            date_matches = DATE_PATTERN.findall(text_upper)
            if len(date_matches) > 1:
                data.expiration_date = date_matches[-1]

        if not data.sex:
            sex_match = re.search(r"\bSEX\s*[:\-]?\s*([MF])\b", text_upper)
            if sex_match:
                data.sex = sex_match.group(1)

        if not data.nationality:
            nat_match = re.search(r"\bNATIONALITY\s*[:\-]?\s*([A-Z]{3,})\b", text_upper)
            if nat_match:
                data.nationality = nat_match.group(1)

        return data


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Passport OCR extractor")
    parser.add_argument("image", type=Path, help="Path to passport image")
    parser.add_argument("--tesseract-cmd", type=str, help="Custom tesseract binary path")
    parser.add_argument("--json", action="store_true", help="Print output as JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ocr = PassportOCR(tesseract_cmd=args.tesseract_cmd)
    full_text, mrz_lines = ocr.extract_text(args.image)
    data = ocr.parse_fields(full_text, mrz_lines)

    if args.json:
        print(json.dumps(asdict(data), indent=2))
        return

    for key, value in asdict(data).items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
