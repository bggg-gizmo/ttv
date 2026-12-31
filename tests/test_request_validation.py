import unittest
from ttv.core.request_validation import validate_image_request


class RequestValidationTests(unittest.TestCase):
    def test_reports_missing_inputs_and_incompatible_flux_adapter(self):
        findings=validate_image_request(prompt='',mode='edit',source=None,
            flux=True,lora='missing.safetensors',width=257,count=7,ready=False)
        self.assertTrue(any('prompt' in text for text in findings))
        self.assertTrue(any('source image' in text for text in findings))
        self.assertTrue(any('do not match FLUX' in text for text in findings))
        self.assertTrue(any('divisible by 16' in text for text in findings))
        self.assertTrue(any('CPU runtime' in text for text in findings))

    def test_valid_request_has_no_issues_and_keeps_prompt(self):
        prompt='literal prompt unchanged'
        self.assertEqual(validate_image_request(prompt=prompt,mode='generate'),[])
        self.assertEqual(prompt,'literal prompt unchanged')
