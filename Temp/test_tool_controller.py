import unittest
from unittest.mock import patch
from datetime import datetime

# Тесты для tool_controller_v3
class TestToolController(unittest.TestCase):
    def setUp(self):
        self.call_stack = CallStack()
        self.user_permissions = {"read_data": True, "write_file": False, "calculate_stats": True}

    @patch("tool_controller_v3.execute_tool")
    def test_safe_operation(self, mock_execute):
        # Проверка безопасной операции
        result = handle_tool_calls("calculate_stats", {"data": [1, 2, 3]}, self.user_permissions, self.call_stack)
        self.assertTrue(result["result"])
        
        # Проверка небезопасной операции
        result = handle_tool_calls("write_file", {"path": "test.txt"}, self.user_permissions, self.call_stack)
        self.assertTrue(result["error"])

    @patch("tool_controller_v3.execute_tool")
    def test_call_stack(self, mock_execute):
        # Проверка циклического вызова
        with self.assertRaises(RuntimeError):
            handle_tool_calls("process_data", {"id": 1}, self.user_permissions, self.call_stack)

    @patch("tool_controller_v3.execute_tool", side_effect=Exception("Test error"))
    def test_error_handling(self, mock_execute):
        result = handle_tool_calls("invalid_tool", {}, self.user_permissions, self.call_stack)
        self.assertTrue(result["error"])

    def test_cache_timestamp(self):
        # Проверка временной метки в кэше
        result1 = cache_result(lambda: "test")[0]
        result2 = cache_result(lambda: "test")[0]
        self.assertEqual(result1, result2)
        self.assertEqual(result1[1], result2[1])

if __name__ == '__main__':
    unittest.main()