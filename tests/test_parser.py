import unittest

from passport_ocr import PassportOCR


class PassportParserTests(unittest.TestCase):
    def test_parse_mrz_lines(self):
        full_text = "Passport\nNationality: UTO\nSex: F"
        mrz_lines = [
            "P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<",
            "L898902C36UTO7408122F1204159ZE184226B<<<<<10",
        ]

        data = PassportOCR.parse_fields(full_text, mrz_lines)

        self.assertEqual(data.passport_number, "L898902C3")
        self.assertEqual(data.nationality, "UTO")
        self.assertEqual(data.sex, "F")
        self.assertEqual(data.date_of_birth, "12-08-74")
        self.assertEqual(data.expiration_date, "15-04-12")


if __name__ == "__main__":
    unittest.main()
