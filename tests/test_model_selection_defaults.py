import unittest
from unittest.mock import Mock
from ttv.models.studio_models import MODELS
from ttv.ui.native_studios import apply_model_recommendation


class ModelSelectionDefaultsTests(unittest.TestCase):
    def test_exact_pinned_27b_gets_adjustable_starting_settings(self):
        identifier = 'qwen35-27b-uncensored-iq3xxs'
        model = MODELS[identifier]
        self.assertEqual(model['recommended_context_tokens'], 2048)
        self.assertEqual(model['recommended_reply_tokens'], 512)
        context = Mock()
        reply = Mock()
        status = Mock()
        context.value.return_value = 2048
        reply.value.return_value = 512
        self.assertTrue(apply_model_recommendation(identifier, context, reply, status))
        context.setValue.assert_called_once_with(2048)
        reply.setValue.assert_called_once_with(512)
        self.assertIn('Both remain adjustable', status.setText.call_args.args[0])

    def test_unrelated_model_selection_leaves_current_settings_untouched(self):
        context, reply, status = Mock(), Mock(), Mock()
        self.assertFalse(apply_model_recommendation('coder-7b-unrestricted', context, reply, status))
        context.setValue.assert_not_called()
        reply.setValue.assert_not_called()
        status.setText.assert_not_called()
